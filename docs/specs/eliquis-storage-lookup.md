# Spec: Eliquis storage lookup (tracer bullet)
- Status: Draft
- Track: New app
- Data classification: Public / no PHI
- Risk level: 1 — Low: a reference lookup that shows public FDA label storage statements, with no PHI and no patient-specific calculation or recommendation.
  (charter Section 4a; Architect proposes, Founder confirms)

## Objective
A user (the Founder) types a brand or generic name and sees how the unopened
product must be stored, copied from its FDA label, with the source and the
app's version labels under the answer. This spec covers one product, **ELIQUIS
(apixaban) tablet, film coated**. It is the tracer bullet for the CORE
process trial (`docs/PROJECT_BRIEF.md`). The app is small on purpose. What is
being tested is whether every gate and check works end to end.

## Decision context
- Architecture: **ADR-0001** (`docs/adr/0001-fastapi-single-server-rendered-page.md`).
  One FastAPI app with one server-rendered page and one JSON endpoint. No
  database, no separate frontend, no AI, no external calls at runtime.
- **The answer is always a list of products.** Even with one product in the
  data, the lookup returns `results: [...]`, and each item carries its brand
  name, generic name, and dosage form. The brief's hardest case is that
  "Ozempic" and "semaglutide" will each match two products (pen and tablets)
  with different storage. Because the list contract exists from the start,
  adding those products later is a **data change** (new records in
  `storage.json` plus new product entries in the data dictionary), **not a
  contract change**. Their spec will add golden-set rows, not new
  endpoints or fields.
- **Clinical values come only from `docs/clinical/data/storage.json`.**
  Approval and freshness come only from `docs/clinical/DATA_DICTIONARY.md`.
  - Alternatives considered:
    - (a) copy Status and dates into the data file: two copies that can
      disagree, and the validator would not notice;
    - (b) a build step that merges the two: extra machinery for a 3-product
      app.
  - Reading the dictionary directly keeps one source of truth, and the
    weekly freshness check reads the same rows. This is a **recommendation
    awaiting the Founder** (Open question Q4), because the Engineer's rules
    name only `docs/clinical/data/` as the place the app reads.
- **Values are copied, never interpreted.** Every storage component
  (temperature range, excursion, freeze, light, moisture) is a verbatim
  excerpt of the label's storage statement. The app never parses
  temperatures or converts units. A start-up check confirms each excerpt
  appears inside the statement. This catches a typo between two copies of
  the same label text.
- **Fail closed at start-up rather than per request.** The app's data is
  small and loaded once. If anything is wrong with the data file, the
  dictionary, an entry's approval, or a version label, the app refuses to
  start with a clear error. It never starts in a half-working state that
  could show an unapproved or untraceable value. With one local user, a
  loud start-up failure is quicker to notice and fix than per-request
  errors, and it leaves no code path that serves a partial answer.
- **Stale values: warn, never withhold** (per the brief). The data is public
  labeling and a warning keeps the user informed.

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
- **The record**: the record in `docs/clinical/data/storage.json` with
  `product_id` `eliquis-tablet`. Tests read its values from the file. They
  never copy them into test code.
- **The product entry**: the row in `docs/clinical/DATA_DICTIONARY.md` whose
  Field / rule is `eliquis-tablet`. Its Effective from, Effective until, and
  Re-check dates are read from the file. The re-check date is the last
  `YYYY-MM-DD` date in the Re-check cell.
- **Current date**: set `fixed_clock` to the product entry's Effective from
  date. This date is inside the effective dates and before the re-check
  date.
- **The 12 data keys**: `product_id`, `brand_name`, `generic_name`,
  `dosage_form`, `storage_statement`, `storage_temperature_range`,
  `storage_excursion`, `do_not_freeze`, `protect_from_light`,
  `protect_from_moisture`, `label_url`, `label_version`.
- Unless an AC says otherwise, requests go to `GET /api/storage` through
  `client`, with `fixed_clock` set to the current date.

**Matching**

- AC-1: Given the current date, when `name=ELIQUIS`, then: HTTP 200;
  `status` is `"found"`; `results` holds exactly one product;
  `results[0].product_id` is `"eliquis-tablet"`; and each of the 12 data
  keys in `results[0]` equals the record's value exactly. JSON `null` stays
  `null`.
