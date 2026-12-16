# -------------------------------------------------------------------------------
# Copyright (c) 2026 ritusinhrathod2-svg
# All Rights Reserved.
# Author: ritusinhrathod2@gmail.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import os
import tempfile
import unittest
from unittest.mock import patch

import responses

from capycli.dependencies.go import GetGoDependencies


class TestGetGoDependencies(unittest.TestCase):
    """Unit tests for GetGoDependencies."""

    def test_parse_go_mod_basic_and_blocks(self) -> None:
        go_mod_content = """module example.com/myproject

go 1.21

require github.com/pkg/errors v0.9.1

require (
    github.com/gin-gonic/gin v1.9.1
    golang.org/x/sys v0.12.0 // indirect
)
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = os.path.join(tmpdir, "go.mod")
            with open(go_mod_path, "w", encoding="utf-8") as fout:
                fout.write(go_mod_content)

            app = GetGoDependencies()
            modules = app.parse_go_mod(go_mod_path)

            self.assertEqual(len(modules), 3)
            self.assertEqual(modules[0].name, "github.com/pkg/errors")
            self.assertEqual(modules[0].version, "v0.9.1")
            self.assertFalse(modules[0].indirect)

            self.assertEqual(modules[1].name, "github.com/gin-gonic/gin")
            self.assertEqual(modules[1].version, "v1.9.1")
            self.assertFalse(modules[1].indirect)

            self.assertEqual(modules[2].name, "golang.org/x/sys")
            self.assertEqual(modules[2].version, "v0.12.0")
            self.assertTrue(modules[2].indirect)

    def test_parse_go_mod_replace_and_exclude(self) -> None:
        go_mod_content = """module example.com/myproject

go 1.21

require (
    github.com/old/pkg v1.0.0
    github.com/excluded/pkg v0.1.0
)

replace github.com/old/pkg v1.0.0 => github.com/new/pkg v1.2.3
exclude github.com/excluded/pkg v0.1.0
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = os.path.join(tmpdir, "go.mod")
            with open(go_mod_path, "w", encoding="utf-8") as fout:
                fout.write(go_mod_content)

            app = GetGoDependencies()
            modules = app.parse_go_mod(go_mod_path)

            self.assertEqual(len(modules), 1)
            self.assertEqual(modules[0].name, "github.com/new/pkg")
            self.assertEqual(modules[0].version, "v1.2.3")

    def test_sbom_from_go_mod_without_metadata(self) -> None:
        go_mod_content = """module example.com/myproject

go 1.21

require github.com/gin-gonic/gin v1.9.1
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = os.path.join(tmpdir, "go.mod")
            with open(go_mod_path, "w", encoding="utf-8") as fout:
                fout.write(go_mod_content)

            app = GetGoDependencies()
            bom = app.sbom_from_go_mod(tmpdir, search_meta_data=False)

            components = list(bom.components)
            self.assertEqual(len(components), 1)
            self.assertEqual(components[0].name, "github.com/gin-gonic/gin")
            self.assertEqual(components[0].version, "v1.9.1")
            self.assertEqual(
                str(components[0].purl),
                "pkg:golang/github.com/gin-gonic/gin@v1.9.1",
            )

    @responses.activate
    def test_sbom_from_go_mod_with_metadata(self) -> None:
        responses.add(
            responses.GET,
            "https://api.deps.dev/v3/systems/go/packages/github.com%2Fgin-gonic%2Fgin/versions/v1.9.1",
            json={
                "links": [
                    {"label": "SOURCE_REPO", "url": "https://github.com/gin-gonic/gin"},
                    {"label": "HOMEPAGE", "url": "https://gin-gonic.com/"},
                ]
            },
            status=200,
        )

        go_mod_content = """module example.com/myproject

go 1.21

require github.com/gin-gonic/gin v1.9.1
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            go_mod_path = os.path.join(tmpdir, "go.mod")
            with open(go_mod_path, "w", encoding="utf-8") as fout:
                fout.write(go_mod_content)

            app = GetGoDependencies()
            bom = app.sbom_from_go_mod(tmpdir, search_meta_data=True)

            components = list(bom.components)
            self.assertEqual(len(components), 1)
            self.assertEqual(len(components[0].external_references), 2)

    @patch("sys.exit")
    def test_missing_go_mod_exits(self, mock_exit: unittest.mock.MagicMock) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            app = GetGoDependencies()
            mock_exit.side_effect = SystemExit(1)
            with self.assertRaises(SystemExit):
                app.parse_go_mod(os.path.join(tmpdir, "go.mod"))
            mock_exit.assert_called_once()
