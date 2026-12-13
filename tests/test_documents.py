import io

from PIL import Image, ImageDraw, ImageFont

from app.documents import extract


def test_real_ocr_reads_synthetic_lab_image():
    image = Image.new("RGB", (1200, 260), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 64)
    draw.text((35, 55), "Hemoglobin 11.2 g/dL", fill="black", font=font)
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    pages, method = extract(stream.getvalue(), "image/png")
    assert method == "image-ocr"
    assert "Hemoglobin 11.2" in pages[0]
