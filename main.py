#!/usr/bin/env python3
"""
WiFi QR Code Generator
-----------------------
Generates a scannable QR code that lets a phone camera connect to a
WiFi network automatically, without typing the password by hand.

Usage:
    python main.py --ssid "MyNetwork" --password "mypassword" --output wifi.png
    python main.py --ssid "OpenCafeWifi" --encryption nopass --output cafe.png
"""

import argparse
import sys
from pathlib import Path

from src.wifi_string import build_wifi_string
from src.qr_builder import generate_qr_image, print_qr_to_terminal


def run(ssid: str, password: str, encryption: str, output: str,
        hidden: bool = False, show: bool = False,
        fill_color: str = "black", back_color: str = "white",
        box_size: int = 10, border: int = 4,
        error_correction: str = "M") -> Path:
    """
    Build the WiFi QR string and save it as an image.

    Args:
        ssid: WiFi network name.
        password: WiFi password (ignored if encryption is "nopass").
        encryption: "WPA", "WEP", or "nopass".
        output: File path to save the PNG to.
        hidden: True if the network SSID is hidden (not broadcast).
        show: True to also print the QR code to the terminal.
        fill_color: Color of the dark QR modules.
        back_color: Color of the light QR background.
        box_size: Pixel size of each QR module.
        border: Thickness of the quiet zone border, in modules.
        error_correction: Redundancy level, one of L, M, Q, H.

    Returns:
        The path the QR image was saved to.
    """
    wifi_data = build_wifi_string(ssid, password, encryption, hidden=hidden)
    output_path = Path(output).expanduser().resolve()
    saved_path = generate_qr_image(wifi_data, output_path,
                                   fill_color=fill_color,
                                   back_color=back_color,
                                   box_size=box_size, border=border,
                                   error_correction=error_correction)
    if show:
        print_qr_to_terminal(wifi_data, error_correction=error_correction)
    return saved_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a scannable WiFi QR code that connects a phone automatically."
    )
    parser.add_argument("--ssid", required=True, help="WiFi network name (SSID).")
    parser.add_argument(
        "--password", default="",
        help="WiFi password. Not required if --encryption is nopass."
    )
    parser.add_argument(
        "--encryption", default="WPA", type=str.lower,
        choices=["wpa", "wep", "nopass"],
        help="Network encryption type, case insensitive. Default: WPA."
    )
    parser.add_argument(
        "--output", default="wifi_qr.png",
        help="Output image path, .png, .jpg, .jpeg, or .svg. "
             "Default: wifi_qr.png"
    )
    parser.add_argument(
        "--hidden", action="store_true",
        help="The network SSID is hidden (not broadcast)."
    )
    parser.add_argument(
        "--show", action="store_true",
        help="Also print the QR code to the terminal."
    )
    parser.add_argument(
        "--fill", default="black",
        help="Color of the dark QR modules. Default: black."
    )
    parser.add_argument(
        "--back", default="white",
        help="Color of the light QR background. Default: white."
    )
    parser.add_argument(
        "--box-size", type=int, default=10,
        help="Pixel size of each QR module. Default: 10."
    )
    parser.add_argument(
        "--border", type=int, default=4,
        help="Quiet zone border thickness, in modules. Default: 4."
    )
    parser.add_argument(
        "--error-correction", default="M", type=str.upper,
        choices=["L", "M", "Q", "H"],
        help="Error correction level, higher survives more damage. Default: M."
    )
    args = parser.parse_args()

    if args.encryption != "nopass" and not args.password:
        print("Error: --password is required unless --encryption is nopass.")
        sys.exit(1)

    try:
        saved_path = run(args.ssid, args.password, args.encryption, args.output,
                         hidden=args.hidden, show=args.show,
                         fill_color=args.fill, back_color=args.back,
                         box_size=args.box_size, border=args.border,
                         error_correction=args.error_correction)
    except (ValueError, OSError) as e:
        print(f"Error: {e}")
        sys.exit(1)

    print(f"QR code saved to: {saved_path}")
    print("Scan it with a phone camera to connect automatically.")


if __name__ == "__main__":
    main()