- AC-2: Given the current date, when `name=apixaban` (the generic name),
  then the response is identical to AC-1's except for `query`. Brand and
  generic names find the same product.
- AC-3: Case and surrounding whitespace are ignored. Each of these inputs
  gives the AC-1 result (`found`, one product, `eliquis-tablet`): `Eliquis`,
  `eLiQuIs`, `APIXABAN`, `"   eliquis   "`, `"\tapixaban\n"`, and
  `"\u00a0ELIQUIS\u00a0"` (non-breaking spaces). "Whitespace" means any
  character for which Python's `str.isspace()` is true. Only leading and
  trailing whitespace is removed. Comparison uses Python `str.casefold()`
  on both sides. `query` in the response equals the input with leading and
  trailing whitespace removed, case unchanged (for example `"eliquis"` for
  `"   eliquis   "`).
- AC-4: Only the full name matches. Each of these inputs returns HTTP 200,
  `status` `"not_found"`, `results` `[]`, and `message` exactly
  `"No storage information found for this name."`: `eliq`, `Eliquiss`,
  `apixiban`, `Eliquis 5 mg`, `apixaban tablets`, `Eli quis`, `ELIQUIS
  apixaban`. Whitespace inside the name is significant and is never
  collapsed.
- AC-5: A name not in the data returns the AC-4 `not_found` response. Each
  of these inputs: `warfarin`, `Ozempic`, `semaglutide`, `ELIQUIS SPRINKLE`
  (same label, but not in this app's data), and `<script>alert(1)</script>`.
- AC-6: There is no accent or Unicode folding. `Éliquis` and `ＥＬＩＱＵＩＳ`
  (full-width letters) each return the AC-4 `not_found` response.
- AC-7: Invalid input is rejected safely. Each returns HTTP 400,
  `status` `"invalid_input"`, `results` `[]`, `query` `null`, and the
  given `error`:
  - `name` parameter absent → `"name_required"`;
  - `name=` (empty) → `"name_empty"`;
  - `name="   "` and `name="\t\n"` → `"name_empty"`;
  - a name of 101 characters after trimming (for example `"a"` × 101) →
    `"name_too_long"`;
  - a name of 1,000 characters → `"name_too_long"`.

  The boundary: a name of exactly 100 characters after trimming (`"a"` ×
  100) is accepted and returns HTTP 200 `not_found`. Length is counted in
  Unicode code points (Python `len`) after trimming. No error body contains
  the text `Traceback` or `File "`.
- AC-8: The results list holds every matching product, each once, ordered
  by `product_id` ascending.
  - Test: use `start_app` with a data file holding the record plus an
    exact copy whose `product_id` is `test-copy-a`, and a dictionary holding
    an exact copy of the `eliquis-tablet` row with its Field / rule changed
    to `test-copy-a`.
  - Then `name=apixaban` returns `found` with exactly two results whose
    `product_id`s are `["eliquis-tablet", "test-copy-a"]` in that order.
    Each has its own `brand_name`, `generic_name`, and `dosage_form`.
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
    result. (For the record, read the file to see which ones are null.)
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
  - `last_verified` the date in the product entry's Verification cell
    (`Approved by Founder YYYY-MM-DD`);
  - `recheck_due` the product entry's re-check date;
  - `effective_from` and `effective_until` the product entry's values
    (`effective_until` is the string `"open"` when the dictionary says
    open).

  The page shows no text `Not re-verified since`.
- AC-12: Re-check date passed. With `fixed_clock` set to the re-check date
  plus 1 day:
  - `freshness.status` is `"not_reverified"`;
  - `reasons` is `["past_recheck_date"]`;
  - `warning` is exactly `"Not re-verified since <last_verified>."` (the
    date from AC-11);
  - all 12 data keys are still returned with the record's values (not
    withheld);
  - the page shows the same warning text inside that product's result.

  Boundary: with the clock set **on** the re-check date, `status` is
  `"current"`.
- AC-13: Outside the effective dates.
  - Clock set to Effective from minus 1 day: `status` `"not_reverified"`,
    `reasons` `["before_effective_from"]`, the same warning text as AC-12,
    and values still returned.
  - Using `start_app` with a dictionary whose product-entry Effective until
    is changed from `open` to a date D after Effective from:
    - clock D + 1 day → `reasons` `["after_effective_until"]`;
    - clock D → `"current"`.
  - When more than one reason applies, `reasons` lists them in this fixed
    order: `before_effective_from`, `after_effective_until`,
    `past_recheck_date`.

