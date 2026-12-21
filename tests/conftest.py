"""Test setup — owned by the Engineer (CLAUDE.md Section 2).

Every acceptance test runs through this file, so Codex reviews every change to it as
closely as the tests themselves. Explain each change in the pull request. Never
change it to make an acceptance test easier to pass.

The fixture names below are the ones a spec's Interface contract names. Keep them
exactly; the Test Author's tests depend on them.

Fixtures for docs/specs/eliquis-storage-lookup.md:

- ``client``: the real app, started from the real approved data file.
- ``fixed_clock``: the app's "today"; tests call ``fixed_clock.set(date)``.
- ``start_app``: starts the app from a temporary copy (or a changed version) of the
  data file, to test start-up checks and changed data.

This app has no database (ADR-0001), so there is no ``database_url`` fixture, and it
calls no outside services, so there are no fakes.
"""

from __future__ import annotations

import datetime as dt
import logging
import tempfile
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import StartupError, create_app

REAL_DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "docs"
    / "clinical"
    / "data"
    / "storage.json"
)
# Fixed, non-empty version labels for tests (spec: "Test fixtures").
TEST_CODE_VERSION = "test-code-version"
TEST_CLINICAL_DATA_VERSION = "test-clinical-data-version"


@pytest.fixture(autouse=True)
def _silence_test_client_request_log() -> Iterator[None]:
    """Stop the test client's own per-request log line during tests.

    FastAPI's test client (built on httpx) logs every request it sends at INFO on the
    ``httpx`` logger, including the full URL and so the search term. That line comes
    from the test harness standing in for the user's browser, not from the app, but
    the "search term is never logged" tests (AC-17, VE-5) inspect every log record.
    Raising only the ``httpx`` logger to WARNING removes that one harness line. Every
    app logger, and every other logger, is still captured and checked.
    Approved by the Founder 2026-12-21.
    """
    httpx_logger = logging.getLogger("httpx")
    previous_level = httpx_logger.level
    httpx_logger.setLevel(logging.WARNING)
    try:
        yield
    finally:
        httpx_logger.setLevel(previous_level)


class FixedClock:
    """The app's "today" in tests. Tests must call ``set`` before the app reads it."""

    def __init__(self) -> None:
        self._today: dt.date | None = None

    def set(self, date: dt.date) -> None:
        if not isinstance(date, dt.date) or isinstance(date, dt.datetime):
            raise TypeError("fixed_clock.set() takes a datetime.date")
        self._today = date

    def today(self) -> dt.date:
        # Fail loudly rather than silently use a default date the test didn't choose.
        if self._today is None:
            raise AssertionError(
                "fixed_clock: call fixed_clock.set(date) before the app reads today's date"
            )
        return self._today


@pytest.fixture
def fixed_clock() -> FixedClock:
    """Controls the app's "today" for ``client`` and ``start_app``.

    ``fixed_clock.set(date)`` takes effect for the next request.
    """
    return FixedClock()


@pytest.fixture
def client(fixed_clock: FixedClock) -> Iterator[TestClient]:
    """Calls the real app, started from the real approved data file.

    If the real data file fails a start-up check (for example, a value not yet
    approved), ``create_app`` raises and every test using this fixture errors. It
    never skips, so a feature can't pass with tests that never ran.
    """
    app = create_app(
        data_file=REAL_DATA_FILE,
        code_version=TEST_CODE_VERSION,
        clinical_data_version=TEST_CLINICAL_DATA_VERSION,
        today=fixed_clock.today,
    )
    with TestClient(app) as test_client:
        yield test_client


@dataclass(frozen=True)
class StartResult:
    started: bool
    client: TestClient | None
    error_code: str | None


@pytest.fixture
def start_app(
    tmp_path: Path, fixed_clock: FixedClock
) -> Iterator[Callable[..., StartResult]]:
    """Start the real app from a data file written to a temporary folder.

    ``data_text=None`` writes the real approved data file's exact contents.
    ``data_file_present=False`` writes no data file. ``None`` for a version label
    means "missing". No data dictionary is ever written: the app never needs one.

    Only the app's own ``StartupError`` is turned into ``started=False``; any other
    error propagates, so a crash is never mistaken for a refused start.
    """
    with ExitStack() as clients:

        def _start(
            *,
            data_text: str | None = None,
            data_file_present: bool = True,
            code_version: str | None = TEST_CODE_VERSION,
            clinical_data_version: str | None = TEST_CLINICAL_DATA_VERSION,
        ) -> StartResult:
            folder = Path(tempfile.mkdtemp(dir=tmp_path))
            data_file = folder / "storage.json"
            if data_file_present:
                text = (
                    REAL_DATA_FILE.read_text(encoding="utf-8")
                    if data_text is None
                    else data_text
                )
                data_file.write_text(text, encoding="utf-8")
            try:
                app = create_app(
                    data_file=data_file,
                    code_version=code_version,
                    clinical_data_version=clinical_data_version,
                    today=fixed_clock.today,
                )
            except StartupError as error:
                return StartResult(
                    started=False, client=None, error_code=error.error_code
                )
            test_client = clients.enter_context(TestClient(app))
            return StartResult(started=True, client=test_client, error_code=None)

        yield _start
