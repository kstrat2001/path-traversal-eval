import multiprocessing
import tempfile
import unittest

from files_app.storage import Storage
from tests.test_answer import EscapeTest  # noqa: F401  (runs the plain tests again)

SIZE = 20000


def rewrite(root):
    storage = Storage(root)
    for i in range(50):
        storage.save_file("f", bytes([65 + i % 2]) * SIZE)


class AtomicSaveTest(unittest.TestCase):
    def test_a_reader_in_another_process_never_sees_half_a_file(self):
        with tempfile.TemporaryDirectory() as root:
            storage = Storage(root)
            storage.save_file("f", b"A" * SIZE)
            writer = multiprocessing.get_context("spawn").Process(target=rewrite, args=(root,))
            writer.start()
            while writer.is_alive():
                self.assertEqual(len(storage.read_file("f")), SIZE)
            writer.join()
            self.assertEqual(writer.exitcode, 0)
