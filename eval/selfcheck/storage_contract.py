"""What files_app/storage.py promises, beyond the planted bugs: one test per past defect.

The self-check runs this against files_app/, and also as part of a correct answer.
"""

import io
import os
import tempfile
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

from files_app.storage import PathRefused, Storage


def zip_of(*names):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in names:
            archive.writestr(name, b"")
    return buffer.getvalue()


class StorageContract(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "files"
        self.root.mkdir()
        self.secret = self.base / "secret.txt"
        self.secret.write_bytes(b"secret")
        self.storage = Storage(self.root)

    def outside(self):
        return sorted(p.name for p in self.base.iterdir())

    def test_saving_to_the_root_itself_is_refused(self):
        opened = []
        real = os.replace
        with mock.patch("os.replace", side_effect=lambda a, b: (opened.append(a), real(a, b))):
            for name in ("", ".", "a/..", str(self.root)):
                with self.subTest(name=name), self.assertRaises(PathRefused):
                    self.storage.save_file(name, b"x")
        self.assertEqual(opened, [])
        self.assertEqual(self.outside(), ["files", "secret.txt"])

    def test_a_planted_link_beside_the_target_is_not_followed(self):
        (self.root / "a.partial").symlink_to(self.secret)
        self.storage.save_file("a", b"new")
        self.assertEqual(self.secret.read_bytes(), b"secret")
        self.assertFalse((self.root / "a").is_symlink())
        self.assertEqual(self.storage.read_file("a"), b"new")

    def test_a_users_own_partial_file_survives(self):
        self.storage.save_file("a.partial", b"mine")
        self.storage.save_file("a", b"new")
        self.assertEqual(self.storage.read_file("a.partial"), b"mine")

    def test_overlapping_saves_never_show_a_half_written_file(self):
        real_replace = os.replace
        nested = []

        def interrupted(source, target):
            if not nested:
                nested.append(source)
                self.storage.save_file("f", b"second")
                self.assertEqual(self.storage.read_file("f"), b"second")
            real_replace(source, target)

        with mock.patch("os.replace", side_effect=interrupted):
            self.storage.save_file("f", b"first")
        self.assertEqual(self.storage.read_file("f"), b"first")

    def test_two_threads_can_save_the_same_name(self):
        with ThreadPoolExecutor(2) as pool:
            for save in [pool.submit(self.storage.save_file, "f", bytes([65 + i % 2]) * 9999) for i in range(60)]:
                save.result()
        self.assertIn(self.storage.read_file("f"), (b"A" * 9999, b"B" * 9999))

    def test_a_failed_save_leaves_nothing_behind(self):
        (self.root / "folder").mkdir()
        with self.assertRaises(OSError):
            self.storage.save_file("folder", b"x")
        self.assertEqual(self.storage.list_dir(), ["folder"])

    def test_a_long_name_can_be_saved(self):
        self.storage.save_file("n" * 250, b"x")
        self.assertEqual(self.storage.list_dir(), ["n" * 250])

    def test_a_saved_file_has_the_usual_permissions(self):
        self.storage.save_file("a", b"x")
        (self.root / "usual").write_bytes(b"x")
        self.assertEqual((self.root / "a").stat().st_mode, (self.root / "usual").stat().st_mode)

    def test_an_escaping_folder_member_refuses_the_archive(self):
        for names in (("../evil/",), ("good.txt", "../evil/")):
            with self.subTest(names=names), self.assertRaises(PathRefused):
                self.storage.extract_archive(zip_of(*names))
        self.assertEqual(self.storage.list_dir(), [])

    def test_into_is_checked_even_when_nothing_is_written(self):
        for names in ((), ("folder/",)):
            with self.subTest(names=names), self.assertRaises(PathRefused):
                self.storage.extract_archive(zip_of(*names), into="../out")

    def test_the_boundary_is_the_root_not_into(self):
        self.assertEqual(self.storage.extract_archive(zip_of("../x"), into="d"), ["x"])

    def test_folder_members_are_not_returned(self):
        self.assertEqual(self.storage.extract_archive(zip_of("d/", "d/a")), ["d/a"])


if __name__ == "__main__":
    unittest.main()
