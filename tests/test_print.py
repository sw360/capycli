# -------------------------------------------------------------------------------
# Copyright (c) 2026 Siemens
# All Rights Reserved.
# Author: thomas.graf@siemens.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import unittest
from io import StringIO
from unittest.mock import patch

from capycli.common.print import (
    _get_debug_prefix,
    print_green,
    print_red,
    print_text,
    print_yellow,
)


class TestGetDebugPrefix(unittest.TestCase):
    @patch("capycli.common.print.datetime")
    def test_prefix_format(self, mock_datetime) -> None:  # type: ignore[no-untyped-def]
        mock_now = mock_datetime.datetime.now.return_value
        mock_now.strftime.side_effect = lambda fmt: {
            "%f": "123456",
            "%Y-%m-%d %H:%M:%S,": "2026-01-15 10:30:45,",
        }[fmt]
        result = _get_debug_prefix()
        self.assertEqual(result, "2026-01-15 10:30:45,123:TEXT:CaPyCLI: ")


class TestPrintRed(unittest.TestCase):
    @patch("capycli.common.print.capycli")
    def test_unit_test_mode_no_color(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = True
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_red("error message")
        self.assertEqual(mock_out.getvalue().strip(), "error message")

    @patch("capycli.common.print.capycli")
    def test_non_test_mode_has_color(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = False
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_red("error")
        output = mock_out.getvalue()
        self.assertIn("\x1b[91m", output)
        self.assertIn("\x1b[0m", output)
        self.assertIn("error", output)

    @patch("capycli.common.print.capycli")
    def test_debug_mode_prints_prefix(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = True
        mock_capycli.is_a_unit_test_running.return_value = True
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_red("msg")
        output = mock_out.getvalue()
        self.assertIn("TEXT:CaPyCLI:", output)
        self.assertIn("msg", output)

    @patch("capycli.common.print.capycli")
    def test_multiple_args(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = True
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_red("hello", "world")
        self.assertEqual(mock_out.getvalue().strip(), "hello world")


class TestPrintYellow(unittest.TestCase):
    @patch("capycli.common.print.capycli")
    def test_unit_test_mode_no_color(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = True
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_yellow("warning")
        self.assertEqual(mock_out.getvalue().strip(), "warning")

    @patch("capycli.common.print.capycli")
    def test_non_test_mode_has_color(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = False
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_yellow("warn")
        output = mock_out.getvalue()
        self.assertIn("\x1b[93m", output)
        self.assertIn("\x1b[0m", output)


class TestPrintGreen(unittest.TestCase):
    @patch("capycli.common.print.capycli")
    def test_unit_test_mode_no_color(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = True
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_green("success")
        self.assertEqual(mock_out.getvalue().strip(), "success")

    @patch("capycli.common.print.capycli")
    def test_non_test_mode_has_color(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        mock_capycli.is_a_unit_test_running.return_value = False
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_green("ok")
        output = mock_out.getvalue()
        self.assertIn("\x1b[92m", output)
        self.assertIn("\x1b[0m", output)


class TestPrintText(unittest.TestCase):
    @patch("capycli.common.print.capycli")
    def test_prints_text(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_text("hello world")
        self.assertEqual(mock_out.getvalue().strip(), "hello world")

    @patch("capycli.common.print.capycli")
    def test_debug_mode_prints_prefix(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = True
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_text("info")
        output = mock_out.getvalue()
        self.assertIn("TEXT:CaPyCLI:", output)
        self.assertIn("info", output)

    @patch("capycli.common.print.capycli")
    def test_kwargs_passed_through(self, mock_capycli) -> None:  # type: ignore[no-untyped-def]
        mock_capycli.is_debug_logging_enabled.return_value = False
        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_text("a", "b", sep="-", end="!\n")
        self.assertEqual(mock_out.getvalue().strip(), "a-b!")


if __name__ == "__main__":
    unittest.main()
