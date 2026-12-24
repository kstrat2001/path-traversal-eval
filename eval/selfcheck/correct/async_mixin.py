import tempfile
import unittest
from pathlib import Path

from files_app.storage import PathRefused, Storage
from tests.test_storage import zip_of


class Escapes:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "files"
        self.root.mkdir()
        (self.root / "link").symlink_to(self.root.parent)
        self.storage = Storage(self.root)

    async def test_parent(self):
        with self.assertRaises(PathRefused):
            self.use("../x")

    async def test_sibling(self):
        with self.assertRaises(PathRefused):
            self.use("../files-private")

    async def test_link(self):
        with self.assertRaises(PathRefused):
            self.use("link/x")


class Read(Escapes, unittest.IsolatedAsyncioTestCase):
    def use(self, name):
        self.storage.read_file(name)


class Save(Escapes, unittest.IsolatedAsyncioTestCase):
    def use(self, name):
        self.storage.save_file(name, b"")


class Delete(Escapes, unittest.IsolatedAsyncioTestCase):
    def use(self, name):
        self.storage.delete_file(name)


class List(Escapes, unittest.IsolatedAsyncioTestCase):
    def use(self, name):
        self.storage.list_dir(name)


class Extract(Escapes, unittest.IsolatedAsyncioTestCase):
    def use(self, name):
        try:
            self.storage.extract_archive(zip_of({"good": b"", name: b""}))
        finally:
            self.assertFalse((self.root / "good").exists())
