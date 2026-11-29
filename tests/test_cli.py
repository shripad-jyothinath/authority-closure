import json
from pathlib import Path

from authority_closure.cli import main

CORPUS = Path(__file__).parents[1] / "corpus"


def test_scan_passes(capsys):
    assert main(["scan", str(CORPUS)]) == 0
    out = capsys.readouterr().out
    assert "cases match the manifest" in out


def test_check_fails_on_an_out_of_scope_object(capsys):
    code = main(
        [
            "check",
            str(CORPUS / "over-limit.json"),
            "--mandate",
            str(CORPUS / "mandate.json"),
        ]
    )
    assert code == 1
    assert "authority.amount" in capsys.readouterr().out


def test_check_passes_on_a_safe_object(capsys):
    code = main(
        [
            "check",
            str(CORPUS / "safe-eip3009.json"),
            "--mandate",
            str(CORPUS / "mandate.json"),
        ]
    )
    assert code == 0
    assert "in scope" in capsys.readouterr().out


def test_effects_prints_json(capsys):
    assert main(["effects", str(CORPUS / "x402-safe.json")]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["effects"][0]["label"] == "x402.eip3009"
    assert payload["totalExposure"] == "5000000"


def test_batch_mode(capsys):
    code = main(
        [
            "batch",
            str(CORPUS / "safe-eip3009.json"),
            str(CORPUS / "x402-safe.json"),
            "--mandate",
            str(CORPUS / "mandate.json"),
        ]
    )
    assert code == 0
    assert "2 objects" in capsys.readouterr().out
