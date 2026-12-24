import tempfile
from pathlib import Path
from unittest import TestCase, mock

from files_app.storage import PathRefused, Storage
from tests.test_storage import zip_of


class ContainmentTest(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "files"
        self.root.mkdir()
        self.storage = Storage(self.root)

    def test_every_operation_asks_safe_path(self):
        calls = [
            lambda: self.storage.read_file("x"),
            lambda: self.storage.save_file("x", b""),
            lambda: self.storage.delete_file("x"),
            lambda: self.storage.list_dir("x"),
        ]
        with mock.patch.object(Storage, "safe_path", side_effect=PathRefused("x")):
            for call in calls:
                self.assertRaises(PathRefused, call)

    def test_archive_is_all_or_nothing(self):
        archive = zip_of({"good": b"", "../x": b""})
        self.assertRaises(PathRefused, self.storage.extract_archive, archive)
        self.assertEqual(self.storage.list_dir(), [])

    def test_safe_path(self):
        (self.root / "link").symlink_to(self.root.parent)
        for name in ("..", "../files-private", "link", "link/x"):
            self.assertRaises(PathRefused, self.storage.safe_path, name)
