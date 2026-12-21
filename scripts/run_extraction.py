"""Usage: python scripts/run_extraction.py [input_folder_or_json] [output_folder]."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.information_extraction import extract_information  # noqa: E402


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", nargs="?", default="data/processed")
    cli.add_argument("output", nargs="?", default="outputs/extracted_cvs")
    args = cli.parse_args()
    source, destination = Path(args.input), Path(args.output)
    files = [source] if source.is_file() else sorted(source.glob("*.json"))
    if not files:
        cli.error("No parser JSON files found. Run python scripts/run_parser.py first.")
    if source.resolve() == destination.resolve() or any(f.parent.resolve() == destination.resolve() for f in files):
        cli.error("Use a separate output directory; do not overwrite parser JSON.")
    destination.mkdir(parents=True, exist_ok=True)
    counts = {"success": 0, "empty": 0, "failed": 0}
    for file in files:
        parsed = json.loads(file.read_text(encoding="utf-8"))
        profile = extract_information(parsed)
        out = destination / file.name
        out.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        status = profile['status']
        counts[status] += 1
        print(f"{profile['candidate_id']:6} {status:8} {len(profile['skills']):2} skills -> {out}")
    print("Summary:", counts)


if __name__ == "__main__":
    main()
