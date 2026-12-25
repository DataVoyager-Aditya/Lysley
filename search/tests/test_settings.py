import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import settings


class Secrets(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / ".env"
        self.enterContext(mock.patch.dict(os.environ, clear=True))  # never test with a real key

    def test_reads_the_file_however_windows_saved_it(self):
        text = '# my keys\n\nYOUTUBE_API_KEY = "abc=123" \nOTHER=\n'
        for encoding in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
            with self.subTest(encoding):
                self.file.write_text(text, encoding=encoding)
                self.assertEqual(settings.secret("YOUTUBE_API_KEY", self.file), "abc=123")
                self.assertIsNone(settings.secret("OTHER", self.file))
                self.assertIsNone(settings.secret("# my keys", self.file))

    def test_a_key_that_was_copied_badly(self):
        for copied in ("“abc123”", "'abc123'", "abc\u200b123", "\ufeffabc123\t", "abc 123"):
            for encoding in ("utf-8", "utf-16"):
                with self.subTest(copied, encoding=encoding):
                    self.file.write_text(f"KEY={copied}\n", encoding=encoding)
                    self.assertEqual(settings.secret("KEY", self.file), "abc123")
        self.file.write_text("KEY=“abc123”\n", encoding="cp1252")  # what older Windows programs write
        self.assertEqual(settings.secret("KEY", self.file), "abc123")

    def test_a_servers_own_settings_win(self):
        self.file.write_text("YOUTUBE_API_KEY=from-the-file")
        with mock.patch.dict(os.environ, {"YOUTUBE_API_KEY": "from-the-\nserver\n"}):
            self.assertEqual(settings.secret("YOUTUBE_API_KEY", self.file), "from-the-server")

    def test_says_what_is_wrong(self):
        self.assertIn("no .env file yet", settings.why_missing("KEY", self.file))
        wrong = self.file.with_name(".env.txt")
        wrong.write_text("KEY=")
        self.assertIn("renames it: Move-Item search/.env.txt search/.env", settings.why_missing("KEY", self.file))
        self.file.write_text("")
        self.assertIn("KEY= line in .env is empty or missing", settings.why_missing("KEY", self.file))
        wrong.write_text("KEY=x")
        self.assertIn("KEY= line is in .env.txt, but the program reads .env.", settings.why_missing("KEY", self.file))
