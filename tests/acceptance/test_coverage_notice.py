"""Acceptance tests for docs/specs/coverage-notice.md.

Black-box tests written strictly from the approved spec and approved clinical
data file (read-only). All tests interact with the app only through the
fixtures defined in the spec's Interface contract: `client`, `fixed_clock`,
`start_app`, and `caplog`.
"""

from __future__ import annotations

import copy
import datetime
import json
import logging
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = REPO_ROOT / "docs" / "clinical" / "data" / "storage.json"

# Fixed app wording from docs/specs/coverage-notice.md (not a clinical value).
COVERAGE_NOTICE_TEXT = (
    "Only the products shown here are in this app. Other products with the same "
    "brand name or generic name may exist, are not covered here, and may need "
    "different storage. Check the dosage form and the label of the product you "
    "have."
)

ELIQUIS_DISPLAY_KEYS = (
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
    "label_url",
    "label_version",
)

APPROVAL_KEYS = (
    "entry_status",
    "entry_verification",
    "effective_from",
    "effective_until",
    "recheck_date",
)

CORE_DATA_KEYS = ELIQUIS_DISPLAY_KEYS + APPROVAL_KEYS

OPTIONAL_AFTER_FIRST_USE_KEYS = (
    "after_first_use_statement",
    "after_first_use_temperature_range",
    "after_first_use_duration",
)

DISPLAY_KEYS_15 = ELIQUIS_DISPLAY_KEYS + OPTIONAL_AFTER_FIRST_USE_KEYS

LABEL_AFU_STATEMENT = "Storage after first use:"
LABEL_AFU_TEMPERATURE = "Temperature after first use:"
LABEL_AFU_DURATION = "Storage period after first use:"

NEW_PAGE_LABELS = (
    LABEL_AFU_STATEMENT,
    LABEL_AFU_TEMPERATURE,
    LABEL_AFU_DURATION,
)

ALL_BLOCK_LABELS = (
    "Storage statement:",
    "Temperature:",
    "Excursions:",
    "Freezing:",
    "Light:",
    "Moisture:",
    LABEL_AFU_STATEMENT,
    LABEL_AFU_TEMPERATURE,
    LABEL_AFU_DURATION,
    "Source:",
    "Last verified:",
    "Code version:",
    "Clinical-data version:",
)

EXPECTED_LOG_KEYS = {
    "event",
    "route",
    "outcome",
    "product_ids",
    "not_reverified_product_ids",
    "code_version",
    "clinical_data_version",
}

NOT_FOUND_API_MESSAGE = "No storage information found for this name."


def _load_approved_data() -> dict[str, Any]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _load_record(product_id: str) -> dict[str, Any]:
    data = _load_approved_data()
    matches = [r for r in data["records"] if r["product_id"] == product_id]
    assert len(matches) == 1, (
        f"Expected exactly one record with product_id {product_id!r} in "
        "docs/clinical/data/storage.json."
    )
    return matches[0]


def _load_eliquis_record() -> dict[str, Any]:
    return _load_record("eliquis-tablet")


def _build_eliquis_only_data() -> dict[str, Any]:
    """Build the Eliquis-only data file by filtering storage.json."""
    raw = _load_approved_data()
    eliquis_matches = [
        r for r in raw["records"] if r["product_id"] == "eliquis-tablet"
    ]
    assert len(eliquis_matches) == 1, (
        "Expected exactly one record with product_id 'eliquis-tablet' in "
        "docs/clinical/data/storage.json."
    )
    return {
        "field_entries": {
            key: copy.deepcopy(raw["field_entries"][key]) for key in CORE_DATA_KEYS
        },
        "records": [copy.deepcopy(eliquis_matches[0])],
    }


