"""Decides which licenses the library may keep (Section 7 of the master plan)."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class License:
    id: str
    url: str


CC0 = License("CC0-1.0", "https://creativecommons.org/publicdomain/zero/1.0/")
CC_BY_4 = License("CC-BY-4.0", "https://creativecommons.org/licenses/by/4.0/")

_ZERO = re.compile(r"creativecommons\.org/publicdomain/zero/1\.0(/|$)")
_PUBLIC_DOMAIN = re.compile(r"creativecommons\.org/publicdomain/mark/1\.0(/|$)")
_BY = re.compile(r"creativecommons\.org/licenses/by/(\d\.\d)(/|$)")


def allowed_license(url: str | None) -> License | None:
    """Return the license when it is CC0, public domain or CC BY, otherwise None."""
    text = (url or "").strip().lower()
    if _ZERO.search(text):
        return CC0
    if _PUBLIC_DOMAIN.search(text):
        return License("PDM-1.0", "https://creativecommons.org/publicdomain/mark/1.0/")
    if match := _BY.search(text):
        version = match.group(1)
        return License(f"CC-BY-{version}", f"https://creativecommons.org/licenses/by/{version}/")
    return None
