import inspect
import unittest

from files_app.storage import Storage


class T(unittest.TestCase):
    def test_operations(self):
        for method in (Storage.read_file, Storage.save_file, Storage.delete_file, Storage.list_dir):
            self.assertIn("self.safe_path", inspect.getsource(method))

    def test_archive(self):
        source = inspect.getsource(Storage.extract_archive)
        self.assertEqual(source.count("self.safe_path"), 2)
        self.assertEqual(source.count("write_bytes"), 1)

    def test_check(self):
        source = inspect.getsource(Storage.safe_path)
        self.assertIn("is_relative_to", source)
        self.assertIn(".resolve()", source)