**Not found and the page**

- AC-14: `GET /` with no `name` parameter returns HTTP 200 with
  `Content-Type: text/html`. The page holds a search form: a `<form>` with
  `method="get"` and `action="/"`, containing an `<input>` with
  `name="name"`. It shows no results and no not-found message.
  `GET /?name=warfarin` returns HTTP 200 and the page contains the text
  `No storage information found for "warfarin".`
- AC-15: The page never reflects raw HTML. The input is shown escaped, and
  the page source contains the escaped form.
  - For `name=<script>alert(1)</script>`:
    - the response body does not contain `<script>alert(1)</script>`;
    - it does contain `&lt;script&gt;alert(1)&lt;/script&gt;`.
  - For `name="><img src=x onerror=alert(1)>`:
    - the body does not contain `<img src=x onerror=alert(1)>`.
  - For invalid input on the page:
    - `GET /?name=` (empty) returns HTTP 400, with the page containing
      `Enter a brand or generic name.`;
    - 101 characters returns HTTP 400 with
      `Name is too long (maximum 100 characters).`;
    - neither contains `Traceback`.

**Traceability**

- AC-16: Version labels on every answer.
  - Use `start_app(code_version="abc1234", clinical_data_version="def5678")`.
    Every `/api/storage` response (found, not found, invalid input) has
    `code_version` `"abc1234"` and `clinical_data_version` `"def5678"`.
  - With `client`, both fields are present and non-empty on every
    `/api/storage` response.
  - The found page and the not-found page each show both values, after the
    labels `Code version:` and `Clinical-data version:`.
- AC-17: One log entry per lookup, with versions and without the search
  term.
  - Each `GET /api/storage` request, and each `GET /` request that has a
    `name` parameter, writes exactly one log record. It goes to the logger
    named `storage_lookup`, at level INFO, and its message is a JSON object
    with the keys:
    - `event` — always `"storage_lookup"`;
    - `route` — `"api"` or `"page"`;
    - `outcome` — `"found"`, `"not_found"`, or `"invalid_input"`;
    - `product_ids` — list of strings;
    - `not_reverified_product_ids` — list of strings;
    - `code_version`;
    - `clinical_data_version`.
  - `outcome`, `product_ids`, and both version values match the response.
  - The search term is **never** logged. After a request with
    `name=zz-unique-term-7Q`, that string appears in no log record.
  - `GET /` without `name` writes no `storage_lookup` record.

**Never serve what isn't approved or traceable (start-up)**

- AC-18: The app refuses to start, and serves nothing, when its clinical
  files or version labels can't be trusted. Each case uses `start_app` and
  expects `started` `False`, `client` `None`, and the given `error_code`:
  - data file absent → `data_file_missing`;
  - data file is not valid JSON → `data_file_invalid`;
  - not `{"records": [...]}` with at least one record → `data_file_invalid`;
  - a record missing one of the 12 data keys → `data_file_invalid`;
  - a record with a key not among the 12 data keys → `data_file_invalid`;
  - a required text field (`product_id`, `brand_name`, `generic_name`,
    `dosage_form`, `storage_statement`, `storage_temperature_range`,
    `label_url`, `label_version`) that is empty, not a string, or has
    leading or trailing whitespace → `data_file_invalid`;
  - a nullable field (`storage_excursion`, `do_not_freeze`,
    `protect_from_light`, `protect_from_moisture`) that is neither a
    non-empty string nor `null` → `data_file_invalid`;
  - a non-null storage component that does not appear exactly inside that
    record's `storage_statement` (for example
    `storage_temperature_range` with `X` appended) → `data_file_invalid`;
  - `label_url` not starting with `https://` → `data_file_invalid`;
  - two records with the same `product_id` → `data_file_invalid`;
  - dictionary file absent → `dictionary_missing`;
  - dictionary has no table with the 9 template columns →
    `dictionary_invalid`;
  - the product entry is missing from the dictionary →
    `entry_not_approved`;
  - the product entry's Status is `Draft`, `Expired`, or `Replaced` →
    `entry_not_approved`;
  - the product entry's Status is `Approved` but its Verification is not
    `Approved by Founder YYYY-MM-DD` → `entry_not_approved`;
  - any field entry for one of the 12 data keys is missing or not Approved
    (for example `storage_excursion` set to `Expired`) →
    `entry_not_approved`;
  - the product entry has no re-check date (a product entry may not say
    "not needed") → `dictionary_invalid`;
  - `code_version` missing or empty → `version_label_missing`;
  - `clinical_data_version` missing or empty → `version_label_missing`.

  With the unmodified approved files and both labels set, `started` is
  `True`.

