# -------------------------------------------------------------------------------
# Copyright (c) 2026 Siemens
# All Rights Reserved.
# Author: thomas.graf@siemens.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import unittest
from unittest.mock import patch

from cyclonedx.model.component import Component

from capycli.common.script_support import ScriptSupport, printProgressBar


class TestPrintProgressBar(unittest.TestCase):
    def test_progress_zero(self) -> None:
        out = self.capture_stdout(printProgressBar, 0, 10, prefix="Test", suffix="Done")
        self.assertIn("0.0%", out)
        self.assertIn("Test", out)
        self.assertIn("Done", out)

    def test_progress_half(self) -> None:
        out = self.capture_stdout(printProgressBar, 5, 10)
        self.assertIn("50.0%", out)

    def test_progress_complete(self) -> None:
        out = self.capture_stdout(printProgressBar, 10, 10)
        self.assertIn("100.0%", out)

    def test_custom_decimals(self) -> None:
        out = self.capture_stdout(printProgressBar, 1, 3, decimals=2)
        self.assertIn("33.33%", out)

    def test_custom_length(self) -> None:
        out = self.capture_stdout(printProgressBar, 5, 10, length=20)
        bar_section = out.split("|")[1]
        self.assertEqual(len(bar_section), 20)

    def test_custom_fill(self) -> None:
        out = self.capture_stdout(printProgressBar, 5, 10, fill="#")
        self.assertIn("#", out)

    @staticmethod
    def capture_stdout(func, *args, **kwargs) -> str:  # type: ignore[no-untyped-def]
        """Capture stdout output from a function call."""
        import io
        import sys
        captured = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured
        try:
            func(*args, **kwargs)
        finally:
            sys.stdout = old_stdout
        return captured.getvalue()


class TestScriptSupport(unittest.TestCase):
    def test_show_progress(self) -> None:
        import io
        import sys
        captured = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured
        try:
            ScriptSupport.show_progress(10, 3)
        finally:
            sys.stdout = old_stdout
        output = captured.getvalue()
        self.assertIn("10", output)
        self.assertIn("3", output)

    @patch("capycli.common.script_support.time")
    def test_get_time(self, mock_time) -> None:  # type: ignore[no-untyped-def]
        mock_time.localtime.return_value = type("tm", (), {
            "tm_year": 2026, "tm_mon": 12, "tm_mday": 25,
            "tm_hour": 14, "tm_min": 30, "tm_sec": 45
        })()
        result = ScriptSupport.get_time()
        self.assertEqual(result, "2026-12-25, 14:30:45")

    def test_get_full_name_from_dict_with_version(self) -> None:
        d = {"name": "mylib", "version": "1.0.0"}
        result = ScriptSupport.get_full_name_from_dict(d, "name", "version")
        self.assertEqual(result, "mylib, 1.0.0")

    def test_get_full_name_from_dict_without_version(self) -> None:
        d = {"name": "mylib"}
        result = ScriptSupport.get_full_name_from_dict(d, "name", "version")
        self.assertEqual(result, "mylib")

    def test_get_full_name_from_dict_empty_version(self) -> None:
        d = {"name": "mylib", "version": ""}
        result = ScriptSupport.get_full_name_from_dict(d, "name", "version")
        self.assertEqual(result, "mylib")

    def test_get_full_name_from_component_with_version(self) -> None:
        comp = Component(name="mylib", version="2.0.0")
        result = ScriptSupport.get_full_name_from_component(comp)
        self.assertEqual(result, "mylib, 2.0.0")

    def test_get_full_name_from_component_without_version(self) -> None:
        comp = Component(name="mylib")
        result = ScriptSupport.get_full_name_from_component(comp)
        self.assertEqual(result, "mylib")


if __name__ == "__main__":
    unittest.main()
