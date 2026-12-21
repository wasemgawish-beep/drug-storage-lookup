"""App start-up: ``create_app``, the start-up checks, and the version labels.

The app fails closed. ``create_app`` refuses to build an app (it raises
``StartupError``) when anything it would serve can't be trusted. It checks, in this
order, and the first failing group decides the error code (spec AC-18):

1. version labels  -> ``version_label_missing``
2. data file       -> ``data_file_missing`` / ``data_file_invalid``
3. approval        -> ``entry_not_approved``

Run it for real with (see README.md):

    uvicorn backend.main:create_app_from_env --factory
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
from collections.abc import Callable
from pathlib import Path

from fastapi import FastAPI

from backend.clinical.data import DataFileError, load_products
from backend.web.access_log import install_access_log_filter
from backend.web.routes import LOGGER_NAME, AppData, build_router

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_FILE = REPO_ROOT / "docs" / "clinical" / "data" / "storage.json"
CODE_VERSION_ENV = "APP_CODE_VERSION"
CLINICAL_DATA_VERSION_ENV = "APP_CLINICAL_DATA_VERSION"

_VERSION_LABEL_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")

logger = logging.getLogger(LOGGER_NAME)


class StartupError(Exception):
    """The app refused to start. ``error_code`` is one of the AC-18 codes."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(f"{error_code}: {message}")
        self.error_code = error_code


def create_app(
    *,
    code_version: str | None,
    clinical_data_version: str | None,
    data_file: Path = DEFAULT_DATA_FILE,
    today: Callable[[], dt.date] = dt.date.today,
) -> FastAPI:
    """Build the app, or raise ``StartupError`` if it can't be trusted.

    ``today`` supplies "today" for the freshness rules; tests pass a fixed clock.
    The app reads only ``data_file``. It never opens DATA_DICTIONARY.md (ADR-0002).
    """
    try:
        _check_version_label("code_version", code_version)
        _check_version_label("clinical_data_version", clinical_data_version)
        try:
            products = load_products(data_file)
        except DataFileError as error:
            raise StartupError(error.code, error.message) from error
    except StartupError as error:
        logger.error(
            json.dumps(
                {
                    "event": "startup_refused",
                    "error_code": error.error_code,
                    "message": str(error),
                }
            )
        )
        raise

    # Both labels passed _check_version_label, so they are non-empty strings.
    app_data = AppData(
        products=products,
        code_version=str(code_version),
        clinical_data_version=str(clinical_data_version),
        today=today,
    )
    app = FastAPI(
        title="CORE Storage Lookup",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.app_data = app_data
    app.include_router(build_router())
    install_access_log_filter()

    logger.info(
        json.dumps(
            {
                "event": "startup",
                "code_version": app_data.code_version,
                "clinical_data_version": app_data.clinical_data_version,
                "records_loaded": len(products),
            }
        )
    )
    return app


def create_app_from_env() -> FastAPI:
    """Production entry point: version labels from the environment, real data file."""
    send_app_log_to_stderr()
    return create_app(
        code_version=os.environ.get(CODE_VERSION_ENV),
        clinical_data_version=os.environ.get(CLINICAL_DATA_VERSION_ENV),
    )


def send_app_log_to_stderr() -> None:
    """Write the ``storage_lookup`` log (lookups and start-up) to stderr.

    uvicorn sets up only its own loggers, so without this the per-lookup log records
    the spec requires would be created but written nowhere. Tests don't call this:
    they read the records directly. Safe to call more than once.
    """
    app_logger = logging.getLogger(LOGGER_NAME)
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        app_logger.addHandler(handler)
    app_logger.setLevel(logging.INFO)


def _check_version_label(name: str, value: str | None) -> None:
    """1–64 characters from A–Z a–z 0–9 . _ - ; never defaulted to a placeholder."""
    if value is None or not _VERSION_LABEL_RE.fullmatch(value):
        raise StartupError(
            "version_label_missing",
            f"{name} must be 1-64 characters from A-Z a-z 0-9 . _ -",
        )
