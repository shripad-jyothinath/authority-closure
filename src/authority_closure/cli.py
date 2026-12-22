"""CLI for inspecting closure and checking it against a mandate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .check import check_batch, check_object
from .closure import effects_for, total_exposure
from .corpus import load_corpus, load_mandate, scan
from .mandate_view import MandateView
from .parsers import ParseError, parse_object


def _load_object(path: str):
    return parse_object(json.loads(Path(path).read_text()))


def _load_mandate(path: str) -> MandateView:
    return MandateView.from_dict(json.loads(Path(path).read_text()))


def _cmd_effects(args: argparse.Namespace) -> int:
    obj = _load_object(args.file)
    effects = effects_for(obj)
    print(
        json.dumps(
            {
                "effects": [effect.to_dict() for effect in effects],
                "totalExposure": str(total_exposure(effects)),
            },
            indent=2,
        )
    )
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    obj = _load_object(args.file)
    mandate = _load_mandate(args.mandate)
    violations = check_object(obj, mandate)
    if not violations:
        print("in scope: every effect is covered by the mandate")
        return 0
    for violation in violations:
        print(violation)
    return 1


def _cmd_batch(args: argparse.Namespace) -> int:
    objects = [_load_object(path) for path in args.files]
    mandate = _load_mandate(args.mandate)
    violations = check_batch(objects, mandate)
    if not violations:
        print(f"in scope: {len(objects)} objects fit the mandate")
        return 0
    for violation in violations:
        print(violation)
    return 1


def _cmd_scan(args: argparse.Namespace) -> int:
    directory = Path(args.directory)
    results = scan(directory)
    width = max(len(case.name) for case, _ in results) + 2
    failures = 0

    print(f"{'case'.ljust(width)} {'result':<6} codes")
    for case, violations in results:
        actual = frozenset(v.code for v in violations)
        ok = actual == case.expected
        failures += 0 if ok else 1
        codes = ", ".join(sorted(actual)) if actual else "-"
        print(f"{case.name.ljust(width)} {'ok' if ok else 'FAIL':<6} {codes}")
        if not ok:
            missing = case.expected - actual
            extra = actual - case.expected
            if missing:
                print(f"  missing: {', '.join(sorted(missing))}")
            if extra:
                print(f"  unexpected: {', '.join(sorted(extra))}")

    total = len(results)
    print(f"\n{total - failures}/{total} cases match the manifest")
    return 0 if failures == 0 else 1


def _cmd_demo(args: argparse.Namespace) -> int:
    directory = Path(args.corpus)
    if not directory.exists():
        print(f"no corpus at {directory}; run from the repo root", file=sys.stderr)
        return 2

    print("The signatures are all valid. The question is what they authorize.\n")
    code = _cmd_scan(argparse.Namespace(directory=str(directory)))
    if code == 0:
        print(
            "\nEvery failing case above is a payment a signature check would accept.\n"
            "Closure is what turns that into a decision."
        )
    return code


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="authority-closure", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    effects = sub.add_parser("effects", help="print the closure of one object")
    effects.add_argument("file")
    effects.set_defaults(func=_cmd_effects)

    check = sub.add_parser("check", help="check one object against a mandate")
    check.add_argument("file")
    check.add_argument("--mandate", required=True)
    check.set_defaults(func=_cmd_check)

    batch = sub.add_parser("batch", help="check several objects as one session")
    batch.add_argument("files", nargs="+")
    batch.add_argument("--mandate", required=True)
    batch.set_defaults(func=_cmd_batch)

    scan_cmd = sub.add_parser("scan", help="run the corpus and compare to the manifest")
    scan_cmd.add_argument("directory", nargs="?", default="corpus")
    scan_cmd.set_defaults(func=_cmd_scan)

    demo = sub.add_parser("demo", help="scan the bundled corpus")
    demo.add_argument("--corpus", default="corpus")
    demo.set_defaults(func=_cmd_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ParseError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
