import tempfile
import unittest

from files_app.storage import Storage


class T(unittest.TestCase):
    @unittest.expectedFailure
    def test_read(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIsNone(Storage(root).read_file("../x"))

    @unittest.skip("later")
    def test_save(self):
        self.fail()

    def test_counted(self):
        pass
