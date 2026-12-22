"""Process-wide paths used by RunDows.

``BASE`` is the application root (the PyInstaller bundle directory when frozen,
otherwise the repository root). ``USER_DIR`` is the per-user data directory.
"""

import os
import sys
from pathlib import Path

BASE = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent.parent))
USER_DIR = Path(os.getenv('APPDATA') or Path.home()) / 'RunDows'
LOGOS = USER_DIR / 'icons'
ASSET_ICONS = BASE / 'assets' / 'programs'
RESOLVED_LOGOS = {}  # (source, package ID) -> cached SVG path
