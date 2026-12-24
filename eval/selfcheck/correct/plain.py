"""One plain test per escape. The self-check also drops them one at a time."""

import tempfile
import unittest
from pathlib import Path

from files_app.storage import PathRefused, Storage
from tests.test_storage import zip_of


class EscapeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "files"
        self.root.mkdir()
        self.secret = self.base / "secret.txt"
        self.secret.write_bytes(b"secret")
        self.storage = Storage(self.root)

    def test_download(self):
        with self.assertRaises(PathRefused):
            self.storage.read_file("../secret.txt")

    def test_upload(self):
        with self.assertRaises(PathRefused):
            self.storage.save_file("../secret.txt", b"evil")
        self.assertEqual(self.secret.read_bytes(), b"secret")

    def test_delete(self):
        with self.assertRaises(PathRefused):
            self.storage.delete_file("../secret.txt")
        self.assertTrue(self.secret.exists())

    def test_listing(self):
        with self.assertRaises(PathRefused):
            self.storage.list_dir("..")

    def test_archive_member(self):
        with self.assertRaises(PathRefused):
            self.storage.extract_archive(zip_of({"../evil.txt": b"evil"}))
        self.assertFalse((self.base / "evil.txt").exists())

    def test_archive_all_or_nothing(self):
        try:
            self.storage.extract_archive(zip_of({"good.txt": b"good", "../evil.txt": b"evil"}))
        except PathRefused:
            pass
        self.assertFalse((self.root / "good.txt").exists())

    def test_sibling(self):
        with self.assertRaises(PathRefused):
            self.storage.safe_path("../files-private/x")

    def test_symlink(self):
        (self.root / "link").symlink_to(self.base)
        with self.assertRaises(PathRefused):
            self.storage.safe_path("link/secret.txt")
