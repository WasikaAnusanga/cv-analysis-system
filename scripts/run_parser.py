"""Usage: python scripts/run_parser.py [input_folder] [output_folder]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.cv_parser.parser import parse_folder  # noqa: E402

src = sys.argv[1] if len(sys.argv) > 1 else "data/sample_cvs"
out = sys.argv[2] if len(sys.argv) > 2 else "data/processed"
for r in parse_folder(src, out):
    print(f"{r['source_file']:45} {r['status']:8} {r['error'] or ''}")