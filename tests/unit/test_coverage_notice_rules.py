"""Unit tests for the coverage notice and the result blocks (docs/specs/coverage-notice.md).

- the notice is set on found answers only (R1), and its text never depends on data (R5);
- the page shows it once, before the first block, on found answers only (R2);
- each result block is a <section> carrying its product_id, in results order (R3).

The template is rendered directly with stand-in products, so these tests use no
clinical values.
"""

from __future__ import annotations

from html.parser import HTMLParser
from types import SimpleNamespace
from typing import Any

import pytest

from backend.web import routes
from backend.web.routes import (
    COVERAGE_NOTICE,
    FOUND,
    INVALID_INPUT,
    NOT_FOUND,
    Answer,
)

DISPLAY_KEYS_USED_BY_PAGE = (
    "product_id",
    "brand_name",
    "generic_name",
    "dosage_form",
    "storage_statement",
    "storage_temperature_range",
    "storage_excursion",
    "do_not_freeze",
    "protect_from_light",
    "protect_from_moisture",
    "after_first_use_statement",
    "after_first_use_temperature_range",
    "after_first_use_duration",
    "label_url",
    "label_version",
)


def _stand_in(product_id: str) -> tuple[Any, Any]:
    display: dict[str, Any] = dict.fromkeys(DISPLAY_KEYS_USED_BY_PAGE)
    display.update(
        product_id=product_id,
        brand_name=f"Brand {product_id}",
        generic_name=f"generic {product_id}",
        dosage_form="form",
        storage_statement=f"statement {product_id}",
        storage_temperature_range="range",
        label_url="https://example.invalid/label",
        label_version="v1",
    )
    product = SimpleNamespace(display=display)
    freshness = SimpleNamespace(warning=None, last_verified="2026-01-01")
    return product, freshness


def _render(answer: Answer | None) -> str:
    return routes._templates.get_template(  # pyright: ignore[reportPrivateUsage]
        "index.html"
    ).render(answer=answer, code_version="code", clinical_data_version="data")


class _Page(HTMLParser):
    """Records, in document order, the notice element and the result sections."""

    def __init__(self) -> None:
        super().__init__()
        self.order: list[str] = []
        self.notice_text: list[str] = []
        self._in_notice = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if attr.get("id") == "coverage-notice":
            self.order.append(f"notice:{tag}")
            self._in_notice = True
        if tag == "section":
            self.order.append(f"section:{attr.get('data-product-id')}")

    def handle_endtag(self, tag: str) -> None:
        if tag == "p":
            self._in_notice = False

    def handle_data(self, data: str) -> None:
        if self._in_notice:
            self.notice_text.append(data)


def _parse(html: str) -> _Page:
    page = _Page()
    page.feed(html)
    return page


def _found(*product_ids: str) -> Answer:
    return Answer(FOUND, "q", None, None, [_stand_in(pid) for pid in product_ids])


@pytest.mark.parametrize(
    ("status", "expected"),
    [(FOUND, COVERAGE_NOTICE), (NOT_FOUND, None), (INVALID_INPUT, None)],
)
def test_notice_is_set_on_found_answers_only(status: str, expected: str | None) -> None:
    answer = Answer(status, None, None, None, [])
    assert answer.coverage_notice == expected


def test_notice_text_is_the_approved_wording_on_one_line() -> None:
    assert COVERAGE_NOTICE == (
        "Only the products shown here are in this app. Other products with the "
        "same brand name or generic name may exist, are not covered here, and may "
        "need different storage. Check the dosage form and the label of the "
        "product you have."
    )
    assert "  " not in COVERAGE_NOTICE
    assert ":" not in COVERAGE_NOTICE


def test_notice_does_not_depend_on_which_products_are_found() -> None:
    assert _found("a").coverage_notice == _found("b", "c").coverage_notice


def test_found_page_shows_notice_once_before_blocks_in_results_order() -> None:
    page = _parse(_render(_found("b-product", "a-product")))
    assert page.order == ["notice:p", "section:b-product", "section:a-product"]
    assert "".join(page.notice_text) == COVERAGE_NOTICE


@pytest.mark.parametrize(
    "answer",
    [
        None,
        Answer(NOT_FOUND, "q", None, "No storage information found.", []),
        Answer(INVALID_INPUT, None, "name_empty", "Enter a name.", []),
    ],
    ids=["landing", "not_found", "invalid_input"],
)
def test_other_pages_show_no_notice_and_no_blocks(answer: Answer | None) -> None:
    html = _render(answer)
    assert _parse(html).order == []
    assert COVERAGE_NOTICE not in html


def test_block_attribute_is_escaped() -> None:
    html = _render(_found('x"><script>'))
    assert 'data-product-id="x&#34;&gt;&lt;script&gt;"' in html
    assert "<script>" not in html
