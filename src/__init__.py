"""Smart Expense Tracker package."""
import sys
from pathlib import Path
# Ensure package modules can be imported with absolute names after restructuring
_pkg_dir = Path(__file__).parent
if str(_pkg_dir) not in sys.path:
    sys.path.insert(0, str(_pkg_dir))
