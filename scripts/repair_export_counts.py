"""One documented post-study metadata correction; do not rerun any task/scorer."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

from evaluation_lab.io import load, write


def main():
    path = ROOT / "reports/known/results.json"
    original = load(path)
    scorecard = load(ROOT / "reports/known/scorecard.json.gz")
    corrected = []
    for result in original:
        rows = [r for r in scorecard["rows"] if r["arm_id"] == result["arm_id"] and r["attempted"]]
        corrected.append({**result, "independent_unit_count": len({r["group_id"] for r in rows})})
    if corrected == original:
        raise ValueError("No correction needed; preserve existing artifacts")
    write(ROOT / "reports/known/results.pre-correction.invalid.json", original)
    path.unlink()
    write(path, corrected)
    print("Corrected known-answer FND-01 units: 12 attempted groups; 13 scheduled tasks retained")


if __name__ == "__main__":
    main()
