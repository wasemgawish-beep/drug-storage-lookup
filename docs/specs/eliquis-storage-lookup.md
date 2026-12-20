# Spec: Eliquis storage lookup (tracer bullet)
- Status: Draft
- Track: New app
- Data classification: Public / no PHI (confirmed by the Founder 2026-12-20)
- Risk level: 1 — Low: a reference lookup that shows public FDA label storage statements, with no PHI and no patient-specific calculation or recommendation (confirmed by the Founder 2026-12-20).
  (charter Section 4a; Architect proposes, Founder confirms)

## Objective
A user (the Founder) types a brand or generic name and sees how the unopened
product must be stored, copied from its FDA label, with the source and the
app's version labels under the answer. This spec covers one product, **ELIQUIS
(apixaban) tablet, film coated**. It is the tracer bullet for the CORE
process trial (`docs/PROJECT_BRIEF.md`). The app is small on purpose. What is
being tested is whether every gate and check works end to end.

## Decision context
- **Architecture (ADR-0001):** one FastAPI app with one server-rendered page
  (Jinja2, autoescaping always on) and one JSON endpoint. There is no
  database, no separate frontend, no AI, and no external calls at runtime.
- **Approval and dates (ADR-0002):** the app reads clinical values,
  approval status, and freshness dates only from
  `docs/clinical/data/storage.json`. The approval status and dates are
  copied there from `docs/clinical/DATA_DICTIONARY.md`. At start-up the app
  reads the dictionary **only to compare** it with that copy, and it refuses
  to start on any difference. The Founder decided this on 2026-12-20.
- **The answer is always a list of products.** Even with one product in the
  data, the lookup returns `results: [...]`, and each item carries its brand
  name, generic name, and dosage form.
  - The brief's hardest case is that "Ozempic" and "semaglutide" will each
    match two products (pen and tablets) with different storage.
  - Because the list contract exists from the start, adding those products
    later is a **data change** (new records in `storage.json`, plus new
    product entries in the data dictionary), **not a contract change**.
    Their spec will add golden-set rows, not new endpoints or fields.
- **Values are copied, never interpreted.**
  - Every storage component (temperature range, excursion, freeze, light,
    moisture) is a word-for-word excerpt of the label's storage statement.
  - The app never parses temperatures or converts units.
  - A start-up check confirms each excerpt appears inside the statement.
    This catches a typo between two copies of the same label text.
- **Fail closed at start-up, not per request.** The app's data is small and
  loaded once. If anything can't be trusted, the app refuses to start with
  a clear error. That covers:
  - the data file;
  - the dictionary comparison;
  - an entry's approval;
  - a version label.

  It never runs half-working. With one local user, a loud start-up failure
  is quicker to notice than per-request errors, and it leaves no path that
  serves a partial answer.
- **Stale values: warn, never withhold** (per the brief).

## User stories
- As the Founder, I want to type "Eliquis" or "apixaban" and see the
  label's storage requirements for the unopened tablets, so that I can test
  the CORE process on a real clinical value.
- As the Founder, I want every answer to show its FDA label link and
  version, and the app's code and clinical-data versions, so that I can
  trace any answer back to its source and to the exact build.
- As the Founder, I want a clear "Not re-verified since [date]" warning when
  a value is past its re-check date or outside its effective dates, so that
  a stale value is never shown as current.
- As the Founder, I want a plain "not found" message for any other name, so
  that a near-miss never shows the wrong product's storage.

## Acceptance criteria

Definitions used below:
- **The record**: the record in `docs/clinical/data/storage.json` whose
  `product_id` is `eliquis-tablet`. Tests read its values from the file and
  never copy them into test code.
- **The product entry**: the row in `docs/clinical/DATA_DICTIONARY.md` whose
  Field / rule is `eliquis-tablet`. The record's copied fields equal this
  row:
  - `entry_status` equals its Status;
  - `entry_verification` equals its Verification;
  - `effective_from` and `effective_until` equal its effective dates;
  - `recheck_date` equals the last `YYYY-MM-DD` date in its Re-check cell.
- **The 12 display keys**: `product_id`, `brand_name`, `generic_name`,
  `dosage_form`, `storage_statement`, `storage_temperature_range`,
  `storage_excursion`, `do_not_freeze`, `protect_from_light`,
  `protect_from_moisture`, `label_url`, `label_version`.
- **The 5 approval keys**: `entry_status`, `entry_verification`,
  `effective_from`, `effective_until`, `recheck_date`.
- **The 17 data keys**: the 12 display keys plus the 5 approval keys.
- **Current date**: set `fixed_clock` to the record's `effective_from`.
- Unless an AC says otherwise:
  - requests go to `GET /api/storage` through `client`;
  - `fixed_clock` is set to the current date.
