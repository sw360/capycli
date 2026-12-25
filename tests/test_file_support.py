# -------------------------------------------------------------------------------
# Copyright (c) 2026 Siemens
# All Rights Reserved.
# Author: thomas.graf@siemens.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import os
import tempfile
import unittest

from capycli.common.file_support import create_backup


class TestCreateBackup(unittest.TestCase):
    def test_creates_backup_file(self) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False
        ) as f:
            f.write("original content")
            path = f.name
        bak = path + ".bak"
        try:
            create_backup(path)
            self.assertTrue(os.path.isfile(bak))
            with open(bak, encoding="utf-8") as fin:
                self.assertEqual(fin.read(), "original content")
        finally:
            os.unlink(path)
            if os.path.isfile(bak):
                os.unlink(bak)

    def test_backup_preserves_original(self) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False
        ) as f:
            f.write('{"key": "value"}')
            path = f.name
        bak = path + ".bak"
        try:
            create_backup(path)
            with open(path, encoding="utf-8") as fin:
                self.assertEqual(fin.read(), '{"key": "value"}')
        finally:
            os.unlink(path)
            if os.path.isfile(bak):
                os.unlink(bak)

    def test_nonexistent_file_does_nothing(self) -> None:
        path = os.path.join(tempfile.gettempdir(), "nonexistent_xyz_12345.txt")
        bak = path + ".bak"
        create_backup(path)
        self.assertFalse(os.path.isfile(bak))

    def test_overwrites_existing_backup(self) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False
        ) as f:
            f.write("first version")
            path = f.name
        bak = path + ".bak"
        try:
            create_backup(path)
            with open(path, "w", encoding="utf-8") as f:
                f.write("second version")
            create_backup(path)
            with open(bak, encoding="utf-8") as fin:
                self.assertEqual(fin.read(), "second version")
        finally:
            os.unlink(path)
            if os.path.isfile(bak):
                os.unlink(bak)

    def test_error_prints_message(self) -> None:
        from io import StringIO
        from unittest.mock import patch

        with patch("capycli.common.file_support.os.path.isfile", return_value=True):
            with patch("capycli.common.file_support.shutil.copyfile", side_effect=OSError("disk full")):
                with patch("sys.stdout", new_callable=StringIO) as mock_out:
                    create_backup("somefile.txt")
        self.assertIn("Error creating file backup", mock_out.getvalue())


if __name__ == "__main__":
    unittest.main()
