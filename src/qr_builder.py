"""
qr_builder.py

Turns a text string into a QR code image and saves it to disk.
This is the only module that touches the external `qrcode` library
and does image/file work — same isolation principle as mover.py in
the file organizer project: keep the "risky"/external-dependency
code in one place, separate from pure logic.
"""

from pathlib import Path

from qrcode.image.svg import SvgPathImage

import qrcode

# Error correction levels, from least to most redundancy. Higher
# levels keep the code scannable when part of it is damaged or
# covered, at the cost of a denser grid.
ERROR_CORRECTION_LEVELS = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}


def _error_correction(level: str) -> int:
    try:
        return ERROR_CORRECTION_LEVELS[level.upper()]
    except KeyError:
        raise ValueError(
            f"Invalid error correction level '{level}'. "
            "Must be one of: L, M, Q, H"
        ) from None


def print_qr_to_terminal(data: str, error_correction: str = "M") -> None:
    """
    Print the QR code for `data` to the terminal as text blocks,
    so the code can be scanned straight from the screen without
    opening the saved image file.
    """
    qr = qrcode.QRCode(
        version=None,          # None = auto-size based on data length
        error_correction=_error_correction(error_correction),
        border=1,              # keep the printed code compact
    )
    qr.add_data(data)
    qr.make(fit=True)
    qr.print_ascii()


def generate_qr_image(data: str, output_path: Path,
                      fill_color: str = "black",
                      back_color: str = "white",
                      box_size: int = 10, border: int = 4,
                      error_correction: str = "M") -> Path:
    """
    Generate a QR code image encoding `data` and save it as a PNG.

    Args:
        data: The text to encode (e.g. a WIFI: connection string).
        output_path: Where to save the image. The suffix picks the
            format: .png, .jpg, .jpeg, or .svg for vector output.
        fill_color: Color of the dark QR modules. Any Pillow color
            name or hex value, such as "darkblue" or "#1a365d".
        back_color: Color of the light background, same format.
        box_size: Pixel size of each QR module (square).
        border: Thickness of the quiet zone border, in modules.
            Scanners expect a quiet zone, so keep this at 4 unless
            the printed layout already provides one.
        error_correction: Redundancy level, one of "L", "M", "Q", "H".
            Higher levels survive more damage or covering.

    Returns:
        The path the image was saved to (same as output_path, returned
        for convenience so calling code can immediately reference it).
    """
    suffix = output_path.suffix.lower()
    if suffix not in (".png", ".jpg", ".jpeg", ".svg"):
        raise ValueError(
            "Output file must end in .png, .jpg, .jpeg, or .svg."
        )
    if box_size < 1:
        raise ValueError("Box size must be at least 1.")
    if border < 0:
        raise ValueError("Border cannot be negative.")

    qr = qrcode.QRCode(
        version=None,          # None = auto-size based on data length
        error_correction=_error_correction(error_correction),
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    if suffix == ".svg":
        # Vector output scales cleanly for print. The SVG factory
        # draws dark modules on a transparent background, so the
        # fill and back colors do not apply here.
        image = qr.make_image(image_factory=SvgPathImage)
    else:
        image = qr.make_image(fill_color=fill_color, back_color=back_color)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)

    return output_path
