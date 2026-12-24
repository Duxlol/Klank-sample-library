"""Read an OSV-Scanner report. Fail on high-severity issues that have a fix, and list the rest."""

import json
import sys
from pathlib import Path
from typing import Any

HIGH_CVSS_SCORE = 7.0


def is_high_severity(group: dict[str, Any], vulnerabilities: list[dict[str, Any]]) -> bool:
    if float(group.get("max_severity") or 0) >= HIGH_CVSS_SCORE:
        return True
    # Some advisories have a severity label but no CVSS score.
    labels = {v.get("database_specific", {}).get("severity") for v in vulnerabilities}
    return bool(labels & {"HIGH", "CRITICAL"})


def fixed_versions(package_name: str, vulnerabilities: list[dict[str, Any]]) -> set[str]:
    return {
        event["fixed"]
        for vulnerability in vulnerabilities
        for affected in vulnerability.get("affected", [])
        if affected.get("package", {}).get("name") == package_name
        for version_range in affected.get("ranges", [])
        if version_range["type"] != "GIT"
        for event in version_range["events"]
        if "fixed" in event
    }


def review(report: dict[str, Any]) -> tuple[list[str], list[str]]:
    blocking: list[str] = []
    reported: list[str] = []
    for result in report.get("results") or []:
        for entry in result["packages"]:
            package = entry["package"]
            for group in entry.get("groups", []):
                vulnerabilities = [v for v in entry["vulnerabilities"] if v["id"] in group["ids"]]
                high = is_high_severity(group, vulnerabilities)
                fixes = fixed_versions(package["name"], vulnerabilities)
                line = (
                    f"{package['name']} {package['version']}: {group['ids'][0]}, "
                    f"{'high' if high else 'lower'} severity, "
                    f"fixed in {', '.join(sorted(fixes)) or 'no version yet'}"
                )
                (blocking if high and fixes else reported).append(line)
    return blocking, reported


def main() -> int:
    blocking, reported = review(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    for line in reported:
        print(f"Reported: {line}")
    for line in blocking:
        print(f"Must fix: {line}")
    if not blocking:
        print("No high-severity issues with a fix available.")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
