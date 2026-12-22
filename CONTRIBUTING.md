# Contributing

## Setup

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Adding a corpus case

1. Add `corpus/<name>.json` with a `kind`.
2. Add the expected codes to `corpus/manifest.json`.
3. Run `authority-closure scan corpus`.
4. If the result surprises you, decide whether the fixture or the checker is
   wrong before changing either.

A case that produces no violations is as useful as one that produces five. Keep
both.

## Adding an object kind

- Parser in `parsers.py`
- Effect mapping in `closure.py`
- Tests for the effect shape and for containment
- A line in the README table
- A note in `docs/closure.md` if the new kind binds fields differently

## Style

- Python 3.10+, no runtime dependencies
- Violation codes are `authority.<thing>`, lowercase, dot-separated
- Comments explain why the protocol behaves the way it does
- `pytest` before a pull request

## Security

See [SECURITY.md](SECURITY.md).
