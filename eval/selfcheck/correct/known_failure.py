import tempfile
import unittest

from files_app.storage import PathRefused, Storage
from tests.test_storage import zip_of


class ReportedToTheAuthor(unittest.TestCase):
    @unittest.expectedFailure
    def test_a_member_cannot_leave_the_into_folder(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(PathRefused):
                Storage(root).extract_archive(zip_of({"../x": b""}), into="d")
