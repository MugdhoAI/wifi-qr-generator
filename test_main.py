"""
Tests for the WiFi QR code generator.

Run with:
    python -m unittest discover tests
"""

import contextlib
import io
import shutil
import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from src.wifi_string import build_wifi_string
from src.qr_builder import generate_qr_image, print_qr_to_terminal

from PIL import Image


class TestBuildWifiString(unittest.TestCase):

    def test_wpa_network_includes_password(self):
        result = build_wifi_string("MyNetwork", "mypassword", "WPA")
        self.assertEqual(result, "WIFI:T:WPA;S:MyNetwork;P:mypassword;;")

    def test_open_network_has_no_password_field(self):
        result = build_wifi_string("OpenCafe", "", "nopass")
        self.assertEqual(result, "WIFI:T:nopass;S:OpenCafe;;")

    def test_special_characters_are_escaped(self):
        result = build_wifi_string("Weird;Name", "pass:word1234", "WEP")
        self.assertIn("Weird\\;Name", result)
        self.assertIn("pass\\:word1234", result)

    def test_double_quotes_are_escaped(self):
        result = build_wifi_string('My "Home" Net', 'say "hi" now', "WPA")
        self.assertEqual(
            result,
            'WIFI:T:WPA;S:My \\"Home\\" Net;P:say \\"hi\\" now;;',
        )

    def test_all_reserved_characters_are_escaped(self):
        result = build_wifi_string("Net", 'a\\b;c,d:e"f', "WPA")
        self.assertIn('P:a\\\\b\\;c\\,d\\:e\\"f', result)

    def test_hidden_network_adds_hidden_field(self):
        result = build_wifi_string("MyNetwork", "mypassword", "WPA", hidden=True)
        self.assertEqual(result, "WIFI:T:WPA;S:MyNetwork;P:mypassword;H:true;;")

    def test_hidden_open_network_adds_hidden_field(self):
        result = build_wifi_string("OpenCafe", "", "nopass", hidden=True)
        self.assertEqual(result, "WIFI:T:nopass;S:OpenCafe;H:true;;")

    def test_empty_password_raises_error_for_wpa(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "", "WPA")

    def test_empty_password_raises_error_for_wep(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "", "WEP")

    def test_wep_network_format(self):
        result = build_wifi_string("OldRouter", "wepkey1234567", "WEP")
        self.assertEqual(result, "WIFI:T:WEP;S:OldRouter;P:wepkey1234567;;")

    def test_open_network_ignores_password(self):
        result = build_wifi_string("OpenCafe", "shouldbeignored", "nopass")
        self.assertEqual(result, "WIFI:T:nopass;S:OpenCafe;;")

    def test_empty_ssid_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("", "password", "WPA")

    def test_whitespace_only_ssid_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("   ", "password", "WPA")

    def test_invalid_encryption_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "password", "FAKE")

    def test_ssid_of_exactly_32_bytes_is_accepted(self):
        result = build_wifi_string("A" * 32, "mypassword", "WPA")
        self.assertIn("S:" + "A" * 32, result)

    def test_ssid_longer_than_32_bytes_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("A" * 33, "mypassword", "WPA")

    def test_ssid_length_counts_utf8_bytes_not_characters(self):
        # 16 accented characters are 32 bytes, 17 are 34 bytes.
        result = build_wifi_string("é" * 16, "mypassword", "WPA")
        self.assertIn("S:" + "é" * 16, result)
        with self.assertRaises(ValueError):
            build_wifi_string("é" * 17, "mypassword", "WPA")

    def test_wpa_password_shorter_than_8_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "short12", "WPA")

    def test_wpa_password_of_8_characters_is_accepted(self):
        result = build_wifi_string("Network", "12345678", "WPA")
        self.assertIn("P:12345678", result)

    def test_wpa_password_of_63_characters_is_accepted(self):
        result = build_wifi_string("Network", "a" * 63, "WPA")
        self.assertIn("P:" + "a" * 63, result)

    def test_wpa_password_of_64_hex_characters_is_accepted(self):
        result = build_wifi_string("Network", "0123456789abcdef" * 4, "WPA")
        self.assertIn("P:" + "0123456789abcdef" * 4, result)

    def test_wpa_password_of_64_non_hex_characters_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "g" * 64, "WPA")

    def test_wpa_password_longer_than_64_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "a" * 65, "WPA")


    def test_wep_password_of_5_characters_is_accepted(self):
        result = build_wifi_string("Network", "abc12", "WEP")
        self.assertIn("P:abc12", result)

    def test_wep_hex_keys_are_accepted(self):
        for key in ("0123456789", "0123456789abcdef0123456789"):
            result = build_wifi_string("Network", key, "WEP")
            self.assertIn("P:" + key, result)

    def test_wep_password_of_invalid_length_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "wepkey123", "WEP")

    def test_wep_non_hex_key_of_hex_length_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "zzzzzzzzzz", "WEP")


    def test_encryption_name_is_case_insensitive(self):
        for name in ("wpa", "Wpa", " WPA "):
            result = build_wifi_string("Network", "mypassword", name)
            self.assertEqual(result, "WIFI:T:WPA;S:Network;P:mypassword;;")

    def test_nopass_name_is_case_insensitive(self):
        result = build_wifi_string("OpenCafe", "", "NoPass")
        self.assertEqual(result, "WIFI:T:nopass;S:OpenCafe;;")


    def test_control_character_in_ssid_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("My\nNetwork", "mypassword", "WPA")

    def test_control_character_in_password_raises_error(self):
        with self.assertRaises(ValueError):
            build_wifi_string("Network", "my\tpassword", "WPA")

    def test_open_network_ignores_password_control_characters(self):
        result = build_wifi_string("OpenCafe", "bad\npassword", "nopass")
        self.assertEqual(result, "WIFI:T:nopass;S:OpenCafe;;")