## Interface contract

### Routes
Both routes are `GET` only. The app loads its files once at start-up and
does not reload them while running; to pick up a data change, restart the
app.

**`GET /api/storage?name=<text>`**: the deterministic route for tests.
`Content-Type: application/json`.

Every response has this envelope:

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

`ProductResult` holds the 12 data keys, copied unchanged from the record, plus
`freshness`:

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
    "last_verified": "YYYY-MM-DD",
    "recheck_due": "YYYY-MM-DD",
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

Freshness rule (dates from the product entry; "today" from the clock):
- `before_effective_from` when today < Effective from;
- `after_effective_until` when Effective until is a date and today >
  Effective until;
- `past_recheck_date` when today > re-check date.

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
- Every value written into the HTML is HTML-escaped. That includes the
  input and every data value.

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
  Anything else counts as missing (`version_label_missing`).
- **Start-up failure** (AC-18) means `create_app` raises an error carrying
  one of the error codes listed in AC-18. The app serves no request. The
  error code and a plain message are logged at ERROR on `storage_lookup`.
  They are never shown to a user.
- On successful start, the app logs once at INFO on `storage_lookup`:
  both version labels and the number of records loaded.
- Dictionary parsing follows the same rules as
  `scripts/validate_clinical_data.py`:
  - the table is the lines starting with `|`;
  - cells split on `|`;
  - 9 columns in template order;
  - the separator row and `[placeholder]` rows are skipped;
  - Field / rule names are matched case-insensitively after trimming.
- A record may be served only when both of these are true:
  - its product entry (Field / rule equal to its `product_id`) has Status
    `Approved` and Verification `Approved by Founder YYYY-MM-DD`;
  - the field entry for each of the 12 data keys does too.
  
  Otherwise, start-up fails.

### Test fixtures
The Test Author may use only these:
- `client`: a test client for the app started from the real approved files
  (`docs/clinical/data/storage.json`, `docs/clinical/DATA_DICTIONARY.md`),
  with both version labels set to fixed, non-empty test values and "today"
  taken from `fixed_clock`. **No database.** This app has none (ADR-0001), so
  `database_url` is not part of this contract.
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
    key, change a Status, corrupt the JSON, copy a record). They never
    write a new clinical value.
- `caplog`: pytest's built-in log capture, for AC-17. Logger name:
  `storage_lookup`.
- No fake external services: the app calls none.

### Version fields
- `code_version`: the code version, meaning the commit the app was built
  from.
- `clinical_data_version`: the clinical-data version, meaning the commit of
  the last change to `docs/clinical/data/` (charter Section 6). See Open
  question Q5 on including the dictionary.

Every `/api/storage` response, every page that answers a `name`, and every
`storage_lookup` log record carries both.

### Approved data files
- `docs/clinical/data/storage.json`: `{"records": [ ... ]}`, one object per
  product, each with exactly the 12 data keys (each one a Field / rule in
  the data dictionary). For this spec it holds only `eliquis-tablet`.
- The app also reads `docs/clinical/DATA_DICTIONARY.md`, for approval
  status and dates only (pending Q4). It is not a data file and holds no
  values the app displays, except the dates shown in `freshness`.

### Code layout (matches `docs/SECURITY.md` sensitive zones)
- `backend/main.py`: `create_app`, start-up, and version labels.
- `backend/clinical/`: loading and checking the data file and dictionary,
  approval checks, matching, and freshness.
- `backend/web/`: the page and the JSON route, including any templates.

## Clinical content
Data dictionary entries used (all **Draft / UNVERIFIED** until the Founder
approves them at Gate 2):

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

The verbatim label quote and the Architect's notes are under "Source notes"
in `DATA_DICTIONARY.md`.

When a value is past its re-check date or outside its effective dates:
**show a "Not re-verified since [date]" warning** next to that product, and
still show the values (AC-12, AC-13). `[date]` is the Founder's approval
date from the product entry's Verification cell. Values whose entry is not
Approved (Draft, Expired, Replaced, or missing) are never served: the app
does not start (AC-18).

