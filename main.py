"""Run the app from a source checkout: python main.py

After `pip install .` you can also run `expense-tracker` or `python -m expense_tracker`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from expense_tracker.main import main  # noqa: E402

if __name__ == "__main__":
    main()
