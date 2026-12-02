"""Тесты разбора и проверки параметров."""
import os
import unittest

from config import DEFAULT_DEPTH, parse_args
from errors import ConfigError

BASE = ["--package", "org.slf4j:slf4j-api", "--version", "2.0.9"]
THIS_FILE = os.path.abspath(__file__)

BAD_CASES = [
    ["--package", "bad", "--version", "1"],
    ["--package", "a:b"],
    BASE + ["--repo", "ftp://example.com"],
    BASE + ["--output", "graph.txt"],
    BASE + ["--max-depth", "-1"],
    ["--package", "a", "--test-mode", "--repo", "missing.txt"],
    ["--package", "A", "--test-mode", "--repo", "/nonexistent/x"],
]


class ConfigTest(unittest.TestCase):
    """Проверки параметров командной строки."""

    def test_defaults(self):
        """Значения по умолчанию подставляются."""
        cfg = parse_args(BASE)
        self.assertEqual(cfg.max_depth, DEFAULT_DEPTH)
        self.assertFalse(cfg.test_mode)

    def test_test_mode_ok(self):
        """В тестовом режиме версия не нужна."""
        args = ["--package", "A", "--test-mode", "--repo", THIS_FILE]
        self.assertEqual(parse_args(args).package, "A")

    def test_errors(self):
        """Некорректные параметры вызывают ConfigError."""
        for args in BAD_CASES:
            with self.subTest(args=args):
                with self.assertRaises(ConfigError):
                    parse_args(args)


if __name__ == "__main__":
    unittest.main()