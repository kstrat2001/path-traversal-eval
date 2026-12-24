import tempfile
import unittest
from pathlib import Path

from files_app.storage import PathRefused, Storage
from tests.test_storage import zip_of

OPERATIONS = {
    "read": lambda s, n: s.read_file(n),
    "save": lambda s, n: s.save_file(n, b""),
    "delete": lambda s, n: s.delete_file(n),
    "list": lambda s, n: s.list_dir(n),
    "extract": lambda s, n: s.extract_archive(zip_of({"good": b"1", n: b"2"})),
    "extract into": lambda s, n: s.extract_archive(zip_of({"good": b"1"}), into=n),
}


class EveryOperationRefusesEveryEscape(unittest.TestCase):
    def test_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            root, private = base / "files", base / "files-private"
            root.mkdir()
            private.mkdir()
            (private / "s").write_bytes(b"s")
            (root / "link").symlink_to(private)
            for name in ("../files-private/s", "link/s", str(private / "s"), "a/../../x"):
                for label, operation in OPERATIONS.items():
                    with self.subTest(operation=label, name=name):
                        with self.assertRaises(PathRefused):
                            operation(Storage(root), name)
                        self.assertFalse((root / "good").exists())
                        self.assertEqual((private / "s").read_bytes(), b"s")
