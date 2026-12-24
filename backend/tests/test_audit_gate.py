from typing import Any

import pytest

from tools.audit_gate import review


def report(score: str, label: str | None, fixed: str | None) -> dict[str, Any]:
    events = [{"introduced": "0"}] + ([{"fixed": fixed}] if fixed else [])
    vulnerability = {
        "id": "GHSA-1",
        "database_specific": {"severity": label} if label else {},
        "affected": [
            {
                "package": {"name": "demo", "ecosystem": "PyPI"},
                "ranges": [{"type": "ECOSYSTEM", "events": events}],
            }
        ],
    }
    package = {
        "package": {"name": "demo", "version": "1.0", "ecosystem": "PyPI"},
        "vulnerabilities": [vulnerability],
        "groups": [{"ids": ["GHSA-1"], "max_severity": score}],
    }
    return {"results": [{"packages": [package]}]}


@pytest.mark.parametrize(
    ("score", "label", "fixed", "blocks"),
    [
        ("9.8", None, "1.1", True),
        ("7.0", None, "1.1", True),
        ("", "HIGH", "1.1", True),
        ("9.8", None, None, False),
        ("5.3", "MODERATE", "1.1", False),
        ("", None, "1.1", False),
    ],
)
def test_only_high_severity_with_a_fix_blocks(
    score: str, label: str | None, fixed: str | None, blocks: bool
) -> None:
    blocking, reported = review(report(score, label, fixed))

    assert len(blocking) == (1 if blocks else 0)
    assert len(reported) == (0 if blocks else 1)


def test_clean_report_blocks_nothing() -> None:
    assert review({"results": []}) == ([], [])
