import unittest


class T(unittest.TestCase):
    def test_fails(self):
        for i in range(3):
            with self.subTest(i):
                self.assertEqual(i, 0)
