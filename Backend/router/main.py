from fastapi import FastAPI, File, Body, UploadFile, HTTPException, status
from pydantic import BaseModel, EmailStr
from datetime import datetime
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool
from pwdlib import PasswordHash
import psycopg
from groq import APITimeoutError, Groq, RateLimitError
from dotenv import load_dotenv
import os

load_dotenv()

from database.db import transaction

import numpy as np
import cv2

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

system_prompt = """
You are an expert Mandarin Chinese linguist and a professional
Chinese-Hungarian language teacher.

Your task is to analyze a selected Chinese word within its
original sentence and help a Hungarian student understand it.

Rules:
- Determine the exact meaning based on the provided context.
- Pay attention to Chinese characters with multiple pronunciations.
- Provide standard Mandarin pinyin with correct tone marks.
- Use natural, grammatically correct Hungarian translations.
- Return only the meaning relevant to the given context.
- Generate a short, natural Chinese example sentence using
  the selected word with the same meaning and pronunciation.
- Provide pinyin for the entire example sentence.
- Translate the example sentence into natural Hungarian.
- Use simplified Chinese characters.
- Do not include explanations, markdown or additional text.

Return ONLY a valid JSON object with the following structure:

{
    "word": "",
    "pinyin": "",
    "meaning": "",
    "example": "",
    "example_pinyin": "",
    "example_meaning": ""
}
"""


def image_preview(image):
    data = "".join(image["data"].splitlines())
    mime = "image/jpeg"
    if data.startswith("iVBOR"):
        mime = "image/png"
    elif data.startswith("R0lGOD"):
        mime = "image/gif"
    elif data.startswith("UklGR"):
        mime = "image/webp"
    return {
        "id": image["id"],
        "url": f"data:{mime};base64,{data}",
        "text": image["text"],
    }


### Upload image + OCR + save image and OCR
@app.post("/file-upload/{document_id}")
async def upload_file(
    document_id: int,
    page: int,
    file: UploadFile = File(...),
):
    from services.extractText import extract

    contents = await file.read()

    async with transaction() as cur:
        await cur.execute(
            "SELECT id FROM documents WHERE id = %s FOR UPDATE", (document_id,)
        )
        if await cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Document not found")

        await cur.execute(
            """
            SELECT di.id, di.page_number, et.extracted_text
            FROM document_images di
            LEFT JOIN extracted_texts et USING (document_id, page_number)
            WHERE di.document_id = %s AND di.image_url::bytea = %s
            ORDER BY di.page_number, di.id, et.id DESC LIMIT 1
            """,
            (document_id, psycopg.Binary(contents)),
        )
        existing = await cur.fetchone()
        if existing:
            image_id, page, text = existing
            if text is not None:
                return {"image_id": image_id, "page": page, "result": text.split()}
        else:
            await cur.execute(
                """
                SELECT GREATEST(%s, COALESCE(MAX(page_number), -1) + 1)
                FROM document_images WHERE document_id = %s
                """,
                (page, document_id),
            )
            page = (await cur.fetchone())[0]
            await cur.execute(
                """
                INSERT INTO document_images(document_id, image_url, created_at, page_number)
                VALUES (%s, %s, %s, %s) RETURNING id
                """,
                (document_id, psycopg.Binary(contents), datetime.now(), page),
            )
            image_id = (await cur.fetchone())[0]

        img = await run_in_threadpool(
            cv2.imdecode, np.frombuffer(contents, np.uint8), cv2.IMREAD_COLOR
        )
        result = await run_in_threadpool(extract, img)
        await cur.execute(
            """
            INSERT INTO extracted_texts(document_id, page_number, extracted_text)
            VALUES (%s, %s, %s)
            """,
            (document_id, page, " ".join(result["result"])),
        )

    return {**result, "image_id": image_id, "page": page}


class PageText(BaseModel):
    text: str


async def lock_image_page(cur, image_id: int, user_id: int):
    await cur.execute(
        """
        SELECT di.document_id, di.page_number
        FROM document_images di JOIN documents d ON d.id = di.document_id
        WHERE di.id = %s AND d.user_id = %s
        FOR UPDATE OF di
        """,
        (image_id, user_id),
    )
    page = await cur.fetchone()
    if page is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return page


@app.put("/images/{image_id}/text")
async def update_text(image_id: int, user_id: int, body: PageText):
    if not body.text.strip():
        raise HTTPException(status_code=422, detail="Text cannot be empty")

    async with transaction() as cur:
        page = await lock_image_page(cur, image_id, user_id)
        await cur.execute(
            """
            UPDATE extracted_texts SET extracted_text = %s
            WHERE document_id = %s AND page_number = %s
            """,
            (body.text, *page),
        )
        if cur.rowcount == 0:
            await cur.execute(
                """
                INSERT INTO extracted_texts(document_id, page_number, extracted_text)
                VALUES (%s, %s, %s)
                """,
                (*page, body.text),
            )
    return {"text": body.text, "result": body.text.split()}