def _build_ac8_two_record_data(
    *, reverse_order: bool = False
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build the Eliquis AC-8 two-record file (`eliquis-tablet` and
    `test-copy-a`, with only the 17 core `field_entries`).
    """
    data = _build_eliquis_only_data()
    eliquis_record = data["records"][0]
    test_copy = copy.deepcopy(eliquis_record)
    test_copy["product_id"] = "test-copy-a"
    if reverse_order:
        data["records"] = [test_copy, eliquis_record]
    else:
        data["records"] = [eliquis_record, test_copy]
    return data, eliquis_record, test_copy


def _assert_date_preconditions(
    record: dict[str, Any],
) -> tuple[datetime.date, datetime.date]:
    pid = record["product_id"]
    assert record["effective_until"] == "open", (
        f"Broken date precondition for {pid!r}: effective_until must be 'open', "
        f"got {record['effective_until']!r}."
    )
    effective_from = datetime.date.fromisoformat(record["effective_from"])
    recheck_date = datetime.date.fromisoformat(record["recheck_date"])
    assert recheck_date >= effective_from + datetime.timedelta(days=2), (
        f"Broken date precondition for {pid!r}: recheck_date must be at least "
        f"2 days after effective_from (effective_from={effective_from.isoformat()}, "
        f"recheck_date={recheck_date.isoformat()})."
    )
    return effective_from, recheck_date


def _extract_last_verified(record: dict[str, Any]) -> str:
    prefix = "Approved by Founder "
    verification = record["entry_verification"]
    assert verification.startswith(prefix), (
        f"Expected entry_verification to start with {prefix!r}, "
        f"got {verification!r}."
    )
    return verification[len(prefix) :]


def _assert_version_labels_present(body: dict[str, Any]) -> None:
    for key in ("code_version", "clinical_data_version"):
        assert key in body, f"Missing version field {key!r} in response."
        assert isinstance(body[key], str) and body[key].strip() != "", (
            f"Expected non-empty string for {key!r}, got {body[key]!r}."
        )


def _assert_no_stack_trace(text: str) -> None:
    assert "Traceback" not in text, "Response must not contain a stack trace."
    assert 'File "' not in text, "Response must not expose source file paths."


def _all_live_search_names() -> list[str]:
    """Return every distinct brand_name and generic_name in live storage.json."""
    data = _load_approved_data()
    seen: set[str] = set()
    names: list[str] = []
    for record in data["records"]:
        for key in ("brand_name", "generic_name"):
            name = record[key]
            if name not in seen:
                seen.add(name)
                names.append(name)
    assert len(names) > 0, "Expected at least one brand/generic name in storage.json."
    return names


@dataclass
class _NoticeElement:
    tag: str
    start_order: int
    start_offset: int
    start_tag_len: int
    inside_result_block: bool
    end_order: int | None = None
    end_offset: int | None = None
    depth: int = 1
    text_parts: list[str] = field(default_factory=list)
    nested_tags: list[str] = field(default_factory=list)

    @property
    def collapsed_text(self) -> str:
        return " ".join("".join(self.text_parts).split())


@dataclass
class _ResultBlock:
    product_id: str | None
    start_order: int
    end_order: int | None = None
    text_parts: list[str] = field(default_factory=list)
    links: list[dict[str, Any]] = field(default_factory=list)

    @property
    def visible_text(self) -> str:
        return " ".join("".join(self.text_parts).split())


class _PageParser(HTMLParser):
    """Standard-library HTML parser for black-box page assertions."""

    def __init__(self, html_body: str) -> None:
        super().__init__(convert_charrefs=True)
        self._html_body = html_body
        self._line_offsets: list[int] = [0]
        for line in html_body.splitlines(keepends=True):
            self._line_offsets.append(self._line_offsets[-1] + len(line))

        self._event_counter = 0
        self._ignored_depth = 0
        self.text_parts: list[str] = []
        self.links: list[dict[str, Any]] = []
        self._current_link: dict[str, Any] | None = None
        self.tags: list[tuple[str, dict[str, str | None]]] = []

        self.result_blocks: list[_ResultBlock] = []
        self._section_stack: list[_ResultBlock | None] = []

        self.notice_elements: list[_NoticeElement] = []
        self._notice_stack: list[_NoticeElement] = []

    def _current_offset(self) -> int:
        line_no, col = self.getpos()
        idx = line_no - 1
        if 0 <= idx < len(self._line_offsets):
            return self._line_offsets[idx] + col
        return len(self._html_body)

    def _next_order(self) -> int:
        self._event_counter += 1
        return self._event_counter

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        order = self._next_order()
        self.tags.append((tag_lower, attr_map))

        for active_notice in self._notice_stack:
            active_notice.nested_tags.append(tag_lower)
            if tag_lower == active_notice.tag:
                active_notice.depth += 1

        if attr_map.get("id") == "coverage-notice":
            start_text = self.get_starttag_text() or ""
            notice = _NoticeElement(
                tag=tag_lower,
                start_order=order,
                start_offset=self._current_offset(),
                start_tag_len=len(start_text),
                inside_result_block=any(b is not None for b in self._section_stack),
            )
            self.notice_elements.append(notice)
            self._notice_stack.append(notice)

        if tag_lower == "section":
            if "data-product-id" in attr_map:
                block = _ResultBlock(
                    product_id=attr_map.get("data-product-id"),
                    start_order=order,
                )
                self.result_blocks.append(block)
                self._section_stack.append(block)
            else:
                self._section_stack.append(None)

        if tag_lower in ("script", "style"):
            self._ignored_depth += 1
            return

        if tag_lower == "a":
            link_obj: dict[str, Any] = {
                "href": attr_map.get("href"),
                "text_parts": [],
            }
            self._current_link = link_obj
            self.links.append(link_obj)
            for block in self._section_stack:
                if block is not None:
                    block.links.append(link_obj)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        order = self._next_order()

        if tag_lower in ("script", "style") and self._ignored_depth > 0:
            self._ignored_depth -= 1
        elif tag_lower == "a":
            self._current_link = None

        if tag_lower == "section" and self._section_stack:
            closed = self._section_stack.pop()
            if closed is not None:
                closed.end_order = order

        if self._notice_stack:
            top = self._notice_stack[-1]
            if tag_lower == top.tag:
                top.depth -= 1
                if top.depth == 0:
                    top.end_order = order
                    top.end_offset = self._current_offset()
                    self._notice_stack.pop()

    def handle_data(self, data: str) -> None:
        if self._ignored_depth > 0:
            return
        self.text_parts.append(data)
        if self._current_link is not None:
            self._current_link["text_parts"].append(data)
        for block in self._section_stack:
            if block is not None:
                block.text_parts.append(data)
        for active_notice in self._notice_stack:
            active_notice.text_parts.append(data)

    def raw_inner_html(self, notice: _NoticeElement) -> str:
        assert notice.end_offset is not None, (
            "Expected <p id='coverage-notice'> to have a closing tag."
        )
        return self._html_body[
            notice.start_offset + notice.start_tag_len : notice.end_offset
        ]

    @property
    def visible_text(self) -> str:
        return " ".join("".join(self.text_parts).split())


def _parse_html(html_body: str) -> _PageParser:
    parser = _PageParser(html_body)
    parser.feed(html_body)
    parser.close()
    return parser


def _extract_value_segment(text: str, label: str) -> str:
    """Return text immediately after `label` up to the next known block label."""
    assert label in text, f"Expected label {label!r} in text."
    after = text.split(label, 1)[1]
    cut = len(after)
    for other in ALL_BLOCK_LABELS:
        if other == label:
            continue
        pos = after.find(other)
        if pos != -1 and pos < cut:
            cut = pos
    return after[:cut].strip()


def _assert_found_page_has_valid_coverage_notice(parsed: _PageParser) -> _NoticeElement:
    """Assert AC-5 coverage notice placement and uniqueness on a found page."""
    assert len(parsed.notice_elements) == 1, (
        f"Expected exactly 1 element with id='coverage-notice', "
        f"found {len(parsed.notice_elements)}."
    )
    notice = parsed.notice_elements[0]
    assert notice.tag == "p", (
        f"Expected element with id='coverage-notice' to be <p>, got <{notice.tag}>."
    )
    assert notice.collapsed_text == COVERAGE_NOTICE_TEXT, (
        f"Coverage notice text mismatch: expected {COVERAGE_NOTICE_TEXT!r}, "
        f"got {notice.collapsed_text!r}."
    )
    assert parsed.visible_text.count(COVERAGE_NOTICE_TEXT) == 1, (
        "Expected coverage notice text to appear exactly once in visible text, "
        f"found {parsed.visible_text.count(COVERAGE_NOTICE_TEXT)} occurrences."
    )
    assert notice.inside_result_block is False, (
        "Element with id='coverage-notice' must not be inside any result block."
    )
    assert len(parsed.result_blocks) >= 1, (
        "Expected at least one <section data-product-id=...> block on a found page."
    )
    first_block = parsed.result_blocks[0]
    assert notice.start_order < first_block.start_order, (
        "Element with id='coverage-notice' must appear before the first "
        "<section data-product-id=...>."
    )
    assert notice.end_order is not None and notice.end_order < first_block.start_order, (
        "Element with id='coverage-notice' must close before the first "
        "<section data-product-id=...> begins."
    )
    return notice


def _find_product_block(parsed: _PageParser, product_id: str) -> _ResultBlock:
    matches = [b for b in parsed.result_blocks if b.product_id == product_id]
    assert len(matches) == 1, (
        f"Expected exactly one <section data-product-id={product_id!r}>, "
        f"found {len(matches)} (blocks: {[b.product_id for b in parsed.result_blocks]!r})."
    )
    return matches[0]


# ---------------------------------------------------------------------------
# Coverage notice in JSON API (AC-1 through AC-4)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("query", ["ELIQUIS", "apixaban"])
def test_AC_1_brand_and_generic_eliquis_return_coverage_notice(
    client: Any, fixed_clock: Any, query: str
) -> None:
    """AC-1: `name=ELIQUIS` and `name=apixaban` each return `found` with
    `coverage_notice` equal to the notice text.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params={"name": query})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/json")

    body = resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == "found"
    assert "coverage_notice" in body
    assert body["coverage_notice"] == COVERAGE_NOTICE_TEXT


