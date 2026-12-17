
import pymupdf
from docx import Document


def extract_pdf(path):
    doc = pymupdf.open(path)

    text = ""

    for page in doc:
        text += page.get_text() + "\n"

    doc.close()

    return text.strip()


def extract_docx(path):
    doc = Document(path)

    text = ""

    for para in doc.paragraphs:
        text += para.text + "\n"

    for table in doc.tables:
        for row in table.rows:
            text += " | ".join(
                cell.text for cell in row.cells
            ) + "\n"

    return text.strip()


def extract_resume(path):
    if path.lower().endswith(".pdf"):
        return extract_pdf(path)

    elif path.lower().endswith(".docx"):
        return extract_docx(path)

    else:
        raise ValueError("Unsupported file format")
