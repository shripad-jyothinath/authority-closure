from pathlib import Path

from authority_closure.corpus import scan

CORPUS = Path(__file__).parents[1] / "corpus"


def test_every_corpus_case_matches_its_manifest():
    results = scan(CORPUS)
    assert results

    for case, violations in results:
        actual = {v.code for v in violations}
        assert actual == set(case.expected), (
            f"{case.name}: expected {sorted(case.expected)}, got {sorted(actual)}"
        )


def test_the_corpus_has_both_clean_and_dirty_cases():
    results = scan(CORPUS)
    clean = [case.name for case, violations in results if not violations]
    dirty = [case.name for case, violations in results if violations]
    assert clean
    assert len(dirty) >= 8
