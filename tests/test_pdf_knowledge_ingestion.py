import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.engines.pdf_knowledge_ingestion import PDFKnowledgeIngestion

class PDFKnowledgeIngestionTests(unittest.TestCase):
    def test_rejects_non_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "notes.txt"
            path.write_text("not a pdf")
            self.assertEqual(PDFKnowledgeIngestion().ingest(path)["status"], "unsupported_file")

    def test_rejects_bad_pdf_signature(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.pdf"
            path.write_bytes(b"not a pdf")
            self.assertEqual(PDFKnowledgeIngestion().ingest(path)["status"], "invalid_pdf")

    def test_page_limit_is_bounded(self):
        self.assertEqual(PDFKnowledgeIngestion(max_pages=999999).max_pages, 500)

    def test_missing_dependency_is_explicit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "valid.pdf"
            path.write_bytes(b"%PDF-1.4")
            with patch.dict("sys.modules", {"pypdf": None}):
                result = PDFKnowledgeIngestion().ingest(path)
            self.assertEqual(result["status"], "pdf_dependency_unavailable")

    def test_scanned_page_requires_ocr(self):
        class Page:
            def extract_text(self): return ""
        class Reader:
            is_encrypted = False
            pages = [Page()]
        class FakePdfReader:
            def __new__(cls, *args, **kwargs): return Reader()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scan.pdf"
            path.write_bytes(b"%PDF-1.4 fake fixture")
            with patch("pypdf.PdfReader", FakePdfReader):
                result = PDFKnowledgeIngestion().ingest(path)
            self.assertEqual(result["pages"][0]["status"], "ocr_required")
            self.assertEqual(result["pages"][0]["citation"]["page"], 1)

if __name__ == "__main__":
    unittest.main()