@app.delete("/images/{image_id}/text")
async def delete_text(image_id: int, user_id: int):
    async with transaction() as cur:
        page = await lock_image_page(cur, image_id, user_id)
        await cur.execute(
            "DELETE FROM extracted_texts WHERE document_id = %s AND page_number = %s",
            page,
        )
    return {"text": "", "result": []}


@app.delete("/delete-image/{image_id}")
async def delete_image(image_id: int):
    async with transaction() as cur:
        await cur.execute(
            """
            DELETE FROM document_images di USING document_images target
            WHERE target.id = %s AND di.document_id = target.document_id
              AND di.page_number IS NOT DISTINCT FROM target.page_number
              AND di.image_url = target.image_url
            RETURNING di.document_id, di.page_number
            """,
            (image_id,),
        )
        deleted = await cur.fetchone()
        if deleted is None:
            raise HTTPException(status_code=404, detail="Image not found")
        await cur.execute(
            """
            DELETE FROM extracted_texts et
            WHERE et.document_id = %s AND et.page_number = %s
              AND NOT EXISTS (
                  SELECT 1 FROM document_images di
                  WHERE di.document_id = et.document_id AND di.page_number = et.page_number
              )
            """,
            deleted,
        )
    return {"message": "Image deleted", "id": image_id}


####Register
password_hasher = PasswordHash.recommended()


class RegUser(BaseModel):
    profile_picture: str | None = None
    name: str
    email: EmailStr
    password: str


@app.post("/register")
async def register(user: RegUser):
    pwd = await run_in_threadpool(password_hasher.hash, user.password)
    user.password = pwd

    async with transaction() as cur:
        await cur.execute("SELECT * FROM users WHERE email = %s", (user.email,))

        existing_user = await cur.fetchone()

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email address already in use",
            )

        await cur.execute(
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

        created_user = await cur.fetchone()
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
    async with transaction() as cur:
        await cur.execute("SELECT * FROM users WHERE email = %s", (user.email,))
        existing_user = await cur.fetchone()

    if not existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User not found"
        )

    correct_password = await run_in_threadpool(
        password_hasher.verify, user.password, existing_user[-1]
    )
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
    async with transaction() as cur:
        await cur.execute(
            """
            INSERT INTO documents(
                title,
                user_id,
                last_opened
            )
            VALUES(%s, %s, %s)
            RETURNING id, user_id, title, last_opened, flashcards_last_opened
            """,
            (doc.title, doc.user_id, doc.last_opened),
        )

        created_document = await cur.fetchone()
    return {
        "message": "Document created",
        "doc": {
            "id": created_document[0],
            "user_id": created_document[1],
            "title": created_document[2],
            "last_opened": created_document[3],
            "flashcards_last_opened": created_document[4],
        },
    }


### Get document
@app.get("/get-documents")
async def get_documents(user_id: int):
    async with transaction() as cur:
        await cur.execute(
            """
            SELECT
                d.id,
                d.user_id,
                d.title,
                d.last_opened,
                (
                    SELECT COALESCE(
                        json_agg(
                            json_build_object(
                                'id', di.id,
                                'data', replace(encode(di.image_url, 'base64'), E'\n', ''),
                                'text', COALESCE((
                                    SELECT et.extracted_text
                                    FROM extracted_texts AS et
                                    WHERE et.document_id = d.id
                                      AND et.page_number = di.page_number
                                    ORDER BY et.id DESC
                                    LIMIT 1
                                ), '')
                            ) ORDER BY di.page_number, di.id
                        ),
                        '[]'::json
                    )
                    FROM (
                        SELECT DISTINCT ON (page_number)
                            id,
                            page_number,
                            image_url::bytea AS image_url
                        FROM document_images
                        WHERE document_id = d.id
                        ORDER BY page_number, id ASC
                    ) AS di
                ) AS pages,
                (
                    SELECT COALESCE(
                        json_agg(
                            json_build_object(
                                'id', f.id,
                                'document_id', f.document_id,
                                'word', f.word,
                                'pinyin', f.pinyin,
                                'meaning', f.meaning,
                                'example', f.example,
                                'example_pinyin', f.example_pinyin,
                                'example_meaning', f.example_meaning,
                                'known', f.known,
                                'created_at', f.created_at
                            ) ORDER BY f.created_at DESC, f.id DESC
                        ),
                        '[]'::json
                    )
                    FROM flashcards AS f
                    WHERE f.document_id = d.id
                ) AS flashcard_words,
                d.flashcards_last_opened
            FROM documents AS d
            WHERE d.user_id = %s
            ORDER BY d.last_opened DESC;
            """,
            (user_id,),
        )
        doc_rows = await cur.fetchall()

    return [
        {
            "id": row[0],
            "user_id": row[1],
            "title": row[2],
            "last_opened": row[3],
            "images": [image_preview(image) for image in (row[4] or [])],
            "extracted_text": [page["text"].split() for page in (row[4] or [])],
            "flashcard_words": row[5] or [],
            "flashcards_last_opened": row[6],
        }
        for row in doc_rows
    ]


