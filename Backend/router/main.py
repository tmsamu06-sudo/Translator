from fastapi import FastAPI, File, UploadFile, HTTPException, status
from pydantic import BaseModel, EmailStr
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from pwdlib import PasswordHash
import psycopg2

from database.db import conn, cur

import numpy as np
import cv2
import base64

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


### Upload image + OCR + save image and ocr
@app.post("/file-upload/{document_id}")
async def upload_file(
    document_id: int,
    page: int,
    file: UploadFile = File(...),
):
    from services.extractText import extract

    contents = await file.read()

    cur.execute(
        """
    INSERT INTO document_images(
        document_id, 
        image_url,
        created_at,
        page_number
    )
    VALUES(%s, %s, %s, %s)
    """,
        (document_id, psycopg2.Binary(contents), datetime.now(), page),
    )

    conn.commit()

    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    result = extract(img)
    return result


####Register
password_hasher = PasswordHash.recommended()


class RegUser(BaseModel):
    profile_picture: str | None = None
    name: str
    email: EmailStr
    password: str


@app.post("/register")
async def register(user: RegUser):
    pwd = password_hasher.hash(user.password)
    user.password = pwd

    cur.execute("SELECT * FROM users WHERE email = %s", (user.email,))

    existing_user = cur.fetchone()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address already in use",
        )

    cur.execute(
        """
        INSERT INTO users(
            profile_picture,
            name, 
            email, 
            password
        )
        VALUES(%s, %s, %s, %s)
        RETURNING *
        """,
        (user.profile_picture, user.name, user.email, user.password),
    )

    created_user = cur.fetchone()

    conn.commit()
    return {
        "message": "User created successfully",
        "user": {
            "id": created_user[0],
            "profile_picture": created_user[1],
            "name": created_user[2],
            "email": created_user[3],
        },
    }


####Login
class LogUser(BaseModel):
    email: EmailStr
    password: str


@app.post("/login")
async def login(user: LogUser):
    cur.execute("SELECT * FROM users WHERE email = %s", (user.email,))
    existing_user = cur.fetchone()
    conn.commit()
    if not existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User not found"
        )

    correct_password = password_hasher.verify(user.password, existing_user[-1])
    if not correct_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid password"
        )
    return {
        "message": "Login successful",
        "user": {
            "id": existing_user[0],
            "profile_picture": existing_user[1],
            "name": existing_user[2],
            "email": existing_user[3],
        },
    }


####Create document
class Document(BaseModel):
    title: str
    user_id: int
    last_opened: datetime


@app.post("/create-document")
async def create_document(doc: Document):
    cur.execute(
        """
        INSERT INTO documents(
            title,
            user_id, 
            last_opened
        )
        VALUES(%s, %s, %s)
        RETURNING *
        """,
        (doc.title, doc.user_id, doc.last_opened),
    )

    created_document = cur.fetchone()

    conn.commit()
    return {
        "message": "Document created",
        "doc": {
            "id": created_document[0],
            "user_id": created_document[1],
            "title": created_document[2],
            "last_opened": created_document[3],
        },
    }


### Get document
@app.get("/get-documents")
async def get_documents(user_id: int):
    cur.execute(
        """
        SELECT
            d.id,
            d.user_id,
            d.title,
            d.last_opened,

            COALESCE(
                (
                    SELECT json_agg(
                        di.image_url
                        ORDER BY di.page_number, di.id
                    )
                    FROM document_images AS di
                    WHERE di.document_id = d.id
                ),
                '[]'::json
            ) AS images,

            COALESCE(
                (
                    SELECT json_agg(
                        json_build_object(
                            'page_number', et.page_number,
                            'text', et.extracted_text
                        )
                        ORDER BY et.page_number, et.id
                    )
                    FROM extracted_texts AS et
                    WHERE et.document_id = d.id
                ),
                '[]'::json
            ) AS extracted_text,

            '[]'::json AS flashcard_words

        FROM documents AS d
        WHERE d.user_id = %s
        ORDER BY d.last_opened DESC;
        """,
        (user_id,),
    )

    doc_rows = cur.fetchall()

    return [
        {
            "id": row[0],
            "user_id": row[1],
            "title": row[2],
            "last_opened": row[3],
            "images": [
                "data:image/jpeg;base64,"
                + base64.b64encode(bytes.fromhex(image[2:])).decode("utf-8")
                for image in (row[4] or [])
            ],
            "extracted_text": row[5],
            "flashcard_words": row[6],
        }
        for row in doc_rows
    ]


###Delete document
@app.delete("/delete-document/{document_id}")
async def delete_document(document_id: int, user_id: int):
    try:
        cur.execute(
            "SELECT id FROM documents WHERE id = %s AND user_id = %s FOR UPDATE",
            (document_id, user_id),
        )
        if cur.fetchone() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        cur.execute(
            "DELETE FROM document_images WHERE document_id = %s",
            (document_id,),
        )
        cur.execute(
            "DELETE FROM extracted_texts WHERE document_id = %s",
            (document_id,),
        )
        cur.execute(
            "DELETE FROM documents WHERE id = %s AND user_id = %s RETURNING id",
            (document_id, user_id),
        )
        deleted_document = cur.fetchone()
        if deleted_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        conn.commit()
        return {"message": "Document deleted", "id": deleted_document[0]}
    except Exception:
        conn.rollback()
        raise