- **Date preconditions.** All freshness and current-date criteria (the
  current-date definition, AC-11, AC-12, AC-13) rely on two conditions:
  - the record's `effective_until` is `open`;
  - its `recheck_date` is at least 2 days after its `effective_from`.

  Both are true for the approved data. Tests check both preconditions
  first. If either fails, the test fails with a message naming the broken
  precondition, rather than picking other dates.

**Matching**

- AC-1: Given the current date, when `name=ELIQUIS`, then:
  - HTTP 200;
  - `status` is `"found"`;
  - `results` holds exactly one product;
  - `results[0].product_id` is `"eliquis-tablet"`;
  - each of the 12 display keys in `results[0]` equals the record's value
    exactly (JSON `null` stays `null`);
  - none of the 5 approval keys appears in `results[0]` at the top level.
    They appear only through `freshness`.
- AC-2: Given the current date, when `name=apixaban` (the generic name),
  then the response is identical to AC-1's except for `query`. Brand and
  generic names find the same product.
- AC-3: Case and surrounding whitespace are ignored.
  - Each of these inputs gives the AC-1 result (`found`, one product,
    `eliquis-tablet`):
    - `Eliquis`, `eLiQuIs`, `APIXABAN`;
    - `"   eliquis   "`, `"\tapixaban\n"`;
    - `"\u00a0ELIQUIS\u00a0"` (non-breaking spaces).
  - "Whitespace" means any character for which Python's `str.isspace()` is
    true. Only leading and trailing whitespace is removed.
  - Comparison uses Python `str.casefold()` on both sides.
  - `query` in the response equals the input with leading and trailing
    whitespace removed, case unchanged (for example `"eliquis"` for
    `"   eliquis   "`).
- AC-4: Only the full name matches.
  - Each of these inputs returns:
    - HTTP 200;
    - `status` `"not_found"`;
    - `results` `[]`;
    - `message` exactly `"No storage information found for this name."`.
  - Inputs: `eliq`, `Eliquiss`, `apixiban`, `Eliquis 5 mg`,
    `apixaban tablets`, `Eli quis`, `ELIQUIS apixaban`.
  - Whitespace inside the name is significant and is never collapsed.
- AC-5: A name not in the data returns the AC-4 `not_found` response. Each
  of these inputs:
  - `warfarin`, `Ozempic`, `semaglutide`;
  - `ELIQUIS SPRINKLE` (same label, but not in this app's data);
  - `<script>alert(1)</script>`.
- AC-6: There is no accent or Unicode folding. `Éliquis` and `ＥＬＩＱＵＩＳ`
  (full-width letters) each return the AC-4 `not_found` response.
- AC-7: Invalid input is rejected safely. Each case returns:
  - HTTP 400;
  - `status` `"invalid_input"`;
  - `results` `[]`;
  - `query` `null`;
  - the given `error`:
    - `name` parameter absent → `"name_required"`;
    - `name=` (empty) → `"name_empty"`;
    - `name="   "` and `name="\t\n"` → `"name_empty"`;
    - a name of 101 characters after trimming (for example `"a"` × 101)
      → `"name_too_long"`;
    - a name of 1,000 characters → `"name_too_long"`.

  The boundary: a name of exactly 100 characters after trimming (`"a"` ×
  100) is accepted and returns HTTP 200 `not_found`. Length is counted in
  Unicode code points (Python `len`) after trimming. No error body contains
  the text `Traceback` or `File "`.
- AC-8: The results list holds every matching product, each once, ordered
  by `product_id` ascending.
  - Test setup, using `start_app`:
    - a data file holding the record plus an exact copy of it whose
      `product_id` is `test-copy-a`;
    - a dictionary holding an exact copy of the `eliquis-tablet` row with
      its Field / rule changed to `test-copy-a`.
  - Then `name=apixaban` returns `found` with exactly two results:
    - their `product_id`s are `["eliquis-tablet", "test-copy-a"]`, in that
      order;
    - each has its own `brand_name`, `generic_name`, and `dosage_form`.
  - This test copies the real record. It invents no new clinical value.

**What each answer shows**

- AC-9: The answer shows only unopened-product storage, exactly as the
  data file holds it.
  - In AC-1's response, `storage_statement`, `storage_temperature_range`,
    `storage_excursion`, `do_not_freeze`, `protect_from_light`, and
    `protect_from_moisture` equal the record's values (strings or `null`).
  - On the page (`GET /?name=Eliquis`, current date), the result shows:
    - the brand name, generic name, and dosage form;
    - the full storage statement after the label `Storage statement:`;
    - the temperature range after `Temperature:`;
    - and, only when its value is not `null`, each of these labels with
      its value: `Excursions:`, `Freezing:`, `Light:`, `Moisture:`.
  - When a value is `null`, its label does not appear anywhere in the
    result.
- AC-10: Every answer shows its source.
  - JSON: `results[0].label_url` and `results[0].label_version` equal the
    record's values.
  - Page: the result contains a link (`<a>` element) whose `href` equals
    `label_url`, and the text of `label_version`, under the label
    `Source:`.

**Freshness ("not re-verified" warning: warn, never withhold)**

- AC-11: On the current date, `results[0].freshness` is:
  - `status` `"current"`;
  - `reasons` `[]`;
  - `warning` `null`;
  - `last_verified` the date in the record's `entry_verification`
    (`Approved by Founder YYYY-MM-DD`);
  - `recheck_due` the record's `recheck_date`;
  - `effective_from` and `effective_until` the record's values
    (`effective_until` is the string `"open"`).

  The page shows no text `Not re-verified since`.
- AC-12: Re-check date passed. With `fixed_clock` set to the record's
  `recheck_date` plus 1 day:
  - `freshness.status` is `"not_reverified"`;
  - `reasons` is `["past_recheck_date"]`;
  - `warning` is exactly `"Not re-verified since <last_verified>."` (the
    date from AC-11);
  - all 12 display keys are still returned with the record's values (not
    withheld);
  - the page shows the same warning text inside that product's result.

  Boundary: with the clock set **on** `recheck_date`, `status` is
  `"current"`.
