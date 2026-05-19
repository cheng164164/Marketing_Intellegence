"""
core/text_extractor.py
----------------------
Extracts plain text from uploaded files (PDF, CSV, PPTX).
Falls back gracefully when optional libraries are not installed.
"""

from io import BytesIO


def extract_text(file_bytes: bytes, file_name: str) -> str:
    """
    Dispatch to the correct extractor based on file extension.
    Returns a single string of extracted text.
    """
    ext = file_name.rsplit(".", 1)[-1].lower()

    if ext == "pdf":
        return _extract_pdf(file_bytes)
    elif ext == "csv":
        return _extract_csv(file_bytes)
    elif ext in ("pptx", "ppt"):
        return _extract_pptx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: .{ext}  (supported: pdf, csv, pptx)")


def _extract_pdf(file_bytes: bytes) -> str:
    try:
        import pdfplumber
    except ImportError:
        raise ImportError("pdfplumber is required for PDF extraction. Run: pip install pdfplumber")

    text_parts = []
    with pdfplumber.open(BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

            # Also extract any tables as CSV-style text so OpenAI can read them
            for table in page.extract_tables():
                for row in table:
                    cleaned = [str(cell).strip() if cell else "" for cell in row]
                    text_parts.append(" | ".join(cleaned))

    return "\n".join(text_parts)


def _extract_csv(file_bytes: bytes) -> str:
    try:
        import pandas as pd
    except ImportError:
        raise ImportError("pandas is required for CSV extraction. Run: pip install pandas")

    # Try common encodings
    for encoding in ("utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(BytesIO(file_bytes), encoding=encoding)
            break
        except UnicodeDecodeError:
            continue

    # Convert to a readable string representation for the LLM
    header = " | ".join(df.columns.astype(str))
    rows = df.astype(str).apply(lambda r: " | ".join(r), axis=1).tolist()
    return header + "\n" + "\n".join(rows)


def _extract_pptx(file_bytes: bytes) -> str:
    try:
        from pptx import Presentation
    except ImportError:
        raise ImportError("python-pptx is required for PPTX extraction. Run: pip install python-pptx")

    prs = Presentation(BytesIO(file_bytes))
    text_parts = []

    for slide_num, slide in enumerate(prs.slides, start=1):
        slide_texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = " ".join(run.text for run in para.runs).strip()
                    if line:
                        slide_texts.append(line)
        if slide_texts:
            text_parts.append(f"[Slide {slide_num}]\n" + "\n".join(slide_texts))

    return "\n\n".join(text_parts)
