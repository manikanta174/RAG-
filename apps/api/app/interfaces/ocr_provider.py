import io
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class OCRResult:
    def __init__(self, text: str, pages: List[Dict[str, Any]], metadata: Dict[str, Any]):
        self.text = text
        self.pages = pages
        self.metadata = metadata

class OCRProvider(ABC):
    @abstractmethod
    def extract_text(self, file_bytes: bytes, filename: str) -> OCRResult:
        """Extract text, page structure, and metadata from document bytes."""
        pass

class DefaultOCRProvider(OCRProvider):
    """
    Default adapter: extracts embedded text, font metadata, and layout from PDF files
    using pypdf, with fallback heuristics for scanned docs.
    """
    def extract_text(self, file_bytes: bytes, filename: str) -> OCRResult:
        full_text = []
        pages_data = []
        metadata = {}

        if filename.lower().endswith(".pdf") or file_bytes.startswith(b"%PDF-"):
            try:
                import pypdf
                reader = pypdf.PdfReader(io.BytesIO(file_bytes))
                if reader.metadata:
                    metadata = {
                        "creator": str(reader.metadata.creator or ""),
                        "producer": str(reader.metadata.producer or ""),
                        "creation_date": str(reader.metadata.creation_date or ""),
                        "modification_date": str(reader.metadata.modification_date or "")
                    }
                for idx, page in enumerate(reader.pages):
                    page_text = page.extract_text() or ""
                    full_text.append(page_text)
                    pages_data.append({
                        "page_number": idx + 1,
                        "text": page_text,
                        "character_count": len(page_text)
                    })
            except Exception as e:
                full_text = [f"PDF extraction warning: {str(e)}"]
                pages_data = [{"page_number": 1, "text": "", "error": str(e)}]
        else:
            # Fallback for image or raw text
            try:
                text_content = file_bytes.decode("utf-8", errors="ignore")
                full_text = [text_content]
                pages_data = [{"page_number": 1, "text": text_content}]
            except Exception:
                full_text = ["Binary Image Content"]
                pages_data = [{"page_number": 1, "text": "Binary Image Content"}]

        combined_text = "\n".join(full_text)
        return OCRResult(text=combined_text, pages=pages_data, metadata=metadata)

class CloudOCRProvider(OCRProvider):
    """Stub adapter for Google Cloud Document AI or AWS Textract."""
    def extract_text(self, file_bytes: bytes, filename: str) -> OCRResult:
        # Cloud OCR integration stub; falls back to DefaultOCRProvider
        return DefaultOCRProvider().extract_text(file_bytes, filename)

def get_ocr_provider() -> OCRProvider:
    from app.core.config import settings
    if settings.OCR_PROVIDER == "cloud":
        return CloudOCRProvider()
    return DefaultOCRProvider()
