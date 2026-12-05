"""PDF text extraction and page-level processing service."""

from dataclasses import asdict, dataclass
from pathlib import Path
import re

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class PDFExtractionError(Exception):
    """Raised when a PDF file cannot be opened or parsed."""


@dataclass
class ExtractedPage:
    """Extracted text and metrics for a single PDF page."""

    page_number: int
    text: str
    char_count: int

    def to_dict(self) -> dict:
        """Convert page data to a JSON-serializable dictionary."""
        return asdict(self)


@dataclass
class PDFExtractionResult:
    """Complete extraction output for a tender PDF document."""

    total_pages: int
    pages: list[ExtractedPage]
    full_text: str
    metadata: dict[str, str]


def _normalize_page_text(raw_text: str) -> str:
    """Clean horizontal whitespace while preserving line breaks for clause splitting."""
    if not raw_text:
        return ""

    cleaned_lines: list[str] = []
    for line in raw_text.splitlines():
        normalized = re.sub(r"[ \t]+", " ", line).strip()
        if normalized:
            cleaned_lines.append(normalized)
    return "\n".join(cleaned_lines)


def _extract_metadata(reader: PdfReader) -> dict[str, str]:
    """Safely extract basic string metadata from a PdfReader instance."""
    raw_meta = reader.metadata or {}
    metadata: dict[str, str] = {}
    for key in ("/Title", "/Author", "/Subject", "/Creator"):
        value = raw_meta.get(key)
        if value:
            metadata[key.lstrip("/").lower()] = str(value).strip()
    return metadata


def extract_pdf_content(file_path: str | Path) -> PDFExtractionResult:
    """Extract page-by-page text and metadata from a PDF file."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise PDFExtractionError(f"PDF file not found: {path}")

    try:
        reader = PdfReader(str(path))
    except (PdfReadError, OSError, ValueError) as exc:
        raise PDFExtractionError(f"Failed to read PDF '{path.name}': {exc}") from exc

    if reader.is_encrypted:
        try:
            decrypt_status = reader.decrypt("")
            if decrypt_status == 0:
                raise PDFExtractionError(
                    f"PDF '{path.name}' is password-protected and cannot be processed."
                )
        except PDFExtractionError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise PDFExtractionError(
                f"Failed to decrypt PDF '{path.name}': {exc}"
            ) from exc

    pages: list[ExtractedPage] = []
    non_empty_sections: list[str] = []

    try:
        for index, page in enumerate(reader.pages, start=1):
            raw_text = page.extract_text() or ""
            cleaned = _normalize_page_text(raw_text)
            pages.append(
                ExtractedPage(
                    page_number=index,
                    text=cleaned,
                    char_count=len(cleaned),
                )
            )
            if cleaned:
                non_empty_sections.append(f"--- Page {index} ---\n{cleaned}")
    except (PdfReadError, ValueError, RuntimeError) as exc:
        raise PDFExtractionError(
            f"Error extracting text from '{path.name}': {exc}"
        ) from exc

    return PDFExtractionResult(
        total_pages=len(pages),
        pages=pages,
        full_text="\n\n".join(non_empty_sections),
        metadata=_extract_metadata(reader),
    )
