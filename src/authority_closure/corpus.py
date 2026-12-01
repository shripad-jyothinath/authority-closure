"""Load the demo corpus and its expected results."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .check import check_object
from .effects import Violation
from .mandate_view import MandateView
from .parsers import PaymentObject, parse_object


@dataclass(frozen=True)
class Case:
    name: str
    path: Path
    obj: PaymentObject
    expected: frozenset[str]


def load_manifest(directory: Path) -> dict[str, list[str]]:
    raw = json.loads((directory / "manifest.json").read_text())
    return {name: list(codes) for name, codes in raw.items()}


def load_mandate(directory: Path) -> MandateView:
    return MandateView.from_dict(json.loads((directory / "mandate.json").read_text()))


def load_corpus(directory: Path) -> list[Case]:
    manifest = load_manifest(directory)
    cases: list[Case] = []
    for name, expected in manifest.items():
        path = directory / name
        obj = parse_object(json.loads(path.read_text()))
        cases.append(Case(name=name, path=path, obj=obj, expected=frozenset(expected)))
    return cases


def scan(directory: Path) -> list[tuple[Case, list[Violation]]]:
    mandate = load_mandate(directory)
    results = []
    for case in load_corpus(directory):
        results.append((case, check_object(case.obj, mandate)))
    return results
