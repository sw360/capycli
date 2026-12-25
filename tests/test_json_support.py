# -------------------------------------------------------------------------------
# Copyright (c) 2026 Siemens
# All Rights Reserved.
# Author: thomas.graf@siemens.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import json
import os
import tempfile
import unittest

from capycli.common.json_support import load_json_file, print_json, write_json_to_file
from capycli.main.exceptions import CaPyCliException


class TestLoadJsonFile(unittest.TestCase):
    def test_load_valid_json(self) -> None:
        data = {"name": "capycli", "version": "1.0"}
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(data, f)
            path = f.name
        try:
            result = load_json_file(path)
            self.assertEqual(result, data)
        finally:
            os.unlink(path)

    def test_load_json_array(self) -> None:
        data = [1, 2, 3]
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(data, f)
            path = f.name
        try:
            result = load_json_file(path)
            self.assertEqual(result, data)
        finally:
            os.unlink(path)

    def test_load_invalid_json(self) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("{not valid json}")
            path = f.name
        try:
            with self.assertRaises(CaPyCliException) as ctx:
                load_json_file(path)
            self.assertIn("Invalid JSON file", str(ctx.exception))
        finally:
            os.unlink(path)

    def test_load_nonexistent_file(self) -> None:
        with self.assertRaises(CaPyCliException) as ctx:
            load_json_file("nonexistent_file_12345.json")
        self.assertIn("Invalid JSON file", str(ctx.exception))

    def test_load_utf8_content(self) -> None:
        data = {"text": "Ä Ö Ü ß 日本語"}
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(data, f, ensure_ascii=False)
            path = f.name
        try:
            result = load_json_file(path)
            self.assertEqual(result["text"], "Ä Ö Ü ß 日本語")
        finally:
            os.unlink(path)


class TestWriteJsonToFile(unittest.TestCase):
    def test_write_and_read_back(self) -> None:
        data = {"key": "value", "count": 42}
        with tempfile.NamedTemporaryFile(
            suffix=".json", delete=False
        ) as f:
            path = f.name
        try:
            write_json_to_file(data, path)
            with open(path, encoding="utf-8") as fin:
                result = json.load(fin)
            self.assertEqual(result, data)
        finally:
            os.unlink(path)

    def test_write_uses_indent(self) -> None:
        data = {"a": 1}
        with tempfile.NamedTemporaryFile(
            suffix=".json", delete=False
        ) as f:
            path = f.name
        try:
            write_json_to_file(data, path)
            with open(path, encoding="utf-8") as fin:
                content = fin.read()
            self.assertIn("\n", content)
            self.assertIn("  ", content)
        finally:
            os.unlink(path)

    def test_write_to_invalid_path(self) -> None:
        with self.assertRaises(CaPyCliException) as ctx:
            write_json_to_file({"a": 1}, "/nonexistent_dir_xyz/file.json")
        self.assertIn("Error writing JSON file", str(ctx.exception))

    def test_write_nested_data(self) -> None:
        data = {"outer": {"inner": [1, 2, 3]}}
        with tempfile.NamedTemporaryFile(
            suffix=".json", delete=False
        ) as f:
            path = f.name
        try:
            write_json_to_file(data, path)
            result = load_json_file(path)
            self.assertEqual(result, data)
        finally:
            os.unlink(path)


class TestPrintJson(unittest.TestCase):
    def test_print_json(self, capsys: None = None) -> None:
        data = {"b": 2, "a": 1}
        from io import StringIO
        from unittest.mock import patch

        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_json(data)
        output = mock_out.getvalue()
        parsed = json.loads(output)
        self.assertEqual(parsed, data)

    def test_print_json_sorted_keys(self) -> None:
        data = {"c": 3, "a": 1, "b": 2}
        from io import StringIO
        from unittest.mock import patch

        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_json(data, sort_keys=True)
        output = mock_out.getvalue()
        keys = list(json.loads(output).keys())
        self.assertEqual(keys, ["a", "b", "c"])

    def test_print_json_list(self) -> None:
        data = [{"id": 1}, {"id": 2}]
        from io import StringIO
        from unittest.mock import patch

        with patch("sys.stdout", new_callable=StringIO) as mock_out:
            print_json(data)
        output = mock_out.getvalue()
        self.assertEqual(json.loads(output), data)


if __name__ == "__main__":
    unittest.main()