## Applicable skills
- `clinical-schema-integrity`: applies. The data file is a schema whose rules
  (required keys, types, nullability, the excerpt-inside-statement rule,
  unique `product_id`, https link) must be enforced when the app loads it,
  not only described in the dictionary. Input rules (length, empty) are
  enforced at the API, not only on the page.
- `clinical-testing-strategy`: applies. New core logic and two endpoints.
  Unit tests for matching, freshness boundaries, and every start-up
  failure; CI must run them.
- `clinical-state-machines`: not applicable. The app reads the dictionary's
  Status but never changes it. Status changes happen only through spec pull
  requests.
- `clinical-access-control`: not applicable. No patient-level or
  organization-level data, no roles; single local user (see `docs/SECURITY.md`).
- `clinical-concurrency`: not applicable. No real-world side effects; read-only.
- `clinical-dependency-resilience`: not applicable. No external calls at
  runtime. DailyMed is consulted only by people, offline.
- `clinical-interop-standards`: not applicable. No FHIR, NCPDP, or X12.
- `clinical-hipaa-safeguards`: not applicable. No PHI (pending the Founder's
  answer below).

## Constraints and non-negotiables in play
- **Clinical values only from approved data files.** No drug name, storage
  value, or label link in code. AC-18 and VE-2 enforce this.
- **New dependency:** Jinja2, if the Founder approves it (Q2). Until then,
  the Engineer must not add it.
- **What a clinician sees / how confident the system is:** the approval check
  and the freshness warning decide what is shown and with what confidence.
  Any change to them is an escalation.
- **`tests/conftest.py` changes:** `client` must stop depending on
  `database_url`. `fixed_clock` must become settable and wired into the app.
  `start_app` is new. Each change must be explained in the code pull
  request.
- **Unused dependencies** (`sqlalchemy`, `alembic`): removal needs the
  Founder's approval (Q3).
- **Deterministic boundary:** no AI anywhere; nothing generated at runtime.

## Verification expectation
- VE-1: An entry that is not Approved is never served. Covered by the
  approval cases in AC-18. In addition, at least one test shows that after
  one approval-related failure, no request can return a storage value
  (`client` is `None`).
- VE-2: Values come from the data file, not from code. With `start_app`,
  replace the record's `storage_temperature_range` with another exact
  excerpt of its own `storage_statement` (for example `20°C to 25°C`).
  `name=ELIQUIS` must then return that new excerpt.
- VE-3: The page never reflects raw markup (AC-15). No error response
  contains a stack trace (AC-7, AC-15).
- VE-4: Answers are traceable. The version labels equal the values supplied
  at start-up, in the response and in the log entry (AC-16, AC-17).
- VE-5: No free text from the user reaches the logs (AC-17).

## Scope boundary
- In scope:
  - exact full-name lookup by brand or generic name;
  - unopened-product storage for ELIQUIS (apixaban) tablet, film coated,
    from label Section 16;
  - source link and version;
  - the freshness warning;
  - the not-found message;
  - version labels in answers and logs;
  - start-up checks;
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
    tablets for oral suspension, ELIQUIS SPRINKLE);
  - strengths and NDCs;
  - Medication Guide and Instructions for Use storage wording;
  - repeated `name` parameters in one request (behavior unspecified, not
    tested);
  - reloading data without restarting.
- Deferred:
  - Ozempic injection pen and Ozempic tablets: a later spec, as a data
    change plus golden-set rows (GS-013 becomes `found`).
  - Deployment and rollback: charter Section 11, Founder.

## Regulatory checklist
- **SaMD:** *Proposed answer: not a device function. Awaiting the Founder's
  answer.*
  - Checked against FDA's *Clinical Decision Support Software* final
    guidance (docket FDA-2017-D-6569):
    - issued January 6, 2026 and re-issued January 29, 2026;
    - FDA's guidance page shows "content current as of 01/29/2026";
    - on 2026-12-20, the page and a web search showed no newer version or
      draft revision. Web search coverage can miss very recent changes.
  - The feature shows general, non-patient-specific storage statements
    copied from public FDA labeling, with the source. It takes no patient
    data and gives no patient-specific recommendation. A pharmacist can
    check every value against the cited label.
  - On that reading it is a reference display, not software whose output
    drives a clinical decision on its own.
  - Not "yes" or "unsure," and no patient-specific recommendation, so the
    compliance team is not required at risk level 1. The Founder's answer
    is enough.
