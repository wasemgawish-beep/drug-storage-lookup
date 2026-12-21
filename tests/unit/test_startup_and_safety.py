"""Unit tests for start-up, the production entry point, and safety properties.

- start-up logs (refusal at ERROR with its code; success at INFO);
- version labels from the environment, never defaulted;
- the app never reads DATA_DICTIONARY.md and never marks template output safe;
- an unexpected error returns a generic 500 with no stack trace;
- the uvicorn access-log filter removes the query string (the search term).
"""

from __future__ import annotations

import ast
import datetime as dt
import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.main import (
    CLINICAL_DATA_VERSION_ENV,
    CODE_VERSION_ENV,
    DEFAULT_DATA_FILE,
    StartupError,
    create_app,
    create_app_from_env,
    send_app_log_to_stderr,
)
from backend.web import routes
from backend.web.access_log import (
    ACCESS_LOGGER,
    StripQueryString,
    install_access_log_filter,
)
from backend.web.routes import LOGGER_NAME

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND = REPO_ROOT / "backend"


@pytest.fixture(autouse=True)
def _restore_app_logger() -> Iterator[None]:
    """The production entry point adds a stderr handler; undo it after each test."""
    app_logger = logging.getLogger(LOGGER_NAME)
    handlers, level = list(app_logger.handlers), app_logger.level
    try:
        yield
    finally:
        app_logger.handlers[:] = handlers
        app_logger.setLevel(level)


def test_production_entry_point_writes_the_app_log_to_stderr_once() -> None:
    app_logger = logging.getLogger(LOGGER_NAME)
    app_logger.handlers.clear()
    send_app_log_to_stderr()
    send_app_log_to_stderr()
    assert [type(h) for h in app_logger.handlers] == [logging.StreamHandler]
    assert app_logger.level == logging.INFO
    assert app_logger.propagate is True  # tests still see the records


def _start(data_file: Path = DEFAULT_DATA_FILE) -> FastAPI:
    return create_app(
        code_version="c1", clinical_data_version="d1", data_file=data_file
    )


def test_refused_start_logs_its_code_at_error_and_no_startup_line(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with (
        caplog.at_level(logging.INFO, logger="storage_lookup"),
        pytest.raises(StartupError) as caught,
    ):
        _start(data_file=tmp_path / "absent.json")
    assert caught.value.error_code == "data_file_missing"
    records = [r for r in caplog.records if r.name == "storage_lookup"]
    assert [r.levelno for r in records] == [logging.ERROR]
    assert json.loads(records[0].getMessage())["error_code"] == "data_file_missing"


def test_successful_start_logs_versions_and_record_count(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="storage_lookup"):
        _start()
    (record,) = [r for r in caplog.records if r.name == "storage_lookup"]
    payload = json.loads(record.getMessage())
    assert record.levelno == logging.INFO
    assert payload["code_version"] == "c1"
    assert payload["clinical_data_version"] == "d1"
    assert payload["records_loaded"] >= 1


def test_production_entry_point_refuses_without_version_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(CODE_VERSION_ENV, raising=False)
    monkeypatch.setenv(CLINICAL_DATA_VERSION_ENV, "d1")
    with pytest.raises(StartupError) as caught:
        create_app_from_env()
    assert caught.value.error_code == "version_label_missing"


def test_production_entry_point_uses_labels_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(CODE_VERSION_ENV, "abc1234")
    monkeypatch.setenv(CLINICAL_DATA_VERSION_ENV, "def5678")
    app = create_app_from_env()
    with TestClient(app) as client:
        body = client.get("/api/storage", params={"name": ""}).json()
    assert (body["code_version"], body["clinical_data_version"]) == (
        "abc1234",
        "def5678",
    )


def _code_strings(path: Path) -> list[str]:
    """Every string value in a module's code, leaving out docstrings and comments."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
            ):
                docstrings.add(id(body[0].value))
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in docstrings
    ]


def test_backend_code_never_names_the_data_dictionary() -> None:
    offenders = [
        str(path.relative_to(REPO_ROOT))
        for path in BACKEND.rglob("*.py")
        if any("DICTIONARY" in text.upper() for text in _code_strings(path))
    ]
    templates = [
        str(path.relative_to(REPO_ROOT))
        for path in BACKEND.rglob("*.html")
        if "DICTIONARY" in path.read_text(encoding="utf-8").upper()
    ]
    assert offenders + templates == []


def test_dictionary_scan_would_catch_a_reference(tmp_path: Path) -> None:
    # Negative control for the scan above: a path in code is caught, a mention in
    # a docstring is not.
    sample = tmp_path / "sample.py"
    sample.write_text(
        '"""Mentions DATA_DICTIONARY.md only in a docstring."""\n'
        'PATH = "docs/clinical/DATA_DICTIONARY.md"\n',
        encoding="utf-8",
    )
    found = [text for text in _code_strings(sample) if "DATA_DICTIONARY" in text]
    assert found == ["docs/clinical/DATA_DICTIONARY.md"]


def test_templates_autoescape_and_never_mark_values_safe() -> None:
    env = routes._templates  # pyright: ignore[reportPrivateUsage]
    assert env.autoescape is True
    for path in BACKEND.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".html"}:
            text = path.read_text(encoding="utf-8")
            assert "|safe" not in text.replace(" ", ""), path
            assert "Markup(" not in text, path


def test_unexpected_error_is_a_generic_500_without_a_stack_trace() -> None:
    def broken_clock() -> dt.date:
        raise RuntimeError("clock failure in /secret/path.py")

    app = create_app(code_version="c1", clinical_data_version="d1", today=broken_clock)
    with TestClient(app, raise_server_exceptions=False) as client:
        # A name that matches, so the app asks the clock for today's date.
        product_name = app.state.app_data.products[0].brand_name
        response = client.get("/api/storage", params={"name": product_name})
    assert response.status_code == 500
    for leak in ("Traceback", 'File "', "/secret/path.py", "clock failure"):
        assert leak not in response.text


def test_api_docs_are_not_served() -> None:
    with TestClient(_start()) as client:
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert client.get(path).status_code == 404


def _access_record(path: str) -> logging.LogRecord:
    # Built exactly as uvicorn 0.58 builds its access-log record.
    return logging.LogRecord(
        ACCESS_LOGGER,
        logging.INFO,
        __file__,
        0,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", path, "1.1", 200),
        None,
    )


def test_access_log_filter_removes_the_query_string() -> None:
    record = _access_record("/?name=zz-unique-term-7Q")
    assert StripQueryString().filter(record) is True
    assert record.getMessage() == '127.0.0.1:5000 - "GET / HTTP/1.1" 200'


def test_access_log_filter_leaves_paths_without_a_query_alone() -> None:
    record = _access_record("/api/storage")
    StripQueryString().filter(record)
    assert record.getMessage() == '127.0.0.1:5000 - "GET /api/storage HTTP/1.1" 200'


def test_access_log_filter_is_installed_once() -> None:
    install_access_log_filter()
    install_access_log_filter()
    logger = logging.getLogger(ACCESS_LOGGER)
    assert sum(isinstance(f, StripQueryString) for f in logger.filters) == 1
