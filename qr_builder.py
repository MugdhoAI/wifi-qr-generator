"""
Compatibility shim. The canonical implementation lives in
src/qr_builder.py; this module only re-exports it so older imports
such as `import qr_builder` keep working without a second copy of
the logic drifting out of sync.
"""

from src.qr_builder import generate_qr_image, print_qr_to_terminal

__all__ = ["generate_qr_image", "print_qr_to_terminal"]