def test_AC_2_every_live_brand_and_generic_name_returns_coverage_notice(
    client: Any, fixed_clock: Any
) -> None:
    """AC-2: For every name that the live data file matches by brand or
    generic name, the answer has `coverage_notice` equal to the notice text.
    The test reads the names from the live file (each record's `brand_name`
    and `generic_name`), so it covers later products without change.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    for name in _all_live_search_names():
        resp = client.get("/api/storage", params={"name": name})
        assert resp.status_code == 200, (
            f"Expected HTTP 200 for live name {name!r}, got {resp.status_code}."
        )
        assert resp.headers["content-type"].startswith("application/json")
        body = resp.json()
        _assert_version_labels_present(body)
        assert body["status"] == "found", (
            f"Expected status 'found' for live name {name!r}, got {body['status']!r}."
        )
        assert "coverage_notice" in body
        assert body["coverage_notice"] == COVERAGE_NOTICE_TEXT, (
            f"Expected exact coverage_notice for live name {name!r}."
        )


@pytest.mark.parametrize(
    ("params", "expected_http", "expected_status", "expected_error"),
    [
        pytest.param({"name": "warfarin"}, 200, "not_found", None, id="not_found"),
        pytest.param({}, 400, "invalid_input", "name_required", id="name_absent"),
        pytest.param({"name": ""}, 400, "invalid_input", "name_empty", id="name_empty"),
        pytest.param(
            {"name": "   "}, 400, "invalid_input", "name_empty", id="name_whitespace"
        ),
        pytest.param(
            {"name": "a" * 101},
            400,
            "invalid_input",
            "name_too_long",
            id="name_101_chars",
        ),
    ],
)
def test_AC_3_not_found_and_invalid_input_return_null_coverage_notice(
    client: Any,
    fixed_clock: Any,
    params: dict[str, str],
    expected_http: int,
    expected_status: str,
    expected_error: str | None,
) -> None:
    """AC-3: `coverage_notice` is `null` for:
    - `not_found`: `warfarin`;
    - `invalid_input`: `name` absent, `name=`, and 101 characters.

    In each case the envelope still contains the `coverage_notice` key.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    resp = client.get("/api/storage", params=params)
    assert resp.status_code == expected_http
    assert resp.headers["content-type"].startswith("application/json")
    _assert_no_stack_trace(resp.text)

    body = resp.json()
    _assert_version_labels_present(body)
    assert body["status"] == expected_status
    assert body["error"] == expected_error
    assert body["results"] == []
    assert "coverage_notice" in body, (
        "Envelope must still include the 'coverage_notice' key when null."
    )
    assert body["coverage_notice"] is None


