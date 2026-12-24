"""Launch the bundled scripts in their own interpreter and import namespace."""

import os
import sys
from pathlib import Path


def main():
    if os.name != "posix":
        sys.exit("WAITCADE needs a POSIX terminal. Use macOS or Linux.")
    script = Path(__file__).resolve().parent / "app" / "waitcade" / "arcade.py"
    os.execv(sys.executable, [sys.executable, str(script), *sys.argv[1:]])
