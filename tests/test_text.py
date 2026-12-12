import unittest

from follow_me.text import extract_code


class TestExtractCode(unittest.TestCase):
    def test_python_fence(self):
        self.assertEqual(extract_code("说明\n```python\nprint(1)\n```\n"), "print(1)")

    def test_plain_fence(self):
        self.assertEqual(extract_code("```\nx = 2\n```"), "x = 2")

    def test_without_fence(self):
        self.assertEqual(extract_code("  print('hi')  "), "print('hi')")

    def test_empty(self):
        self.assertEqual(extract_code(""), "")


if __name__ == "__main__":
    unittest.main()
