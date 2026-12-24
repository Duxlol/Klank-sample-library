from tools.export_openapi import OPENAPI_FILE, current_openapi


def test_the_frontend_has_the_current_api_description() -> None:
    assert OPENAPI_FILE.read_text(encoding="utf-8") == current_openapi(), "Run `just types`."
