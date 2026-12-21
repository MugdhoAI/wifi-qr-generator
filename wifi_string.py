"""
Compatibility shim. The canonical implementation lives in
src/wifi_string.py; this module only re-exports it so older imports
such as `import wifi_string` keep working without a second copy of
the logic drifting out of sync.
"""

from src.wifi_string import VALID_ENCRYPTION_TYPES, build_wifi_string

__all__ = ["VALID_ENCRYPTION_TYPES", "build_wifi_string"]