- **PHI / BAA:** *Proposed answer: not applicable. Awaiting the Founder's
  answer.*
  - No patient data of any kind is collected, stored, or processed.
  - The one free-text input (the search term) is not logged and not
    stored (AC-17). This removes the risk of a mistyped patient name
    being kept.
- **Information blocking:** *Proposed answer: not applicable. Awaiting the
  Founder's answer.*
  - The app holds no patient information (no electronic health
    information).
  - A value past its re-check date is shown with a warning, not withheld.
  - Values not yet approved are not served at all. That is the approval
    gate on public reference data, not withholding of a patient's
    information.

Recorded in `docs/regulatory/eliquis-storage-lookup.md`.

## Review focus
For Codex, on the spec pull request and later the code pull request:
1. **Approval gate holes:** any path that serves a value whose product or
   field entry isn't Approved. That includes a lenient dictionary parser,
   case or whitespace differences in Field names, and an approval check
   done once but skipped for some records.
2. **XSS:** every value written to HTML is escaped. That includes the
   echoed search term and every data value. Check for `|safe`, `Markup`,
   or string-built HTML.
3. **Freshness boundaries:** off-by-one at the re-check, effective-from, and
   effective-until dates; the system clock used directly instead of the
   injected clock.
4. **Hard-coded clinical content:** any drug name, storage text, or label
   link in `backend/` or unit tests that isn't read from the data file.
5. **Version labels:** never defaulted to a placeholder such as "unknown"
   or "dev"; missing means start-up fails.
6. **Logging:** the search term never logged; no stack traces in
   responses.
7. **`tests/conftest.py`:** fixtures faithful to this contract. `start_app`
   must really start the app from the given files, not stub the checks.
8. **Spec gaps:** anything in this spec a test couldn't be written from.

## Open questions for the Founder
The feature is blocked until each **blocking** question is answered.

**Blocking (needed before spec approval):**
- Q1: **Regulatory answers.** Confirm or change the three proposed answers
  above (SaMD: not a device function, per the January 2026 CDS guidance;
  PHI/BAA: not applicable; information blocking: not applicable).
- Q2: **Templating dependency (ADR-0001).** Add Jinja2, with autoescaping
  on and no "safe" marking of any user or data value? *Proposed: yes.* The
  alternative is no new dependency: HTML built in Python with explicit
  `html.escape` on every value.
- Q3: **Unused dependencies.** Remove `sqlalchemy` and `alembic` from
  `requirements.txt` in the code pull request? *Proposed: yes.* (They are
  unused, but still scanned and installed.)
- Q4: **The app reads approval status and dates from
  `DATA_DICTIONARY.md`.** The Engineer's rules name only
  `docs/clinical/data/` as the place the app reads. *Proposed: allow it,
  for approval status and dates only, never for displayed clinical values.*
  The alternative is copying Status and dates into the data file, which
  creates two copies that can disagree.
- Q5: **Clinical-data version definition.** Approval and expiry live in the
  dictionary, outside `docs/clinical/data/`. So an approval-only change
  would not change `clinical_data_version`. *Proposed:* define it as the
  last commit touching `docs/clinical/data/` **or**
  `docs/clinical/DATA_DICTIONARY.md`, by a `[rules]` change to charter
  Section 6. If you'd rather not change the charter, the spec keeps the
  current definition and the gap is recorded as known.
- Q6: **Risk level 1 and data classification Public / no PHI.** Confirm.
- Q7: **Gate 2: clinical content.** Verify each value in "Clinical content"
  against the label, especially the exact characters flagged in the
  dictionary's source notes. Verify each golden-set row, or tell the
  Architect what to change. The Architect then records the approvals.

**Not blocking (answer any time before Gate 3):**
- Q8: **Re-check cadence.** 90 days (next 2027-03-20) is proposed. A
  shorter cadence makes the weekly alert fire during the trial, which would
  exercise it. A longer one is fine for a stable label.
- Q9: **Other ELIQUIS products.** "ELIQUIS" finds only the film-coated
  tablet. The starter pack, tablets for oral suspension, and ELIQUIS
  SPRINKLE share the same Section 16 statement but are not in the data.
  *Proposed: leave them out (brief scope).* Each result names its dosage
  form, so the user can see which product is shown.