- AC-13: Outside the effective dates, and combined reasons.
  - **Before the start date.** With `fixed_clock` set to `effective_from`
    minus 1 day:
    - `freshness.status` is `"not_reverified"`;
    - `reasons` is `["before_effective_from"]`;
    - `warning` is the AC-12 text;
    - all 12 display keys are still returned.
  - **After the end date.** Setup: use `start_app` with Effective until
    changed from `open` to the record's own `effective_from` date (call it
    D). Change it in both places: the record's `effective_until` and the
    product entry's Effective until in the dictionary. Nothing else
    changes.
    - Clock D → `status` `"current"`, `reasons` `[]`.
    - Clock D + 1 day → `status` `"not_reverified"`, `reasons` exactly
      `["after_effective_until"]`. By the date preconditions, D + 1 day is
      on or before `recheck_date`, so `past_recheck_date` does not apply.
  - **Combined reasons**, with the same modified files (Effective until =
    D): clock set to `recheck_date` plus 1 day → `reasons` is exactly
    `["after_effective_until", "past_recheck_date"]`, in that order.

  The fixed order of reasons is: `before_effective_from`,
  `after_effective_until`, `past_recheck_date`.

**Not found and the page**

- AC-14: The page and its not-found message.
  - `GET /` with no `name` parameter returns HTTP 200 with
    `Content-Type: text/html`. The page holds a search form:
    - a `<form>` with `method="get"` and `action="/"`;
    - containing an `<input>` with `name="name"`.

    It shows no results and no not-found message.
  - `GET /?name=warfarin` returns HTTP 200, and the page contains the text
    `No storage information found for "warfarin".`
- AC-15: The page never reflects raw HTML.
  - For `name=<script>alert(1)</script>`:
    - the response body does not contain `<script>alert(1)</script>`;
    - it does contain `&lt;script&gt;alert(1)&lt;/script&gt;`.
  - For `name="><img src=x onerror=alert(1)>`, the body does not contain
    `<img src=x onerror=alert(1)>`.
  - Invalid input on the page:
    - `GET /?name=` (empty) returns HTTP 400 with
      `Enter a brand or generic name.`;
    - 101 characters returns HTTP 400 with
      `Name is too long (maximum 100 characters).`;
    - neither contains `Traceback`.

**Traceability**

- AC-16: Version labels on every answer.
  - With `start_app(code_version="abc1234", clinical_data_version="def5678")`,
    every `/api/storage` response (found, not found, invalid input) has
    `code_version` `"abc1234"` and `clinical_data_version` `"def5678"`.
  - With `client`, both fields are present and non-empty on every
    `/api/storage` response.
  - The found page and the not-found page each show both values, after the
    labels `Code version:` and `Clinical-data version:`.
- AC-17: One log entry per lookup, with versions and without the search
  term.
  - Each `GET /api/storage` request, and each `GET /` request that has a
    `name` parameter, writes exactly one log record:
    - logger named `storage_lookup`, level INFO;
    - the message is a JSON object with these keys:
      - `event`: always `"storage_lookup"`;
      - `route`: `"api"` or `"page"`;
      - `outcome`: `"found"`, `"not_found"`, or `"invalid_input"`;
      - `product_ids`: a list of strings;
      - `not_reverified_product_ids`: a list of strings;
      - `code_version`;
      - `clinical_data_version`.
  - `outcome`, `product_ids`, and both version values match the response.
  - The search term is **never** logged. After a request with
    `name=zz-unique-term-7Q`, that string appears in no log record.
  - `GET /` without `name` writes no `storage_lookup` record.

