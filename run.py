"""One command: python run.py [any pytest options]"""
import sys
from pathlib import Path

import pytest

Path("reports").mkdir(exist_ok=True)
code = pytest.main(sys.argv[1:])
print(f"\nHTML report: {Path('reports/report.html').resolve()}")
sys.exit(code)
