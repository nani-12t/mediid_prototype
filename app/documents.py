import io
import re
import numpy as np

import fitz
from PIL import Image
from pypdf import PdfReader
from rapidocr_onnxruntime import RapidOCR


_ocr_engine = None


def ocr_image(data):
    global _ocr_engine
    if _ocr_engine is None:
        _ocr_engine = RapidOCR()
    image = Image.open(io.BytesIO(data)).convert("RGB")
    if image.width * image.height > 20_000_000:
        raise ValueError("Image exceeds 20 megapixels")
    result, _ = _ocr_engine(np.asarray(image))
    return "\n".join(item[1] for item in result or [])


def extract(data, media_type):
    if media_type == "application/pdf":
        reader = PdfReader(io.BytesIO(data))
        if len(reader.pages) > 20:
            raise ValueError("PDF exceeds 20 pages")
        native = [(page.extract_text() or "").strip() for page in reader.pages]
        if all(len(page) >= 30 for page in native):
            return native, "pdf-text"
        document = fitz.open(stream=data, filetype="pdf")
        pages = []
        for index, text in enumerate(native):
            if len(text) >= 30:
                pages.append(text)
                continue
            pixmap = document[index].get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
            pages.append(ocr_image(pixmap.tobytes("png")))
        return pages, "pdf-ocr"
    if media_type in ("image/png", "image/jpeg"):
        return [ocr_image(data)], "image-ocr"
    raise ValueError("Only PDF, PNG and JPEG are supported")


def chunk_pages(pages, max_words=120, overlap=25):
    chunks = []
    for number, page in enumerate(pages, start=1):
        words = re.findall(r"\S+", page)
        step = max_words - overlap
        for start in range(0, len(words), step):
            text = " ".join(words[start:start + max_words])
            if len(text) >= 20:
                chunks.append({"page": number, "text": text})
            if start + max_words >= len(words):
                break
    return chunks