**Never serve what isn't approved or traceable (start-up)**

- AC-18: The app refuses to start, and serves nothing, when its clinical
  files or version labels can't be trusted.
  - Each case uses `start_app` and expects `started` `False`, `client`
    `None`, and the given `error_code`.
  - The app runs its checks in the order below. The **first** failing group
    decides the code. A test that edits approval therefore edits both files
    the same way, so the comparison passes and the approval check is the
    one that fails.

  1. **Version labels**:
     - `code_version` missing, empty, or malformed → `version_label_missing`;
     - `clinical_data_version` missing, empty, or malformed →
       `version_label_missing`.
  2. **Data file**:
     - data file absent → `data_file_missing`;
     - each of these → `data_file_invalid`:
       - the file is not valid JSON;
       - the top level is not an object with exactly the keys
         `field_entries` and `records`, with at least one record;
       - a record is missing one of the 17 data keys, or has any other key;
       - a required text field (`product_id`, `brand_name`,
         `generic_name`, `dosage_form`, `storage_statement`,
         `storage_temperature_range`, `label_url`, `label_version`) is
         empty, not a string, or has leading or trailing whitespace;
       - a nullable field (`storage_excursion`, `do_not_freeze`,
         `protect_from_light`, `protect_from_moisture`) is neither a
         non-empty string nor `null`;
       - a non-null storage component does not appear exactly inside that
         record's `storage_statement` (for example
         `storage_temperature_range` with `X` appended);
       - `label_url` does not start with `https://`;
       - two records share a `product_id`;
       - an approval key is malformed:
         - `entry_status` not one of `Draft`, `Approved`, `Expired`,
           `Replaced`;
         - `entry_verification` neither `UNVERIFIED` nor
           `Approved by Founder YYYY-MM-DD`;
         - `effective_from` or `recheck_date` not a `YYYY-MM-DD` date;
         - `effective_until` neither such a date nor `open`;
         - `effective_until` before `effective_from`;
       - `field_entries` is missing one of the 17 data keys, has any other
         key, or has a value other than `{"status": ..., "verification": ...}`
         with values in the same formats as `entry_status` and
         `entry_verification`.
  3. **Dictionary**:
     - dictionary file absent → `dictionary_missing`;
     - no table with the 9 template columns → `dictionary_invalid`.
  4. **Comparison** (copy vs. dictionary), each → `dictionary_mismatch`:
     - the dictionary has no row whose Field / rule equals a record's
       `product_id`;
     - any of the record's 5 approval keys differs from its product entry
       (for example, the product entry's Status changed to `Expired` in
       the dictionary only, or its re-check date changed in the data file
       only);
     - the product entry's Re-check cell has no date;
     - the dictionary has no row for one of the 17 data keys;
     - a `field_entries` status or verification differs from that field
       entry's row.
  5. **Approval**, each → `entry_not_approved`:
     - a record's `entry_status` is not `Approved`;
     - a record's `entry_verification` is not
       `Approved by Founder YYYY-MM-DD`;
     - any `field_entries` value is not `Approved` with
       `Approved by Founder YYYY-MM-DD` (for example, `storage_excursion`
       set to `Expired` in both files).

  With the unmodified approved files and both labels set, `started` is
  `True`.

## Interface contract

### Routes
Both routes are `GET` only. The app loads its files once at start-up and
does not reload them while running; to pick up a data change, restart the
app.

**`GET /api/storage?name=<text>`**: the deterministic route for tests.
`Content-Type: application/json`. Every response has this envelope:

```json
{
  "query": "string | null",
  "status": "found | not_found | invalid_input",
  "results": [ProductResult],
  "message": "string | null",
  "error": "name_required | name_empty | name_too_long | null",
  "code_version": "string",
  "clinical_data_version": "string"
}
```

| Case | HTTP | status | results | message | error | query |
|---|---|---|---|---|---|---|
| Match | 200 | `found` | 1 or more | `null` | `null` | trimmed input |
| No match | 200 | `not_found` | `[]` | `"No storage information found for this name."` | `null` | trimmed input |
| `name` absent | 400 | `invalid_input` | `[]` | `"Enter a brand or generic name."` | `name_required` | `null` |
| Empty or whitespace only | 400 | `invalid_input` | `[]` | `"Enter a brand or generic name."` | `name_empty` | `null` |
| Over 100 characters after trimming | 400 | `invalid_input` | `[]` | `"Name is too long (maximum 100 characters)."` | `name_too_long` | `null` |

