
import os
import pymupdf
import pandas as pd
from classifier import classify_document


def process_pdf(file_path):
    """Extract text from a PDF and classify it."""

    document = pymupdf.open(file_path)

    text = ""

    for page in document:
        text += page.get_text() + "\n"

    document.close()

    # Classify only after extracting the text
    classification = classify_document(text)

    return {
        "file_type": "PDF",
        "extracted_text": text[:10000],
        "total_characters": len(text),
        "predicted_category": classification["category"],
        "confidence": classification["confidence"]
    }


def process_csv(file_path):
    """Clean CSV data and generate summary."""

    df = pd.read_csv(file_path)

    original_rows = len(df)

    df = df.drop_duplicates()

    cleaned_rows = len(df)

    return {
        "file_type": "CSV",
        "total_rows": original_rows,
        "cleaned_rows": cleaned_rows,
        "duplicates_removed": original_rows - cleaned_rows,
        "columns": list(df.columns),
        "preview": df.head(5).to_dict(orient="records")
    }


def process_excel(file_path):
    """Read Excel data and generate summary."""

    df = pd.read_excel(file_path)

    return {
        "file_type": "Excel",
        "total_rows": len(df),
        "columns": list(df.columns),
        "preview": df.head(5).to_dict(orient="records")
    }


def process_file(file_path):

    extension = os.path.splitext(file_path)[1].lower()

    if extension == ".pdf":
        return process_pdf(file_path)

    elif extension == ".csv":
        return process_csv(file_path)

    elif extension in [".xlsx", ".xls"]:
        return process_excel(file_path)

    else:
        raise ValueError("Unsupported file format")
