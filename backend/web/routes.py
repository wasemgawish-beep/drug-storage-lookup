"""The JSON route and the page. Both use the same lookup, rules, and HTTP status codes.

Every answer carries the code version and clinical-data version, and every lookup
writes exactly one log record on ``storage_lookup``. The search term is never logged.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from backend.clinical.data import Product
from backend.clinical.freshness import NOT_REVERIFIED, Freshness, assess
from backend.clinical.lookup import check_name, find_products

LOGGER_NAME = "storage_lookup"
logger = logging.getLogger(LOGGER_NAME)

FOUND = "found"
NOT_FOUND = "not_found"
INVALID_INPUT = "invalid_input"

NOT_FOUND_MESSAGE = "No storage information found for this name."
ERROR_MESSAGES = {
    "name_required": "Enter a brand or generic name.",
    "name_empty": "Enter a brand or generic name.",
    "name_too_long": "Name is too long (maximum 100 characters).",
}

# Fixed app wording, not a clinical value: it names no product, so it is the same
# whatever the data holds (docs/specs/coverage-notice.md R5, ADR-0004). Shown on
# every found answer, never logged.
COVERAGE_NOTICE = (
    "Only the products shown here are in this app. Other products with the same "
    "brand name or generic name may exist, are not covered here, and may need "
    "different storage. Check the dosage form and the label of the product you have."
)

# Autoescaping is forced on for every template, whatever its file name (ADR-0001).
# No template marks a value safe.
_templates = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=True,
    undefined=StrictUndefined,
)


@dataclass(frozen=True)
class AppData:
    """What the routes need, fixed at start-up."""

    products: list[Product]
    code_version: str
    clinical_data_version: str
    today: Callable[[], dt.date]


@dataclass(frozen=True)
class Answer:
    status: str
    query: str | None
    error: str | None
    message: str | None
    results: list[tuple[Product, Freshness]]

    @property
    def http_status(self) -> int:
        return 400 if self.status == INVALID_INPUT else 200

    @property
    def coverage_notice(self) -> str | None:
        return COVERAGE_NOTICE if self.status == FOUND else None


def _answer(data: AppData, raw_name: str | None) -> Answer:
    checked = check_name(raw_name)
    if checked.query is None:
        error = checked.error or "name_required"
        return Answer(INVALID_INPUT, None, error, ERROR_MESSAGES[error], [])
    matches = find_products(data.products, checked.query)
    if not matches:
        return Answer(NOT_FOUND, checked.query, None, NOT_FOUND_MESSAGE, [])
    today = data.today()
    results = [(product, assess(product, today)) for product in matches]
    return Answer(FOUND, checked.query, None, None, results)


def _log_lookup(data: AppData, route: str, answer: Answer) -> None:
    # Never include the search term: it is free text and could be a patient name.
    logger.info(
        json.dumps(
            {
                "event": "storage_lookup",
                "route": route,
                "outcome": answer.status,
                "product_ids": [product.product_id for product, _ in answer.results],
                "not_reverified_product_ids": [
                    product.product_id
                    for product, freshness in answer.results
                    if freshness.status == NOT_REVERIFIED
                ],
                "code_version": data.code_version,
                "clinical_data_version": data.clinical_data_version,
            }
        )
    )


def _app_data(request: Request) -> AppData:
    data: AppData = request.app.state.app_data
    return data


def build_router() -> APIRouter:
    router = APIRouter()

    @router.get("/api/storage")
    def api_storage(
        request: Request,
    ) -> JSONResponse:  # pyright: ignore[reportUnusedFunction]
        data = _app_data(request)
        answer = _answer(data, request.query_params.get("name"))
        _log_lookup(data, "api", answer)
        body: dict[str, Any] = {
            "query": answer.query,
            "status": answer.status,
            "results": [
                {**product.display, "freshness": freshness.as_json()}
                for product, freshness in answer.results
            ],
            "coverage_notice": answer.coverage_notice,
            "message": answer.message,
            "error": answer.error,
            "code_version": data.code_version,
            "clinical_data_version": data.clinical_data_version,
        }
        return JSONResponse(body, status_code=answer.http_status)

    @router.get("/", response_class=HTMLResponse)
    def page(request: Request) -> HTMLResponse:  # pyright: ignore[reportUnusedFunction]
        data = _app_data(request)
        raw_name = request.query_params.get("name")
        answer = None
        if raw_name is not None:
            answer = _answer(data, raw_name)
            _log_lookup(data, "page", answer)
        html = _templates.get_template("index.html").render(
            answer=answer,
            code_version=data.code_version,
            clinical_data_version=data.clinical_data_version,
        )
        return HTMLResponse(
            html, status_code=answer.http_status if answer is not None else 200
        )

    return router