`ProductResult` holds the 12 display keys, copied unchanged from the record,
plus `freshness`, which is computed from the record's 5 approval keys:

```json
{
  "product_id": "string",
  "brand_name": "string",
  "generic_name": "string",
  "dosage_form": "string",
  "storage_statement": "string",
  "storage_temperature_range": "string",
  "storage_excursion": "string | null",
  "do_not_freeze": "string | null",
  "protect_from_light": "string | null",
  "protect_from_moisture": "string | null",
  "label_url": "string",
  "label_version": "string",
  "freshness": {
    "status": "current | not_reverified",
    "reasons": ["before_effective_from | after_effective_until | past_recheck_date"],
    "warning": "Not re-verified since YYYY-MM-DD. | null",
    "last_verified": "YYYY-MM-DD (date from entry_verification)",
    "recheck_due": "YYYY-MM-DD (recheck_date)",
    "effective_from": "YYYY-MM-DD",
    "effective_until": "YYYY-MM-DD | open"
  }
}
```

Matching rule:
1. Remove leading and trailing whitespace (`str.isspace()`).
2. Validate the result (AC-7).
3. Compare `casefold()` of the result with `casefold()` of each record's
   `brand_name` and `generic_name`.

A record is returned once, even if both names match. Results are ordered by
`product_id` ascending.

Freshness rule (dates from the record; "today" from the clock):
- `before_effective_from` when today < `effective_from`;
- `after_effective_until` when `effective_until` is a date and today >
  `effective_until`;
- `past_recheck_date` when today > `recheck_date`.

Any reason makes the status `not_reverified`. These boundaries match
`scripts/validate_clinical_data.py`: a date equal to today is not past.

**`GET /`** and **`GET /?name=<text>`**: the page. `Content-Type:
text/html; charset=utf-8`. The page uses the same matching, validation, and
freshness rules, and the same HTTP status codes, as `/api/storage`.
- The page always shows the search form described in AC-14.
- Found: one result block per product, containing the items in AC-9 and
  AC-10, the warning from AC-12 when it applies, and `Last verified:
  <last_verified>`.
- Not found: `No storage information found for "<escaped trimmed input>".`
- Invalid: the `message` text from the table above.
- Every page that answers a `name` shows `Code version:` and
  `Clinical-data version:` with their values.
- The page is rendered with **Jinja2, autoescaping always on**. No value
  derived from user input or data is ever marked safe (no `|safe`, no
  `Markup`).

Any other error: HTTP 500 with a generic message and no stack trace or file
paths.

### Entry point and start-up
- App factory: `backend.main.create_app`. Its exact signature is the
  Engineer's choice. It must let the test fixtures supply:
  - the data file path;
  - the dictionary path;
  - the two version labels;
  - the source of "today".
- Production defaults:
  - data file: `docs/clinical/data/storage.json`;
  - dictionary: `docs/clinical/DATA_DICTIONARY.md`;
  - both resolved relative to the repository root;
  - version labels from the environment variables `APP_CODE_VERSION` and
    `APP_CLINICAL_DATA_VERSION`;
  - today = the system's local date.
- Version label format: 1–64 characters from `A–Z a–z 0–9 . _ -`.
- **Start-up failure** means `create_app` raises an error carrying one of
  the AC-18 error codes, chosen by the AC-18 check order. The app serves no
  request. The error code and a plain message are logged at ERROR on
  `storage_lookup`. They are never shown to a user.
- On successful start, the app logs once at INFO on `storage_lookup`:
  both version labels and the number of records loaded.
- **The dictionary is used only for the comparison** (ADR-0002). Nothing the
  app shows, and no approval or freshness decision, comes from the
  dictionary.
- Dictionary parsing follows the same rules as
  `scripts/validate_clinical_data.py`:
  - the table is the lines starting with `|`;
  - cells split on `|`;
  - 9 columns in template order;
  - the separator row and `[placeholder]` rows are skipped;
  - Field / rule names are matched case-insensitively after trimming.
- **Comparison rules:**
  - Status, Verification, and Effective until are compared as text after
    trimming. Status is compared case-insensitively; Effective until
    treats `open` case-insensitively.
  - Effective from is compared as a date.
  - `recheck_date` is compared with the last `YYYY-MM-DD` in the Re-check
    cell.
- The comparison logic lives in `backend/clinical/`, so the Engineer's CI
  test (below) and the start-up check use the same code.

### Test fixtures
The Test Author may use only these:
- `client`: a test client for the app started from the real approved files
  (`docs/clinical/data/storage.json`, `docs/clinical/DATA_DICTIONARY.md`),
  with both version labels set to fixed, non-empty test values and "today"
  taken from `fixed_clock`.
  - It starts only once the entries are Approved, which happens at spec
    approval.
  - **No database.** This app has none (ADR-0001), so `database_url` is not
    part of this contract.
