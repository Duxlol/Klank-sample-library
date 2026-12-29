import pytest

from tools.list_tagger_packages import MACOS, WINDOWS, needed_packages, wheels

LOCKFILE = """
[[package]]
name = "fast"
wheels = [
    { url = "https://files.example/a/fast-1.0-py3-none-any.whl", size = 1, hash = "sha256:aa" },
    { url = "https://files.example/b/fast-1.0-cp313-cp313-win_amd64.whl", size = 2, hash = "sha256:bb" },
    { url = "https://files.example/c/fast-1.0-cp313-cp313-win_arm64.whl", size = 3, hash = "sha256:cc" },
    { url = "https://files.example/d/fast-1.0-cp314-cp314-win_amd64.whl", size = 4, hash = "sha256:dd" },
    { url = "https://files.example/e/fast-1.0-cp313-cp313-macosx_12_0_arm64.whl", size = 5, hash = "sha256:ff" },
    { url = "https://files.example/f/fast-1.0-cp313-cp313-macosx_15_0_arm64.whl", size = 6, hash = "sha256:ab" },
]
[[package]]
name = "linux-only"
wheels = [{ url = "https://files.example/l-1.0-cp313-cp313-linux_x86_64.whl", size = 1, hash = "sha256:ee" }]
"""  # noqa: E501


def test_only_packages_for_the_system_are_needed() -> None:
    requirements = """
# This file was made by uv
Fast==1.0
    # via app
colorama==0.4 ; sys_platform == 'win32'
uvloop==1 ; sys_platform != 'win32'
old==1 ; python_full_version < '3.13'
"""
    assert needed_packages(requirements, WINDOWS) == {"fast", "colorama"}
    assert needed_packages(requirements, MACOS) == {"fast", "uvloop"}


def test_the_wheel_for_the_apps_own_python_is_picked() -> None:
    assert wheels({"fast"}, LOCKFILE, WINDOWS) == [
        {
            "name": "fast-1.0-cp313-cp313-win_amd64.whl",
            "url": "https://files.example/b/fast-1.0-cp313-cp313-win_amd64.whl",
            "size": 2,
            "sha256": "bb",
        }
    ]


def test_a_wheel_for_a_newer_macos_is_not_picked() -> None:
    [wheel] = wheels({"fast"}, LOCKFILE, MACOS)
    assert wheel["name"] == "fast-1.0-cp313-cp313-macosx_12_0_arm64.whl"


def test_a_package_that_windows_cannot_use_is_reported() -> None:
    with pytest.raises(ValueError, match="linux-only"):
        wheels({"linux-only"}, LOCKFILE, WINDOWS)
