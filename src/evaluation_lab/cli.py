import argparse
import json
from pathlib import Path

from . import compare, score, validate
from .audit import export_audit
from .io import load, local_file, write
from .reporting import export_scorecard


def main():
    parser = argparse.ArgumentParser(description="Offline AI-01 provenance-bound scoring")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "score", "audit"):
        command = sub.add_parser(name)
        command.add_argument("input", help="Relative input file within --root")
        command.add_argument("--root", type=Path, required=True)
        if name != "validate":
            command.add_argument("--out", type=Path, required=True)
    command = sub.add_parser("compare")
    command.add_argument("scorecards", nargs="+", type=Path)
    command.add_argument("--plan", type=Path, required=True)
    command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "compare":
            result = compare([load(p) for p in args.scorecards], load(args.plan))
            write(args.out, result)
        else:
            data = load(local_file(args.root, args.input))
            manifest = data.get("manifest", data) if isinstance(data, dict) else data
            errors = validate(manifest, root=args.root)
            if errors:
                print(json.dumps({"valid": False, "errors": errors}, sort_keys=True))
                return 1
            if args.command == "validate":
                result = {"valid": True, "errors": []}
            else:
                scored = score(data)
                if args.command == "score":
                    export_scorecard(scored, args.out)
                    result = {"valid": True, "arms": len(scored["arms"]), "scheduled": len(scored["rows"])}
                else:
                    public, key = export_audit(data, scored)
                    write(args.out / "blind-audit.json", public)
                    write(args.out / "audit-key.json", key)
                    result = {"exported_rows": len(public["rows"]), "annotation_state": "pending"}
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        return 2