- `fixed_clock`: controls the app's "today" for `client` and `start_app`.
  `fixed_clock.set(date: datetime.date)` changes it, and takes effect for
  the next request. Tests that depend on the date must call `set` first and
  must not rely on the default.
- `start_app`: a callable used to test start-up behavior and modified files.
  Signature:
  `start_app(*, data_text: str | None = None, data_file_present: bool = True,
  dictionary_text: str | None = None, dictionary_file_present: bool = True,
  code_version: str | None = <fixed test value>, clinical_data_version: str
  | None = <fixed test value>)`.
  - `None` for `data_text` or `dictionary_text` means "the real approved
    file's contents."
  - `None` for a version label means "missing."
  - It writes the files to a temporary folder and starts the app from
    them, using `fixed_clock`.
  - It returns an object with `started: bool`, `client` (a test client, or
    `None` if start-up failed), and `error_code: str | None` (one of the
    AC-18 codes).
  - Tests build `data_text` and `dictionary_text` by reading the real
    approved files and changing them. Changes are structural (remove a
    key, change a Status in one or both files, corrupt the JSON, copy a
    record). They never write a new clinical value.
- `caplog`: pytest's built-in log capture, for AC-17. Logger name:
  `storage_lookup`.
- No fake external services: the app calls none.

### Version fields
- `code_version`: the code version, meaning the commit the app was built
  from.
- `clinical_data_version`: the clinical-data version, meaning the commit of
  the last change to `docs/clinical/data/` (charter Section 6). Approval
  changes now edit `storage.json`, so they move this version (ADR-0002).

Every `/api/storage` response, every page that answers a `name`, and every
`storage_lookup` log record carries both.

### Approved data files
`docs/clinical/data/storage.json` is the only data file. Every key named
below is a Field / rule in the data dictionary.

```json
{
  "field_entries": {
    "<each of the 17 data keys>": { "status": "Draft | Approved | Expired | Replaced",
                                    "verification": "UNVERIFIED | Approved by Founder YYYY-MM-DD" }
  },
  "records": [ { "<the 17 data keys>": "..." } ]
}
```

For this spec, `records` holds only `eliquis-tablet`. Any change to an
entry's Status, Verification, or dates edits `DATA_DICTIONARY.md` and
`storage.json` in the same `[spec]` commit.

### Code layout (matches `docs/SECURITY.md` sensitive zones)
- `backend/main.py`: `create_app`, start-up, and version labels.
- `backend/clinical/`: loading and checking the data file, the dictionary
  comparison, the approval check, matching, and freshness.
- `backend/web/`: the page and the JSON route, including the Jinja2
  templates.

## Clinical content
Data dictionary entries used. They are **Draft / UNVERIFIED** in both the
dictionary and the `storage.json` copy until the Founder approves the spec.
The Founder checked the storage values against DailyMed version 39 (Revised
8/2026), Section 16, on 2026-12-20.

