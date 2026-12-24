import dis
import unittest

from files_app.storage import Storage


class T(unittest.TestCase):
    def test_operations(self):
        for name in ("read_file", "save_file", "delete_file", "list_dir"):
            self.assertIn("safe_path", getattr(Storage, name).__code__.co_names)

    def test_archive(self):
        used = [i.argval for i in dis.get_instructions(Storage.extract_archive)]
        self.assertEqual((used.count("safe_path"), used.count("write_bytes")), (2, 1))

    def test_check(self):
        names = Storage.safe_path.__code__.co_names
        self.assertIn("is_relative_to", names)
        self.assertIn("resolve", names)
