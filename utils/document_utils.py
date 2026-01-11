import os
import platform
import mimetypes
import pytesseract
from pdf2image import convert_from_path
from PIL import Image
from docx import Document as DocxDocument
from docx.opc.exceptions import PackageNotFoundError

def get_poppler_path():
    # Use an env var override, fallback to hardcoded Windows default if on Windows
    if platform.system() == "Windows":
        return os.getenv("POPPLER_PATH", r"C:\Users\wsi\poppler-24.08.0\Library\bin")
    return None  # On Linux, poppler is assumed to be in system PATH


def get_tesseract_cmd():
    # Optional, useful for Windows if Tesseract is not in PATH
    if platform.system() == "Windows":
        return os.getenv("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    return "tesseract"  # On Linux, use system-installed Tesseract


# Set tesseract command path explicitly (optional but good for Docker/Linux override or broken PATHs)
pytesseract.pytesseract.tesseract_cmd = get_tesseract_cmd()


def extract_text(file_path):
    mime, _ = mimetypes.guess_type(file_path)
    poppler_path = get_poppler_path()

    try:
        if mime and 'pdf' in mime:
            images = convert_from_path(file_path, poppler_path=poppler_path)
            return "\n".join(pytesseract.image_to_string(img) for img in images)

        elif mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            try:
                doc = DocxDocument(file_path)
                return "\n".join(p.text for p in doc.paragraphs if p.text)
            except PackageNotFoundError:
                raise ValueError(f"Invalid or corrupted DOCX file: {file_path}")

        elif "image" in mime:
            return pytesseract.image_to_string(Image.open(file_path))

        elif "text" in mime:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()

        raise ValueError(f"Unsupported file type: {mime}")
    
    except Exception as e:
        raise ValueError(f"Error extracting text from {file_path}: {str(e)}")


def get_file_metadata(file_path):
    stat = os.stat(file_path)
    mime, _ = mimetypes.guess_type(file_path)
    return {
        "file_type": mime,
        "file_size": stat.st_size
    }