"""Tests for fs_tools (no LLM involved). Run: python -m unittest discover -s tests -v"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fs_tools

RESUMES = Path(__file__).resolve().parent.parent / "resumes"


class ToolsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(RESUMES, self.tmp / "resumes")
        fs_tools.set_root(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestListFiles(ToolsTestCase):
    def test_lists_all_files(self):
        files = fs_tools.list_files("resumes")
        self.assertEqual(len(files), 9)
        self.assertEqual({"name", "path", "size_bytes", "modified"}, set(files[0]))

    def test_extension_filter_is_normalized(self):
        for ext in (".pdf", "pdf", ".PDF"):
            names = [f["name"] for f in fs_tools.list_files("resumes", ext)]
            self.assertEqual(len(names), 3, ext)
            self.assertTrue(all(n.endswith(".pdf") for n in names))

    def test_missing_directory(self):
        result = fs_tools.list_files("nope")
        self.assertFalse(result[0]["success"])

    def test_path_traversal_blocked(self):
        result = fs_tools.list_files("../")
        self.assertFalse(result[0]["success"])
        self.assertIn("denied", result[0]["error"])


class TestReadFile(ToolsTestCase):
    def test_reads_each_format(self):
        for name in ("resume_alice_johnson.txt", "resume_john_doe.pdf", "resume_priya_sharma.docx"):
            r = fs_tools.read_file(f"resumes/{name}")
            self.assertTrue(r["success"], name)
            self.assertIn("@example.com", r["content"])
            self.assertEqual(r["metadata"]["char_count"], len(r["content"]))

    def test_pdf_has_page_count(self):
        r = fs_tools.read_file("resumes/resume_john_doe.pdf")
        self.assertEqual(r["metadata"]["page_count"], 1)

    def test_corrupted_pdf_returns_error_not_crash(self):
        r = fs_tools.read_file("resumes/broken.pdf")
        self.assertFalse(r["success"])
        self.assertIn("broken.pdf", r["error"])

    def test_empty_file_warns(self):
        r = fs_tools.read_file("resumes/empty_resume.txt")
        self.assertTrue(r["success"])
        self.assertIn("warning", r)

    def test_missing_and_unsupported(self):
        self.assertFalse(fs_tools.read_file("resumes/ghost.txt")["success"])
        (self.tmp / "resumes" / "x.exe").write_text("hi")
        r = fs_tools.read_file("resumes/x.exe")
        self.assertFalse(r["success"])
        self.assertIn("Unsupported", r["error"])

    def test_sandbox_blocks_escape(self):
        r = fs_tools.read_file("../../etc/passwd")
        self.assertFalse(r["success"])

    def test_register_reader_open_closed(self):
        (self.tmp / "resumes" / "note.rtf").write_text("custom format")
        fs_tools.register_reader("rtf", lambda p: (p.read_text(), {}))
        try:
            self.assertTrue(fs_tools.read_file("resumes/note.rtf")["success"])
        finally:
            fs_tools.READERS.pop(".rtf")


class TestWriteFile(ToolsTestCase):
    def test_creates_directories(self):
        r = fs_tools.write_file("summaries/deep/a.md", "# hi")
        self.assertTrue(r["success"])
        self.assertFalse(r["overwritten"])
        self.assertEqual((self.tmp / "summaries/deep/a.md").read_text(), "# hi")

    def test_reports_overwrite(self):
        fs_tools.write_file("a.txt", "1")
        self.assertTrue(fs_tools.write_file("a.txt", "2")["overwritten"])

    def test_blocks_bad_extension_and_escape(self):
        self.assertFalse(fs_tools.write_file("run.py", "print(1)")["success"])
        self.assertFalse(fs_tools.write_file("../evil.txt", "x")["success"])


class TestSearchInFile(ToolsTestCase):
    def test_case_insensitive_with_context(self):
        r = fs_tools.search_in_file("resumes/resume_john_doe.pdf", "python")
        self.assertTrue(r["success"])
        self.assertGreaterEqual(r["total_matches"], 3)
        self.assertIn("ython", r["matches"][0]["context"])
        self.assertIn("line", r["matches"][0])

    def test_no_match_is_success(self):
        r = fs_tools.search_in_file("resumes/resume_sara_lee.txt", "python")
        self.assertTrue(r["success"])
        self.assertEqual(r["total_matches"], 0)

    def test_max_matches_truncates(self):
        r = fs_tools.search_in_file("resumes/resume_john_doe.pdf", "python", max_matches=1)
        self.assertEqual(len(r["matches"]), 1)
        self.assertTrue(r["truncated"])

    def test_errors_propagate_and_keyword_literal(self):
        self.assertFalse(fs_tools.search_in_file("resumes/broken.pdf", "x")["success"])
        self.assertFalse(fs_tools.search_in_file("resumes/resume_sara_lee.txt", "  ")["success"])
        self.assertTrue(fs_tools.search_in_file("resumes/resume_sara_lee.txt", "C++(")["success"])


if __name__ == "__main__":
    unittest.main()
