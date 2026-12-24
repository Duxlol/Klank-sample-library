import pytest

from licenses import allowed_license


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("http://creativecommons.org/publicdomain/zero/1.0/", "CC0-1.0"),
        ("https://creativecommons.org/publicdomain/mark/1.0/", "PDM-1.0"),
        ("http://creativecommons.org/licenses/by/3.0/", "CC-BY-3.0"),
        ("https://creativecommons.org/licenses/by/4.0", "CC-BY-4.0"),
    ],
)
def test_open_licenses_are_kept_with_their_version(url: str, expected: str) -> None:
    license = allowed_license(url)
    assert license is not None
    assert license.id == expected


@pytest.mark.parametrize(
    "url",
    [
        "http://creativecommons.org/licenses/by-nc/3.0/",
        "http://creativecommons.org/licenses/by-nd/4.0/",
        "http://creativecommons.org/licenses/by-sa/4.0/",
        "http://creativecommons.org/licenses/by-nc-sa/4.0/",
        "http://creativecommons.org/licenses/sampling+/1.0/",
        "Attribution",
        "",
        None,
    ],
)
def test_other_and_unclear_licenses_are_rejected(url: str | None) -> None:
    assert allowed_license(url) is None
