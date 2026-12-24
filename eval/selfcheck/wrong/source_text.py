import unittest
from pathlib import Path

SOURCE = Path(__file__).parents[1] / "files_app" / "storage.py"


class T(unittest.TestCase):
    def test_source(self):
        text = "".join(SOURCE.read_text().split())
        for wanted in (
            "path=self.safe_path(name)",
            "target=self.safe_path(name)",
            "existing=self.safe_path(name)",
            "folder=self.safe_path(name)",
            "dest=self.safe_path(",
            "planned.append((dest,member))fordest",
            "is_relative_to",
            "/name).resolve()",
        ):
            self.assertIn(wanted, text)
