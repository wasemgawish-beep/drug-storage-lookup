"""Test setup — owned by the Engineer (CLAUDE.md Section 2).

Every acceptance test runs through this file, so Codex reviews every change to it as
closely as the tests themselves. Explain each change in the pull request. Never
change it to make an acceptance test easier to pass.

The fixture names below are the ones a spec's Interface contract names. Keep them
exactly; the Test Author's tests depend on them. Add fake outside services and a fixed
clock as each spec lists them.

This is a starter. Fill in the TODOs when the app's first feature is built.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import pytest


@pytest.fixture
def database_url(tmp_path) -> Iterator[str]:
    """A real temporary database, created fresh for each test and thrown away after.

    Starter choice: a temporary SQLite file. If the app relies on PostgreSQL-specific
    behavior, switch to a temporary PostgreSQL database (a decision for an ADR).
    Only outside services are ever faked — never the app's own database.
    """
    yield f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture
def client(database_url: str) -> Iterator[object]:
    """Calls the app through its API, the way a user or another system would.

    TODO(first feature): adjust the module and factory names below to the app's real
    ones, and create the tables (for example by running the app's migrations).
    Until it is connected, every test that uses it FAILS on purpose (it never skips),
    so a feature can't pass with tests that never ran.
    """
    import importlib

    from fastapi.testclient import TestClient

    try:
        module = importlib.import_module("backend.main")
        create_app = module.create_app
    except (ImportError, AttributeError):
        pytest.fail(
            "tests/conftest.py: connect the client fixture to the app (backend.main.create_app)."
        )
    app = create_app(database_url=database_url)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fixed_clock() -> dt.date:
    """A fixed 'today', so date-based behavior (re-check and effective dates) is repeatable.

    TODO(first feature that uses dates): make the app read today's date from one place,
    and point that place at this value during tests.
    """
    return dt.date(2026, 1, 15)


# Fake outside services (payer API, EHR, Surescripts, pharmacy switch) go here, one
# fixture per service the spec names, each able to act normal, slow, down, or erroring.
