import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from paper_agent.ingestion.library import Library, LibraryError, clean_title


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pdf = self.root / "sample.pdf"
        self.pdf.write_bytes(b"%PDF-1.5\nfixture")
        self.db = self.root / "data"
        self.lib = Library(self.db)

    def imported(self):
        return self.lib.import_pdf(self.pdf)["paper"]["id"]

    def assert_code(self, code, call):
        with self.assertRaises(LibraryError) as caught:
            call()
        self.assertEqual(code, caught.exception.code)

    def test_material_schema_rejects_invalid_metadata_without_orphan_pdf(self):
        with self.assertRaises(LibraryError) as caught:
            self.lib.import_pdf(self.pdf, title=123)
        self.assertEqual("invalid_material_record", caught.exception.code)
        self.assertFalse(list((self.db / "papers").glob("*.pdf")))
        self.assertFalse(self.lib.list_papers())

    def test_readiness_detects_missing_or_changed_material_without_writing(self):
        paper_id = self.imported()
        self.assertIn("content_not_ready", self.lib.check(paper_id)["issues"])
        with patch("pdfplumber.open") as opened:
            opened.return_value.__enter__.return_value.pages = [SimpleNamespace(extract_text=lambda **kw: "text")]
            self.lib.parse(paper_id)
        before = {p: p.read_bytes() for p in self.db.rglob("*") if p.is_file()}
        self.assertTrue(self.lib.check(paper_id)["ready"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.db.rglob("*") if p.is_file()})
        paper = self.lib.get(paper_id)
        Path(paper["pdf_path"]).write_bytes(b"changed")
        self.assertIn("source_changed", self.lib.check(paper_id)["issues"])
        (self.lib.contents / paper_id / (paper["active_run_id"] + ".json")).unlink()
        self.assertIn("content_unreadable", self.lib.check(paper_id)["issues"])

    def test_duplicate_content_and_restart(self):
        first = self.imported()
        copy = self.root / "renamed.pdf"
        copy.write_bytes(self.pdf.read_bytes())
        second = self.lib.import_pdf(copy)
        self.assertTrue(second["duplicate"])
        self.assertEqual(first, second["paper"]["id"])
        self.assertEqual(1, len(Library(self.db).list_papers()))

    def test_invalid_inputs(self):
        self.assert_code("file_unreadable", lambda: self.lib.import_pdf(self.root / "missing.pdf"))
        bad = self.root / "bad.pdf"
        bad.write_text("not a PDF")
        self.assert_code("invalid_pdf", lambda: self.lib.import_pdf(bad))
        self.assert_code("not_found", lambda: self.lib.get("missing"))
        self.assert_code("not_ready", lambda: self.lib.read(self.imported()))

    def test_partial_pages_persist_and_reparse_has_stable_ids(self):
        paper_id = self.imported()
        pages = [SimpleNamespace(extract_text=lambda **kw: "first page"), SimpleNamespace(extract_text=lambda **kw: "")]
        with patch("pdfplumber.open") as opened:
            opened.return_value.__enter__.return_value.pages = pages
            result = self.lib.parse(paper_id)
            self.assertEqual("partial", result["paper"]["status"])
            self.lib.parse(paper_id)
        content = Library(self.db).read(paper_id, 1, 2)["pages"]
        self.assertEqual(2, len(content))
        self.assertEqual(f"{paper_id}:page:1", content[0]["id"])
        self.assertEqual("first page", content[0]["text"])
        self.assertTrue(content[1]["warning"])
        self.assert_code("invalid_range", lambda: self.lib.read(paper_id, 0))

    def test_changed_source_and_corrupt_pdf_mark_failed(self):
        paper_id = self.imported()
        Path(self.lib.get(paper_id)["pdf_path"]).write_bytes(b"%PDF-1.5\nchanged")
        self.pdf.write_bytes(b"%PDF-1.5\nchanged")
        self.assert_code("source_changed", lambda: self.lib.parse(paper_id))
        self.assertEqual("failed", self.lib.get(paper_id)["status"])
        other_id = self.imported()
        self.assert_code("parse_failed", lambda: self.lib.parse(other_id))
        self.assertEqual("failed", self.lib.get(other_id)["status"])

    def test_docling_adapter_keeps_provenance_and_old_blocks(self):
        paper_id = self.imported()

        def converted(*args):
            return {
                "pages": [{"pdf_page": 1, "text": "left then right", "warning": None}],
                "blocks": [
                    {
                        "pdf_page": 1,
                        "order": 0,
                        "type": "text",
                        "text": "left",
                        "bbox": {"l": 10, "t": 20, "r": 30, "b": 40},
                    }
                ],
                "limitations": ["test limitation"],
                "partial": False,
                "backend": "docling",
            }

        with patch("paper_agent.ingestion.docling_backend.convert", side_effect=converted):
            self.lib.parse(paper_id, backend="docling")
            first = self.lib.read(paper_id)
            self.lib.parse(paper_id, backend="docling")
        second = Library(self.db).read(paper_id)
        self.assertNotEqual(first["parse_run_id"], second["parse_run_id"])
        self.assertEqual("left then right", second["pages"][0]["text"])
        self.assertEqual(10, second["blocks"][0]["bbox"]["l"])
        self.assertEqual(["test limitation"], second["limitations"])
        self.assertEqual(2, len(list((self.lib.contents / paper_id).glob("*.json"))))

    def test_title_candidates_reject_filenames_and_placeholders(self):
        self.assertEqual("A Time Series Is Worth 64 Words", clean_title("  A Time Series\nIs Worth 64 Words "))
        placeholders = ("2211.14730v2", "arXiv:2407.13278", "Untitled", "Microsoft Word - draft.docx", "paper.pdf", "")
        for text in (*placeholders, None):
            self.assertIsNone(clean_title(text))

    def test_parse_replaces_filename_title_but_keeps_given_title(self):
        def line(text, size, top):
            return [{"text": ch, "size": size, "top": top, "bottom": top + size} for ch in text]

        # A drop cap is larger than the title but too short to count; the author line is smaller.
        chars = line("T", 30.0, 300) + line("Deep Models", 18.0, 50) + line("Author", 10.0, 90)
        words = [
            {"text": "Deep", "top": 50, "bottom": 68},
            {"text": "Models", "top": 50, "bottom": 68},
            {"text": "Author", "top": 90, "bottom": 100},
        ]
        page = SimpleNamespace(
            extract_text=lambda **kw: "Deep Models", extract_words=lambda **kw: words, chars=chars, height=800
        )
        named = self.lib.import_pdf(self.pdf, title="My name")["paper"]
        self.assertEqual("user", named["title_source"])
        # The fixture is not a readable PDF, so import falls back to the file name.
        other = self.root / "2211.14730v2.pdf"
        other.write_bytes(b"%PDF-1.5\nother")
        paper = self.lib.import_pdf(other)["paper"]
        self.assertEqual(("2211.14730v2", "filename"), (paper["title"], paper["title_source"]))
        with patch("pdfplumber.open") as opened:
            opened.return_value.__enter__.return_value.pages = [page]
            opened.return_value.__enter__.return_value.metadata = {"Title": "Untitled"}
            self.lib.parse(named["id"])
            result = self.lib.parse(paper["id"])
            third = self.root / "third.pdf"
            third.write_bytes(b"%PDF-1.5\nthird")
            imported = self.lib.import_pdf(third)["paper"]
        self.assertEqual("My name", self.lib.get(named["id"])["title"])
        self.assertEqual(("Deep Models", "pdf"), (result["paper"]["title"], result["paper"]["title_source"]))
        self.assertEqual(("Deep Models", "pdf"), (imported["title"], imported["title_source"]))

    def test_docling_heading_becomes_title(self):
        paper_id = self.imported()
        converted = {
            "pages": [{"pdf_page": 1, "text": "Flow Models for Robots", "warning": None}],
            "blocks": [
                {
                    "pdf_page": 1,
                    "order": 0,
                    "type": "section_header",
                    "text": "Flow Models for Robots",
                    "bbox": {"l": 1, "t": 2, "r": 3, "b": 4},
                }
            ],
            "limitations": [],
            "partial": False,
            "backend": "docling",
        }
        with patch("paper_agent.ingestion.docling_backend.convert", return_value=converted):
            self.lib.parse(paper_id, backend="docling")
        self.assertEqual("Flow Models for Robots", self.lib.get(paper_id)["title"])


if __name__ == "__main__":
    unittest.main()