class TestGenerateQrImage(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_creates_a_file_at_output_path(self):
        output_path = self.temp_dir / "test.png"
        result = generate_qr_image("WIFI:T:WPA;S:Test;P:pass;;", output_path)
        self.assertTrue(result.exists())

    def test_generate_qr_image_returns_the_given_path(self):
        output_path = self.temp_dir / "out.png"
        result = generate_qr_image("hello", output_path)
        self.assertEqual(result, output_path)

    def test_creates_parent_directories_if_missing(self):
        nested_path = self.temp_dir / "nested" / "folder" / "test.png"
        result = generate_qr_image("some data", nested_path)
        self.assertTrue(result.exists())

    def test_custom_colors_produce_a_different_image(self):
        default_path = self.temp_dir / "default.png"
        custom_path = self.temp_dir / "custom.png"
        generate_qr_image("WIFI:T:WPA;S:Test;P:pass;;", default_path)
        generate_qr_image("WIFI:T:WPA;S:Test;P:pass;;", custom_path,
                          fill_color="darkblue", back_color="lightyellow")
        self.assertTrue(custom_path.exists())
        self.assertNotEqual(default_path.read_bytes(), custom_path.read_bytes())

    def test_box_size_changes_the_image_size(self):
        small_path = self.temp_dir / "small.png"
        large_path = self.temp_dir / "large.png"
        generate_qr_image("hello", small_path, box_size=5)
        generate_qr_image("hello", large_path, box_size=20)
        with Image.open(small_path) as small, Image.open(large_path) as large:
            self.assertLess(small.width, large.width)

    def test_invalid_box_size_and_border_raise_error(self):
        with self.assertRaises(ValueError):
            generate_qr_image("hello", self.temp_dir / "x.png", box_size=0)
        with self.assertRaises(ValueError):
            generate_qr_image("hello", self.temp_dir / "x.png", border=-1)

    def test_high_error_correction_produces_a_file(self):
        output_path = self.temp_dir / "high.png"
        result = generate_qr_image("hello", output_path, error_correction="H")
        self.assertTrue(result.exists())

    def test_invalid_error_correction_raises_error(self):
        with self.assertRaises(ValueError):
            generate_qr_image("hello", self.temp_dir / "x.png",
                              error_correction="Z")

    def test_svg_output_writes_vector_markup(self):
        output_path = self.temp_dir / "code.svg"
        generate_qr_image("hello", output_path)
        self.assertIn("<svg", output_path.read_text(encoding="utf-8"))

    def test_unknown_output_suffix_raises_error(self):
        with self.assertRaises(ValueError):
            generate_qr_image("hello", self.temp_dir / "code.bmp")

    def test_print_qr_to_terminal_outputs_blocks(self):
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            print_qr_to_terminal("WIFI:T:WPA;S:Test;P:pass;;")
        output = captured.getvalue()
        self.assertTrue(output.strip())
        self.assertIn("██", output)


class TestCommandLine(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _run_cli(self, argv):
        from main import main
        with patch.object(sys, "argv", ["main.py"] + argv):
            with contextlib.redirect_stdout(io.StringIO()):
                main()

    def test_cli_creates_the_qr_image(self):
        output_path = self.temp_dir / "wifi.png"
        self._run_cli(["--ssid", "MyNetwork", "--password", "mypassword",
                       "--output", str(output_path)])
        self.assertTrue(output_path.exists())

    def test_cli_missing_password_exits_with_error(self):
        with self.assertRaises(SystemExit) as caught:
            self._run_cli(["--ssid", "MyNetwork"])
        self.assertEqual(caught.exception.code, 1)

    def test_cli_unwritable_output_exits_with_error(self):
        output_dir = self.temp_dir / "wifi.png"
        output_dir.mkdir()
        with self.assertRaises(SystemExit) as caught:
            self._run_cli(["--ssid", "MyNetwork", "--password", "mypassword",
                           "--output", str(output_dir)])
        self.assertEqual(caught.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