###Update title
@app.put("/edit-title/{document_id}")
async def edit_title(document_id: int, title: str, user_id: int):
    title = title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Title cannot be empty")

    async with transaction() as cur:
        await cur.execute(
            "UPDATE documents SET title = %s WHERE id = %s AND user_id = %s RETURNING title",
            (title, document_id, user_id),
        )
        edited = await cur.fetchone()
        if edited is None:
            raise HTTPException(status_code=404, detail="Document not found")

    return {"title": edited[0]}


###Update last opened
@app.put("/update-last-opened/{document_id}")
async def update_last_opened(document_id: int, user_id: int):
    async with transaction() as cur:
        await cur.execute(
            "UPDATE documents SET last_opened = NOW() WHERE id = %s AND user_id = %s RETURNING last_opened",
            (document_id, user_id),
        )
        edited = await cur.fetchone()
        if edited is None:
            raise HTTPException(status_code=404, detail="Document not found")

    return {"last_opened": edited[0]}


@app.put("/update-flashcards-last-opened/{document_id}")
async def update_flashcards_last_opened(document_id: int, user_id: int):
    async with transaction() as cur:
        await cur.execute(
            """
            UPDATE documents SET flashcards_last_opened = NOW()
            WHERE id = %s AND user_id = %s
            RETURNING flashcards_last_opened
            """,
            (document_id, user_id),
        )
        edited = await cur.fetchone()
        if edited is None:
            raise HTTPException(status_code=404, detail="Document not found")

    return {"flashcards_last_opened": edited[0]}


###Delete document
@app.delete("/delete-document/{document_id}")
async def delete_document(document_id: int, user_id: int):
    async with transaction() as cur:
        await cur.execute(
            "SELECT id FROM documents WHERE id = %s AND user_id = %s FOR UPDATE",
            (document_id, user_id),
        )
        if await cur.fetchone() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        await cur.execute(
            "DELETE FROM document_images WHERE document_id = %s",
            (document_id,),
        )
        await cur.execute(
            "DELETE FROM extracted_texts WHERE document_id = %s",
            (document_id,),
        )
        await cur.execute(
            "DELETE FROM documents WHERE id = %s AND user_id = %s RETURNING id",
            (document_id, user_id),
        )
        deleted_document = await cur.fetchone()
        if deleted_document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found",
            )

        return {"message": "Document deleted", "id": deleted_document[0]}


class WordRequest(BaseModel):
    word: str
    context: str


@app.post("/analyze-word")
def analyze_word(data: WordRequest):
    user_prompt = f"""
    Selected word: {data.word}
    Context: {data.context}
    """

    try:
        response = client.with_options(
            max_retries=0,
            timeout=25.0,
        ).chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_completion_tokens=256,
            reasoning_effort="low",
            response_format={"type": "json_object"},
        )
    except RateLimitError as exc:
        raise HTTPException(
            status_code=429, detail="AI rate limit reached. Please try again later."
        ) from exc
    except APITimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="AI analysis timed out. Please select the word again.",
        ) from exc

    return response.choices[0].message.content


###Create flashcard
class Flashcard(BaseModel):
    document_id: int
    word: str
    pinyin: str
    meaning: str
    example: str
    example_pinyin: str
    example_meaning: str
    known: bool | None


@app.post("/create-flashcard")
async def create_flashcard(flashcard: Flashcard):
    async with transaction() as cur:
        await cur.execute(
            """
            INSERT INTO flashcards (
                document_id,
                word,
                pinyin,
                meaning,
                example,
                example_pinyin,
                example_meaning,
                known,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            RETURNING id
            """,
            (
                flashcard.document_id,
                flashcard.word,
                flashcard.pinyin,
                flashcard.meaning,
                flashcard.example,
                flashcard.example_pinyin,
                flashcard.example_meaning,
                flashcard.known,
            ),
        )

        card = await cur.fetchone()

        if not card:
            return {"error": "Could not create flashcard"}

        return {"message": "Flashcard created", "id": card[0]}


@app.put("/edit-flashcard/{flashcard_id}")
async def edit_flashcard(flashcard_id: int, known: bool | None = Body(default=None)):
    async with transaction() as cur:
        await cur.execute(
            """UPDATE flashcards SET known = %s WHERE id = %s RETURNING known""",
            (known, flashcard_id),
        )

        edited = await cur.fetchone()
        if edited is None:
            raise HTTPException(status_code=404, detail="Document not found")

    return {"known": edited[0]}


@app.delete("/delete-flashcard/{flashcard_id}")
async def delete_flashcard(flashcard_id: int):
    async with transaction() as cur:
        await cur.execute(
            "DELETE FROM flashcards WHERE id = %s RETURNING id",
            (flashcard_id,),
        )

        deleted_flashcard = await cur.fetchone()
        if deleted_flashcard is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Flashcard not found",
            )

        return {"message": "Flashcard deleted", "id": deleted_flashcard[0]}