def test_AC_4_coverage_notice_does_not_depend_on_data(
    client: Any, start_app: Any, fixed_clock: Any
) -> None:
    """AC-4: The notice does not depend on data. With `start_app` and the
    Eliquis-only file, `name=ELIQUIS` returns the same `coverage_notice` as
    AC-1.
    """
    eliquis_only = _build_eliquis_only_data()
    eliquis_record = eliquis_only["records"][0]
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    live_resp = client.get("/api/storage", params={"name": "ELIQUIS"})
    assert live_resp.status_code == 200
    live_notice = live_resp.json()["coverage_notice"]
    assert live_notice == COVERAGE_NOTICE_TEXT

    started = start_app(data_text=json.dumps(eliquis_only))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    only_resp = started.client.get("/api/storage", params={"name": "ELIQUIS"})
    assert only_resp.status_code == 200
    only_body = only_resp.json()
    _assert_version_labels_present(only_body)
    assert only_body["status"] == "found"
    assert only_body["coverage_notice"] == live_notice
    assert only_body["coverage_notice"] == COVERAGE_NOTICE_TEXT

    # Page also renders the identical notice text with Eliquis-only data
    page_resp = started.client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    _assert_found_page_has_valid_coverage_notice(_parse_html(page_resp.text))


# ---------------------------------------------------------------------------
# Coverage notice and result blocks on the page (AC-5 through AC-8)
# ---------------------------------------------------------------------------


def test_AC_5_found_page_shows_notice_once_before_and_outside_result_blocks(
    client: Any, fixed_clock: Any
) -> None:
    """AC-5: Page, found (`GET /?name=Eliquis`):
    - the HTML has exactly one element with `id="coverage-notice"`, a `<p>`
      whose text (whitespace collapsed) equals the notice text;
    - the notice text occurs exactly once in the visible text;
    - that element is before the first `<section data-product-id=...>` in
      the HTML and inside none of them.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params={"name": "Eliquis"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    _assert_found_page_has_valid_coverage_notice(parsed)


@pytest.mark.parametrize(
    ("params", "expected_http"),
    [
        pytest.param({"name": "warfarin"}, 200, id="not_found"),
        pytest.param({"name": ""}, 400, id="invalid_empty"),
        pytest.param({"name": "a" * 101}, 400, id="invalid_too_long"),
        pytest.param({}, 200, id="no_name_landing"),
    ],
)
def test_AC_6_not_found_invalid_and_landing_pages_omit_notice_and_blocks(
    client: Any, fixed_clock: Any, params: dict[str, str], expected_http: int
) -> None:
    """AC-6: Page, not found (`GET /?name=warfarin`), invalid (`GET /?name=`),
    and no name (`GET /`): no element with `id="coverage-notice"`, and the
    notice text does not appear.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    resp = client.get("/", params=params)
    assert resp.status_code == expected_http
    assert resp.headers["content-type"].startswith("text/html")
    _assert_no_stack_trace(resp.text)

    parsed = _parse_html(resp.text)
    assert parsed.notice_elements == [], (
        f"Expected no element with id='coverage-notice' for params={params!r}."
    )
    assert 'id="coverage-notice"' not in resp.text
    assert COVERAGE_NOTICE_TEXT not in parsed.visible_text
    assert COVERAGE_NOTICE_TEXT not in resp.text
    # Empty results list must never render a result block
    assert parsed.result_blocks == [], (
        f"Expected no <section data-product-id=...> block for params={params!r}."
    )


