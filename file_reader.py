"""
file_reader.py — Extrait le texte des fichiers de cours (PDF, DOCX, PPTX, TXT).
Ce texte sera enregistré dans la base pour que le chatbot puisse l'utiliser plus tard.
"""
import io

from texte_propre import nettoyer


def _extract_brut(uploaded_file):
    """Renvoie le texte du fichier, ou une chaîne vide si on ne peut pas le lire."""
    name = uploaded_file.name.lower()
    data = uploaded_file.getvalue()

    try:
        if name.endswith(".txt"):
            return data.decode("utf-8", errors="ignore")

        if name.endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)

        if name.endswith(".docx"):
            from docx import Document
            doc = Document(io.BytesIO(data))
            return "\n".join(p.text for p in doc.paragraphs)

        if name.endswith(".pptx"):
            from pptx import Presentation
            prs = Presentation(io.BytesIO(data))
            lines = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        lines.append(shape.text_frame.text)
            return "\n".join(lines)
    except Exception:
        return ""

    # Images : le texte n'est pas extrait (possible plus tard avec un OCR)
    return ""


def extract_text(uploaded_file):
    """Texte du fichier, avec les accents et ligatures réparés (voir texte_propre.py)."""
    return nettoyer(_extract_brut(uploaded_file))