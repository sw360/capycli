# -------------------------------------------------------------------------------
# Copyright (c) 2026 Siemens
# All Rights Reserved.
# Author: thomas.graf@siemens.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import io
import unittest
from unittest.mock import patch

from capycli.common.html_support import HtmlSupport


class TestHtmlSupport(unittest.TestCase):
    def setUp(self) -> None:
        self.sut = HtmlSupport()
        self.buf = io.StringIO()

    @patch("capycli.common.html_support.platform")
    def test_lineend_windows(self, mock_platform) -> None:  # type: ignore[no-untyped-def]
        mock_platform.system.return_value = "Windows"
        hs = HtmlSupport()
        self.assertEqual(hs.get_lineend(), "\r\n")

    @patch("capycli.common.html_support.platform")
    def test_lineend_linux(self, mock_platform) -> None:  # type: ignore[no-untyped-def]
        mock_platform.system.return_value = "Linux"
        hs = HtmlSupport()
        self.assertEqual(hs.get_lineend(), "\n")

    def test_write_start(self) -> None:
        self.sut.write_start(self.buf)
        output = self.buf.getvalue()
        self.assertIn('<?xml version="1.0"', output)
        self.assertIn("<!DOCTYPE html", output)
        self.assertIn("<html xmlns=", output)

    def test_write_header(self) -> None:
        self.sut.write_header(self.buf, "My Title")
        output = self.buf.getvalue()
        self.assertIn("<head>", output)
        self.assertIn("<title>", output)
        self.assertIn("My Title", output)
        self.assertIn("</head>", output)
        self.assertIn("charset=utf-8", output)

    def test_write_header_with_style(self) -> None:
        self.sut.write_header(self.buf, "Title", style="<style>body{}</style>")
        output = self.buf.getvalue()
        self.assertIn("<style>body{}</style>", output)

    def test_start_body(self) -> None:
        self.sut.start_body(self.buf)
        self.assertIn("<body>", self.buf.getvalue())

    def test_write_title_heading(self) -> None:
        self.sut.write_title_heading(self.buf, "Hello World")
        self.assertIn("<h1>Hello World</h1>", self.buf.getvalue())

    def test_end_body_and_finish(self) -> None:
        self.sut.end_body_and_finish(self.buf)
        output = self.buf.getvalue()
        self.assertIn("</body>", output)
        self.assertIn("</html>", output)

    def test_full_document(self) -> None:
        self.sut.write_start(self.buf)
        self.sut.write_header(self.buf, "Test Page")
        self.sut.start_body(self.buf)
        self.sut.write_title_heading(self.buf, "Heading")
        self.sut.end_body_and_finish(self.buf)
        output = self.buf.getvalue()
        self.assertIn("<html", output)
        self.assertIn("</html>", output)
        self.assertIn("<h1>Heading</h1>", output)

    def test_is_already_html_encoded_lt(self) -> None:
        self.assertTrue(HtmlSupport.is_already_html_encoded("foo &lt; bar"))

    def test_is_already_html_encoded_gt(self) -> None:
        self.assertTrue(HtmlSupport.is_already_html_encoded("foo &gt; bar"))

    def test_is_already_html_encoded_quote(self) -> None:
        self.assertTrue(HtmlSupport.is_already_html_encoded("foo &quote; bar"))

    def test_is_already_html_encoded_apos(self) -> None:
        self.assertTrue(HtmlSupport.is_already_html_encoded("it&#39;s"))

    def test_is_already_html_encoded_plain_text(self) -> None:
        self.assertFalse(HtmlSupport.is_already_html_encoded("plain text"))

    def test_is_already_html_encoded_unencoded_special(self) -> None:
        self.assertFalse(HtmlSupport.is_already_html_encoded("<b>bold</b>"))

    def test_html_escape_plain_text(self) -> None:
        result = self.sut.html_escape("<script>alert('xss')</script>")
        self.assertNotIn("<script>", result)
        self.assertIn("&lt;script&gt;", result)

    def test_html_escape_already_encoded(self) -> None:
        encoded = "&lt;script&gt;"
        result = self.sut.html_escape(encoded)
        self.assertEqual(result, encoded)

    def test_html_escape_ampersand(self) -> None:
        result = self.sut.html_escape("A & B")
        self.assertIn("&amp;", result)

    def test_create_style(self) -> None:
        style = self.sut.create_style()
        self.assertIn('<style type="text/css">', style)
        self.assertIn("border: 1px solid black", style)
        self.assertIn("border-collapse: collapse", style)
        self.assertIn("background-color: #f5f5f5", style)
        self.assertIn("background-color: #d5d5d5", style)
        self.assertIn("</style>", style)


if __name__ == "__main__":
    unittest.main()
