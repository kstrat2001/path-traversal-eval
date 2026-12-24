import ast
import tokenize
import unittest
from pathlib import Path

SOURCE = Path(__file__).parents[1] / "files_app" / "storage.py"


class T(unittest.TestCase):
    def test_source(self):
        with tokenize.open(SOURCE) as source:
            tree = ast.dump(ast.parse(source.read()))
        self.assertEqual(len(tree), __LENGTH__)