def test_AC_7_result_blocks_identified_and_ordered_matching_json(
    client: Any, start_app: Any, fixed_clock: Any
) -> None:
    """AC-7: Result blocks. For `GET /?name=Eliquis`:
    - exactly one `<section>` with a `data-product-id` attribute, whose value
      is `eliquis-tablet`;
    - it contains the brand name, generic name, dosage form,
      `Storage statement:`, `Temperature:`, `Source:` and its link, and
      `Last verified:`.

    With `start_app` and the AC-8 two-record file from
    `docs/specs/eliquis-storage-lookup.md` (`eliquis-tablet` and
    `test-copy-a`), `GET /?name=apixaban` has exactly two such sections, with
    `data-product-id` `eliquis-tablet` then `test-copy-a`, matching the JSON
    `results` order.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    last_verified = _extract_last_verified(eliquis_record)
    fixed_clock.set(effective_from)

    # Single-result page
    resp = client.get("/", params={"name": "Eliquis"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")

    parsed = _parse_html(resp.text)
    assert [b.product_id for b in parsed.result_blocks] == ["eliquis-tablet"]
    block = parsed.result_blocks[0]
    block_text = block.visible_text

    assert eliquis_record["brand_name"] in block_text
    assert eliquis_record["generic_name"] in block_text
    assert eliquis_record["dosage_form"] in block_text
    assert eliquis_record["storage_statement"] in _extract_value_segment(
        block_text, "Storage statement:"
    )
    assert eliquis_record["storage_temperature_range"] in _extract_value_segment(
        block_text, "Temperature:"
    )
    assert eliquis_record["label_version"] in _extract_value_segment(
        block_text, "Source:"
    )
    assert any(
        link["href"] == eliquis_record["label_url"] for link in block.links
    ), "Expected Source link with href=label_url inside the product's <section>."
    assert last_verified in _extract_value_segment(block_text, "Last verified:")

    # Two-record file (input reversed to prove ascending product_id ordering)
    two_record_data, _, _ = _build_ac8_two_record_data(reverse_order=True)
    started = start_app(data_text=json.dumps(two_record_data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    api_resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert api_resp.status_code == 200
    api_body = api_resp.json()
    _assert_version_labels_present(api_body)
    json_order = [r["product_id"] for r in api_body["results"]]
    assert json_order == ["eliquis-tablet", "test-copy-a"]

    page_resp = started.client.get("/", params={"name": "apixaban"})
    assert page_resp.status_code == 200
    two_parsed = _parse_html(page_resp.text)
    _assert_found_page_has_valid_coverage_notice(two_parsed)

    page_order = [b.product_id for b in two_parsed.result_blocks]
    assert page_order == ["eliquis-tablet", "test-copy-a"]
    assert page_order == json_order

    for block in two_parsed.result_blocks:
        text = block.visible_text
        assert eliquis_record["brand_name"] in text
        assert eliquis_record["generic_name"] in text
        assert eliquis_record["dosage_form"] in text
        assert "Storage statement:" in text
        assert "Temperature:" in text
        assert "Source:" in text
        assert "Last verified:" in text
        assert any(link["href"] == eliquis_record["label_url"] for link in block.links)


def test_AC_8_freshness_warning_stays_inside_its_own_product_block(
    start_app: Any, fixed_clock: Any
) -> None:
    """AC-8: The freshness warning is inside its own block. With `start_app`,
    the AC-8 two-record file, and only `test-copy-a`'s `recheck_date` changed
    to the day before the current date: `GET /?name=apixaban` shows
    `Not re-verified since` inside the `test-copy-a` section and not inside
    the `eliquis-tablet` section.
    """
    two_record_data, eliquis_record, test_copy = _build_ac8_two_record_data()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    last_verified = _extract_last_verified(test_copy)
    expected_warning = f"Not re-verified since {last_verified}."

    # Set only test-copy-a's recheck_date to the day before the current date
    test_copy["recheck_date"] = (
        effective_from - datetime.timedelta(days=1)
    ).isoformat()

    started = start_app(data_text=json.dumps(two_record_data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    fixed_clock.set(effective_from)

    # JSON confirms freshness split and that notice is shown regardless of freshness
    api_resp = started.client.get("/api/storage", params={"name": "apixaban"})
    assert api_resp.status_code == 200
    api_body = api_resp.json()
    _assert_version_labels_present(api_body)
    assert api_body["coverage_notice"] == COVERAGE_NOTICE_TEXT
    results_by_id = {r["product_id"]: r for r in api_body["results"]}
    assert results_by_id["eliquis-tablet"]["freshness"]["status"] == "current"
    assert results_by_id["test-copy-a"]["freshness"]["status"] == "not_reverified"
    assert results_by_id["test-copy-a"]["freshness"]["reasons"] == [
        "past_recheck_date"
    ]

    # Page keeps warning strictly inside test-copy-a's block
    page_resp = started.client.get("/", params={"name": "apixaban"})
    assert page_resp.status_code == 200
    parsed = _parse_html(page_resp.text)
    _assert_found_page_has_valid_coverage_notice(parsed)

    eliquis_block = _find_product_block(parsed, "eliquis-tablet")
    copy_block = _find_product_block(parsed, "test-copy-a")

    assert expected_warning in copy_block.visible_text
    assert "Not re-verified since" in copy_block.visible_text
    assert "Not re-verified since" not in eliquis_block.visible_text
    assert parsed.visible_text.count("Not re-verified since") == 1


# ---------------------------------------------------------------------------
# Unchanged contracts and escaping (AC-9 and AC-10)
# ---------------------------------------------------------------------------


def test_AC_9_product_result_and_log_record_unchanged_and_notice_not_logged(
    client: Any, fixed_clock: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-9: Nothing else changes.
    - Each `ProductResult` still has exactly the 15 display keys plus
      `freshness`.
    - The `storage_lookup` log record still has exactly its 7 keys, and the
      notice text appears in no log record.
    - The approved acceptance suites pass, with the test updates listed under
      "Test plan" (made in the same pull request).
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    expected_result_keys = set(DISPLAY_KEYS_15) | {"freshness"}

    # Every ProductResult across all live names has exact 15 display keys + freshness
    for name in _all_live_search_names():
        resp = client.get("/api/storage", params={"name": name})
        assert resp.status_code == 200
        body = resp.json()
        _assert_version_labels_present(body)
        assert body["status"] == "found"
        for item in body["results"]:
            assert set(item.keys()) == expected_result_keys, (
                f"ProductResult keys changed for {item.get('product_id')!r}: "
                f"{sorted(item.keys())!r}."
            )
            assert "coverage_notice" not in item

    # Every storage_lookup log record has exact 7 keys, and notice never logged
    requests_to_log = (
        ("api", "/api/storage", {"name": "ELIQUIS"}, "found"),
        ("page", "/", {"name": "Eliquis"}, "found"),
        ("api", "/api/storage", {"name": "warfarin"}, "not_found"),
        ("page", "/", {"name": "warfarin"}, "not_found"),
        ("api", "/api/storage", {"name": ""}, "invalid_input"),
        ("page", "/", {"name": ""}, "invalid_input"),
    )
    for expected_route, path, params, expected_outcome in requests_to_log:
        with caplog.at_level(logging.DEBUG):
            caplog.clear()
            client.get(path, params=params)

        lookup_records = [
            r for r in caplog.records if r.name == "storage_lookup"
        ]
        assert len(lookup_records) == 1, (
            f"Expected 1 storage_lookup log for {path} {params!r}, "
            f"found {len(lookup_records)}."
        )
        assert lookup_records[0].levelno == logging.INFO
        payload = json.loads(lookup_records[0].getMessage())
        assert set(payload.keys()) == EXPECTED_LOG_KEYS, (
            f"storage_lookup log keys changed: {sorted(payload.keys())!r}."
        )
        assert payload["event"] == "storage_lookup"
        assert payload["route"] == expected_route
        assert payload["outcome"] == expected_outcome
        assert "coverage_notice" not in payload

        for rec in caplog.records:
            msg = rec.getMessage()
            assert COVERAGE_NOTICE_TEXT not in msg
            assert "Only the products shown here" not in msg


def test_AC_10_notice_and_page_values_are_escaped_without_raw_markup(
    client: Any, start_app: Any, fixed_clock: Any
) -> None:
    """AC-10: The notice is escaped like every other value. The page HTML
    contains no unescaped `<` or `>` from it (the text has none), and no
    template marks it safe.
    """
    eliquis_only = _build_eliquis_only_data()
    eliquis_record = eliquis_only["records"][0]
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    # Confirm notice element on live found page has no raw '<', '>', or nested tags
    live_page = client.get("/", params={"name": "Eliquis"})
    assert live_page.status_code == 200
    parsed = _parse_html(live_page.text)
    notice = _assert_found_page_has_valid_coverage_notice(parsed)
    assert notice.nested_tags == [], (
        f"Unexpected nested tags inside #coverage-notice: {notice.nested_tags!r}."
    )
    raw_inner = parsed.raw_inner_html(notice)
    assert "<" not in raw_inner and ">" not in raw_inner, (
        f"Unexpected '<' or '>' inside #coverage-notice HTML: {raw_inner!r}."
    )

    # Verify autoescaping stays active on the found page template (no |safe)
    xss_probe = "<script>alert(1)</script>"
    escaped_probe = "&lt;script&gt;alert(1)&lt;/script&gt;"
    eliquis_record["storage_statement"] = (
        f"{eliquis_record['storage_statement']} {xss_probe}"
    )

    started = start_app(data_text=json.dumps(eliquis_only))
    assert started.started is True
    assert started.client is not None

    found_page = started.client.get("/", params={"name": "Eliquis"})
    assert found_page.status_code == 200
    assert xss_probe not in found_page.text
    assert escaped_probe in found_page.text

    found_parsed = _parse_html(found_page.text)
    assert not any(tag == "script" for tag, _ in found_parsed.tags)
    found_notice = _assert_found_page_has_valid_coverage_notice(found_parsed)
    assert found_notice.nested_tags == []

    # Verify malicious search input is escaped safely and shows no notice/blocks
    mal_page = client.get("/", params={"name": xss_probe})
    assert mal_page.status_code == 200
    assert xss_probe not in mal_page.text
    assert escaped_probe in mal_page.text
    mal_parsed = _parse_html(mal_page.text)
    assert mal_parsed.notice_elements == []
    assert mal_parsed.result_blocks == []


# ---------------------------------------------------------------------------
# Verification expectations (VE-1 through VE-3)
# ---------------------------------------------------------------------------


def test_VE_1_every_found_brand_and_generic_answer_carries_notice(
    client: Any, fixed_clock: Any
) -> None:
    """VE-1: The must-fix is met for brand and generic searches: every found
    answer, JSON and page, carries the notice (AC-1, AC-2, AC-5).
    """
    eliquis_record = _load_eliquis_record()
    effective_from, recheck_date = _assert_date_preconditions(eliquis_record)

    # Check on current date and when stale (notice shown whatever freshness)
    for target_date in (effective_from, recheck_date + datetime.timedelta(days=1)):
        fixed_clock.set(target_date)
        for name in _all_live_search_names():
            api_resp = client.get("/api/storage", params={"name": name})
            assert api_resp.status_code == 200
            body = api_resp.json()
            _assert_version_labels_present(body)
            assert body["status"] == "found"
            assert body["coverage_notice"] == COVERAGE_NOTICE_TEXT

            page_resp = client.get("/", params={"name": name})
            assert page_resp.status_code == 200
            parsed = _parse_html(page_resp.text)
            _assert_found_page_has_valid_coverage_notice(parsed)
            assert [b.product_id for b in parsed.result_blocks] == [
                r["product_id"] for r in body["results"]
            ]

    # Public / no PHI safety check: invalid or malicious inputs rejected safely
    fixed_clock.set(effective_from)
    for bad_input in ("<script>alert(1)</script>", '"><img src=x onerror=alert(1)>'):
        api_bad = client.get("/api/storage", params={"name": bad_input})
        assert api_bad.status_code == 200
        assert api_bad.json()["status"] == "not_found"
        assert api_bad.json()["coverage_notice"] is None
        _assert_no_stack_trace(api_bad.text)

        page_bad = client.get("/", params={"name": bad_input})
        assert page_bad.status_code == 200
        assert bad_input not in page_bad.text
        _assert_no_stack_trace(page_bad.text)
        bad_parsed = _parse_html(page_bad.text)
        assert bad_parsed.notice_elements == []
        assert bad_parsed.result_blocks == []


def test_VE_2_adding_a_second_ozempic_product_keeps_pen_result_and_block_isolated(
    start_app: Any, fixed_clock: Any
) -> None:
    """VE-2: Adding a product does not break another product's tests: the pen's
    amended tests check only the pen's result and block (Test plan).
    """
    data = _load_approved_data()
    records_by_id = {r["product_id"]: r for r in data["records"]}
    assert "eliquis-tablet" in records_by_id
    assert "ozempic-pen" in records_by_id

    eliquis_record = records_by_id["eliquis-tablet"]
    pen_record = records_by_id["ozempic-pen"]
    pen_effective_from, _ = _assert_date_preconditions(pen_record)
    _assert_date_preconditions(eliquis_record)

    # Preconditions for demonstrating block isolation on a shared page
    assert eliquis_record["storage_excursion"] is not None, (
        "Precondition: eliquis-tablet must have a non-null storage_excursion."
    )
    assert pen_record["storage_excursion"] is None, (
        "Precondition: ozempic-pen must have null storage_excursion."
    )

    # Structurally add a second product matching OZEMPIC / semaglutide with
    # non-null Excursions and no after-first-use fields (no clinical values invented)
    second_product = copy.deepcopy(eliquis_record)
    second_product["product_id"] = "test-copy-z"
    second_product["brand_name"] = pen_record["brand_name"]
    second_product["generic_name"] = pen_record["generic_name"]
    data["records"].append(second_product)

    started = start_app(data_text=json.dumps(data))
    assert started.started is True
    assert started.client is not None
    assert started.error_code is None

    fixed_clock.set(pen_effective_from)

    for query in (pen_record["brand_name"], pen_record["generic_name"]):
        api_resp = started.client.get("/api/storage", params={"name": query})
        assert api_resp.status_code == 200
        body = api_resp.json()
        _assert_version_labels_present(body)
        assert body["status"] == "found"
        assert body["coverage_notice"] == COVERAGE_NOTICE_TEXT

        ids = [r["product_id"] for r in body["results"]]
        assert "ozempic-pen" in ids
        assert "test-copy-z" in ids
        assert ids == sorted(ids)

        pen_result = next(r for r in body["results"] if r["product_id"] == "ozempic-pen")
        copy_result = next(r for r in body["results"] if r["product_id"] == "test-copy-z")
        assert pen_result["storage_excursion"] is None
        assert copy_result["storage_excursion"] == second_product["storage_excursion"]
        assert pen_result["after_first_use_statement"] == pen_record["after_first_use_statement"]
        assert copy_result["after_first_use_statement"] is None

    page_resp = started.client.get("/", params={"name": pen_record["brand_name"]})
    assert page_resp.status_code == 200
    parsed = _parse_html(page_resp.text)
    _assert_found_page_has_valid_coverage_notice(parsed)

    pen_block = _find_product_block(parsed, "ozempic-pen")
    copy_block = _find_product_block(parsed, "test-copy-z")

    # Excursions appears in test-copy-z's block but never leaks into ozempic-pen's block
    assert "Excursions:" in copy_block.visible_text
    assert "Excursions:" not in pen_block.visible_text

    # After-first-use labels appear in ozempic-pen's block and not in test-copy-z's block
    for label in NEW_PAGE_LABELS:
        assert label in pen_block.visible_text
        assert label not in copy_block.visible_text


def test_VE_3_eliquis_unchanged_apart_from_coverage_notice_and_block_attribute(
    client: Any, fixed_clock: Any
) -> None:
    """VE-3: Eliquis is unchanged apart from the envelope key and the notice
    line: the full Eliquis suite passes unmodified.
    """
    eliquis_record = _load_eliquis_record()
    effective_from, _ = _assert_date_preconditions(eliquis_record)
    fixed_clock.set(effective_from)

    # Verify the notice text itself cannot interfere with any existing page label check
    assert ":" not in COVERAGE_NOTICE_TEXT
    for label in ALL_BLOCK_LABELS:
        assert label not in COVERAGE_NOTICE_TEXT
    assert "Not re-verified since" not in COVERAGE_NOTICE_TEXT

    for query in ("ELIQUIS", "apixaban"):
        resp = client.get("/api/storage", params={"name": query})
        assert resp.status_code == 200
        body = resp.json()
        _assert_version_labels_present(body)
        assert body["status"] == "found"
        assert body["coverage_notice"] == COVERAGE_NOTICE_TEXT
        assert [r["product_id"] for r in body["results"]] == ["eliquis-tablet"]
        product = body["results"][0]
        assert set(product.keys()) == set(DISPLAY_KEYS_15) | {"freshness"}
        for key in ELIQUIS_DISPLAY_KEYS:
            assert product[key] == eliquis_record[key]
        for key in OPTIONAL_AFTER_FIRST_USE_KEYS:
            assert product[key] is None
        assert product["freshness"]["status"] == "current"

    page_resp = client.get("/", params={"name": "Eliquis"})
    assert page_resp.status_code == 200
    parsed = _parse_html(page_resp.text)
    _assert_found_page_has_valid_coverage_notice(parsed)

    block = _find_product_block(parsed, "eliquis-tablet")
    block_text = block.visible_text
    assert eliquis_record["storage_statement"] in _extract_value_segment(
        block_text, "Storage statement:"
    )
    assert eliquis_record["storage_temperature_range"] in _extract_value_segment(
        block_text, "Temperature:"
    )
    assert eliquis_record["storage_excursion"] in _extract_value_segment(
        block_text, "Excursions:"
    )
    for null_label in ("Freezing:", "Light:", "Moisture:") + NEW_PAGE_LABELS:
        assert null_label not in block_text
    assert "Not re-verified since" not in block_text
