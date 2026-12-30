"""Store a letterhead image: python set_letterhead.py path/to/letterhead.png"""
import sys
from pathlib import Path

from utils.db import save_letterhead

save_letterhead(Path(sys.argv[1]).read_bytes())
print("Letterhead saved.")
