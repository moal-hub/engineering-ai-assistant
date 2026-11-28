import logging
from pathlib import Path

from pypdf import PdfReader

from app.exceptions import PDFExtractionError
from app.utils.text_cleaning import clean_text

logger = logging.getLogger(__name__)


def extract_pages(pdf_path: Path) -> tuple[list[dict], int]:
    """
    Read a PDF and return (pages, page_count).
    `pages` is a list like [{"page_number": 1, "text": "..."}, ...]
    Pages with no extractable text are left out.
    """
    try:
        reader = PdfReader(pdf_path)

        if reader.is_encrypted and reader.decrypt("") == 0:
            raise PDFExtractionError("This PDF is password-protected and cannot be read.")

        pages = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = clean_text(page.extract_text() or "")
            if text:
                pages.append({"page_number": page_number, "text": text})
        page_count = len(reader.pages)

    except PDFExtractionError:
        raise
    except Exception as error:
        logger.warning("PDF extraction failed: %s", type(error).__name__)
        raise PDFExtractionError("Could not read this PDF. The file may be corrupted.") from error

    if not pages:
        raise PDFExtractionError(
            "No text could be extracted. The PDF may contain only scanned images."
        )
    return pages, page_count