| Entry | Kind | Value for eliquis-tablet (from the label) |
|---|---|---|
| eliquis-tablet | Product entry | Label: DailyMed SET ID e9481622-7cc6-418a-acb6-c5450daae9b0, SPL version 39, effective 2026-08-17, "Revised: 8/2026"; effective from 2026-08-17, until open; re-check every 90 days, next 2027-03-20 |
| product_id | Field | `eliquis-tablet` |
| brand_name | Field | `ELIQUIS` |
| generic_name | Field | `apixaban` |
| dosage_form | Field | `tablet, film coated` |
| storage_statement | Field | `Store ELIQUIS and ELIQUIS SPRINKLE at 20°C to 25°C (68°F to 77°F); excursions permitted between 15°C to 30°C (59°F to 86°F) [see USP Controlled Room Temperature].` |
| storage_temperature_range | Field | `20°C to 25°C (68°F to 77°F)` |
| storage_excursion | Field | `excursions permitted between 15°C to 30°C (59°F to 86°F)` |
| do_not_freeze | Field | `null` (label's Section 16 is silent) |
| protect_from_light | Field | `null` (label's Section 16 is silent) |
| protect_from_moisture | Field | `null` (label's Section 16 is silent) |
| label_url | Field | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=e9481622-7cc6-418a-acb6-c5450daae9b0` |
| label_version | Field | `DailyMed SPL version 39 (effective 2026-08-17); label Revised: 8/2026` |
| entry_status | Field (copy) | `Draft` (becomes `Approved` at spec approval, in both files) |
| entry_verification | Field (copy) | `UNVERIFIED` (becomes `Approved by Founder YYYY-MM-DD`) |
| effective_from | Field (copy) | `2026-08-17` |
| effective_until | Field (copy) | `open` |
| recheck_date | Field (copy) | `2027-03-20` |

The verbatim label quote and the Architect's notes are under "Source notes"
in `DATA_DICTIONARY.md`.

**When a value is past its re-check date or outside its effective dates:**
the app shows a "Not re-verified since [date]" warning next to that
product, and still shows the values (AC-12, AC-13).
- `[date]` is the Founder's approval date, from `entry_verification`.
- Values whose copied approval is not Approved are never served; the app
  does not start (AC-18).

## Applicable skills
- `clinical-schema-integrity`: applies.
  - The data file is a schema. Its rules must be enforced when the app
    loads it, not only described in the dictionary:
    - required keys, types, and nullability;
    - the excerpt-inside-statement rule;
    - unique `product_id`;
    - the https link;
    - approval-key formats;
    - copy-matches-dictionary.
  - Input rules (length, empty) are enforced at the API, not only on the
    page.
- `clinical-testing-strategy`: applies. New core logic and two endpoints.
  Unit tests for matching, freshness boundaries, the comparison, and every
  start-up failure; CI must run them.
- `clinical-state-machines`: not applicable. The app reads approval status
  but never changes it. Status changes happen only through spec pull
  requests.
- `clinical-access-control`: not applicable. No patient-level or
  organization-level data, no roles; single local user (see
  `docs/SECURITY.md`).
- `clinical-concurrency`: not applicable. No real-world side effects;
  read-only.
- `clinical-dependency-resilience`: not applicable. No external calls at
  runtime.
- `clinical-interop-standards`: not applicable. No FHIR, NCPDP, or X12.
- `clinical-hipaa-safeguards`: not applicable. No PHI (Founder's answer,
  2026-12-20).

## Constraints and non-negotiables in play
- **Clinical values only from approved data files.** No drug name, storage
  value, label link, approval status, or date in code, and no approval
  decision taken from the dictionary. AC-18, VE-2, and VE-6 enforce this.
- **Dependencies (Founder-approved 2026-12-20):**
  - add Jinja2, with autoescaping always on;
  - remove `sqlalchemy` and `alembic`.

  Both changes go in the code pull request. Check Jinja2 for known
  high-severity vulnerabilities before adding it.
- **What a clinician sees / how confident the system is:** the approval
  check, the comparison, and the freshness warning decide what is shown and
  with what confidence. Any change to them is an escalation.
- **Match check in CI (Founder's requirement):** the code pull request
  includes a unit test, outside `tests/acceptance/`, that:
  - runs the app's comparison against the real `storage.json` and
    `DATA_DICTIONARY.md`;
  - fails on any difference;
  - **does not** require approval, so it passes while entries are Draft as
    long as the two files agree.

  It runs in the unit-test step of the automatic checks on every pull
  request once `backend/` exists, spec pull requests included.
- **`tests/conftest.py` changes:**
  - `client` must stop depending on `database_url`;
  - `fixed_clock` must become settable and connected to the app;
  - `start_app` is new.

  Each change must be explained in the code pull request.
- **Deterministic boundary:** no AI anywhere; nothing generated at runtime.

## Verification expectation
- VE-1: An unapproved entry is never served. Covered by the approval group
  in AC-18. In addition, at least one test shows that after an approval
  failure, no request can return a storage value (`client` is `None`).
- VE-2: Values come from the data file, not from code. With `start_app`,
  replace the record's `storage_temperature_range` with another exact
  excerpt of its own `storage_statement` (for example `20°C to 25°C`).
  `name=ELIQUIS` must then return that new excerpt.
- VE-3: The page never reflects raw markup (AC-15). No error response
  contains a stack trace (AC-7, AC-15).
- VE-4: Answers are traceable. The version labels equal the values supplied
  at start-up, in the response and in the log entry (AC-16, AC-17).
- VE-5: No free text from the user reaches the logs (AC-17).
- VE-6: Approval and freshness come from the data file, and drift is
  caught.
  - With `start_app`, change only the dictionary's product-entry Status
    from `Approved` to `Expired` → `dictionary_mismatch`.
  - Change only the record's `recheck_date` to another date → also
    `dictionary_mismatch`.
  - Change the record's `recheck_date` and the dictionary's Re-check date
    together, to the day before the current date → the app starts, and
    `freshness.reasons` is `["past_recheck_date"]`.

## Scope boundary
- In scope:
  - exact full-name lookup by brand or generic name;
  - unopened-product storage for ELIQUIS (apixaban) tablet, film coated,
    from label Section 16;
  - source link and version;
  - the freshness warning;
  - the not-found message;
  - version labels in answers and logs;
  - start-up checks, including the copy-vs-dictionary comparison;
  - the page and the JSON route.
- Out of scope (from the brief):
  - storage after opening or in use, storage after mixing, travel guidance,
    and what to do after a temperature excursion;
  - any other drugs, including Rybelsus;
  - partial-name, misspelling, or fuzzy search;
  - login, user accounts, a database, or a screen for editing data;
  - any use by anyone other than the Founder, and any deployment beyond
    what the Founder runs for the trial;
  - any AI.
- Out of scope (this spec):
  - the two Ozempic (semaglutide) products — the injection pen and the
    tablets;
  - the other ELIQUIS products on the same label (30-day starter pack,
    tablets for oral suspension, ELIQUIS SPRINKLE). The Founder decided
    2026-12-20: film-coated tablet only;
  - strengths and NDCs;
  - Medication Guide and Instructions for Use storage wording;
  - repeated `name` parameters in one request (behavior unspecified, not
    tested);
  - reloading data without restarting;
  - generating the approval copy automatically.
- Deferred:
  - Ozempic injection pen and Ozempic tablets: a later spec, as a data
    change plus golden-set rows (GS-013 becomes `found`).
  - Deployment and rollback: charter Section 11, Founder.

## Regulatory checklist
- **SaMD: not a device function.** Founder's answer (Wasem Gawish, PharmD,
  2026-12-20), accepting the Architect's proposal.
  - Based on FDA's *Clinical Decision Support Software* final guidance
    (docket FDA-2017-D-6569):
    - issued January 6, 2026 and re-issued January 29, 2026;
    - FDA's page shows "content current as of 01/29/2026";
    - no newer version was found on 2026-12-20.
  - The app shows general, non-patient-specific storage statements from
    public FDA labeling, with the source. It takes no patient data and
    gives no patient-specific recommendation.
- **PHI / BAA: not applicable.** Founder's answer (Wasem Gawish, PharmD,
  2026-12-20). No patient data; the search term is not logged or stored.
- **Information blocking: not applicable.** Founder's answer (Wasem Gawish,
  PharmD, 2026-12-20).
  - No electronic health information is held.
  - Stale values are shown with a warning, not withheld.
  - Unapproved public reference data is not served.

Recorded in `docs/regulatory/eliquis-storage-lookup.md`.

## Review focus
For Codex, on the spec pull request and later the code pull request:
1. **Approval gate holes:** any path that serves a record whose copied
   approval isn't Approved. That includes an approval or freshness
   decision read from the dictionary instead of the data file, or a check
   skipped for some records.
2. **Comparison holes:**
   - a lenient comparison (case, whitespace, date-format differences
     treated as equal beyond what the comparison rules allow);
   - a field entry or approval key left out of the comparison;
   - the CI test not using the same comparison code as start-up.
3. **XSS:** autoescaping must be on for every template. Check for `|safe`,
   `Markup`, or string-built HTML.
4. **Freshness boundaries:** off-by-one at the re-check, effective-from, and
   effective-until dates; the system clock used directly instead of the
   injected clock.
5. **Hard-coded clinical content:** any drug name, storage text, label link,
   status, or date in `backend/` or unit tests that isn't read from the
   data file.
6. **Version labels:** never defaulted to a placeholder such as "unknown"
   or "dev"; missing means start-up fails.
7. **Logging:** the search term never logged; no stack traces in
   responses.
8. **`tests/conftest.py`:** fixtures faithful to this contract. `start_app`
   must really start the app from the given files, not stub the checks.
9. **Spec gaps:** anything in this spec a test couldn't be written from.

## Open questions for the Founder
Decisions made on 2026-12-20 are recorded in the sections above (regulatory
answers, Jinja2, dependency removal, the approval copy with a match check,
risk level, data classification, re-check cadence, product scope). Still
open:

- Q10 (spec gate): **Field-entry approvals are copied too.** The top-level
  `field_entries` object copies each field entry's Status and Verification,
  so the app can require them Approved without reading the dictionary.
  - The validator checks only record keys, so it doesn't check this object.
    The app's comparison does.
  - *Proposed: keep it.* The alternative is to require approval of product
    entries only, which would let an Expired field definition go unnoticed
    by the app.
- Q11 (spec gate): **The app still opens `DATA_DICTIONARY.md`**, but only to
  compare it with the copy. Confirm this matches your intent for "the app
  must not read DATA_DICTIONARY.md": no displayed value, approval decision,
  or date comes from it.

**`[rules]` items for the Founder (not blocking this spec):**
- Extend `scripts/validate_clinical_data.py` with the copy-vs-dictionary
  comparison (ADR-0002), so drift is caught in pull requests with no app
  code and in the weekly run. Until then, the Engineer's CI test covers it
  once `backend/` exists. For this spec pull request, the Architect checked
  the two files by hand.
- Add "squash and rebase merging off (merge commits only)" to the charter
  Section 12 setup checklist (Codex finding 1).
