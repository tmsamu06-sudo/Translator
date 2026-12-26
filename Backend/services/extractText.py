from paddleocr import PaddleOCR
import jieba

ocr = PaddleOCR(lang="ch", use_angle_cls=False)


def extract(img):
    result = ocr.ocr(img)

    texts = result[0]["rec_texts"]
    cutted_text = []

    for i in texts:
        cutted = jieba.cut(i)
        for j in cutted:
            cutted_text.append(j)

    return {"result": cutted_text}
