# Spec: After-first-use storage fields (contract change)
- Status: Approved by Founder (2026-12-21)
- Track: Feature
- Data classification: Public / no PHI (unchanged; `docs/SECURITY.md`)
- Risk level: 1 — Low: adds display of public FDA label text to a reference lookup, with no PHI and no patient-specific calculation or recommendation, and no change to matching.
  (charter Section 4a; level and data classification confirmed by the Founder 2026-12-21, on spec PR #4)
- Companion spec: `docs/specs/ozempic-pen-storage.md` (the first product to use these fields)
- Decision record: ADR-0003 (Accepted by Founder 2026-12-21)

## Objective
Let a product record carry its label's **storage after first use**, and show
it in the JSON answer and on the page. Products without it, such as Eliquis,
keep the behavior the Founder approved.

This spec adds **no clinical value**. It changes the contract only. The
first real values arrive with the Ozempic pen, in the companion spec. This
spec is split from that one so the code can land before the data (Q1).

## Decision context
- **Why a contract change:** the Eliquis spec expected new products to be a
  data change only. The Ozempic pen label has two storage paragraphs, before
  first use and after first use, and the approved contract has room for only
  one. ADR-0003 records the design.
- **The existing storage fields keep their names and meaning.**
  `storage_statement` and its excerpts still mean storage of the unopened
  product. For a pen, that is the label's "prior to first use."
- **Three optional fields, as a group** (ADR-0003):
  - `after_first_use_statement`: the label's after-first-use paragraph,
    copied character for character.
  - `after_first_use_temperature_range`: an excerpt of that paragraph, or
    `null`.
  - `after_first_use_duration`: an excerpt of that paragraph, or `null`.
- **In the data file**, a record has all three keys or none.
  - None means the label gives no separate after-first-use storage.
  - The Eliquis record has none and is not edited.
- **In the API**, every `ProductResult` has all three keys, `null` when the
  record doesn't carry them (Q2).
- **On the page**, each is shown only when not `null`. Eliquis's page does
  not change (Q3).
- **All existing rules carry over to the new fields:**
  - values are copied, never interpreted;
  - excerpts are checked against their statement at start-up;
  - fail closed at start-up;
  - stale values get a warning and are never withheld;
  - the approval copy (ADR-0002);
  - version labels;
  - no PHI, no AI.

## User stories
- As the Founder, I want a product's after-first-use storage shown beside
  its unopened storage, clearly labelled, so that I never mistake one for
  the other.
- As the Founder, I want Eliquis to look and behave exactly as I approved
  it, so that adding a pen doesn't put an approved product at risk.

## Acceptance criteria

Definitions used below (in addition to those in
`docs/specs/eliquis-storage-lookup.md`, which still apply):
- **The 3 optional keys**:
  - `after_first_use_statement`;
  - `after_first_use_temperature_range`;
  - `after_first_use_duration`.
- **The 15 display keys**: the Eliquis spec's 12 display keys plus the 3
  optional keys.
- **The Eliquis record**: the record whose `product_id` is
  `eliquis-tablet`. Its "current date" and date preconditions are as
  defined in the Eliquis spec.
- **The Eliquis-only data file**: built inside the test by **filtering**
  `storage.json`, never by using it whole:
  - `records`: keep only the record whose `product_id` is
    `eliquis-tablet`, unchanged. Drop every other record (after the data
    pull request, `ozempic-pen`).
  - `field_entries`: keep only the entries whose key is one of the 17 data
    keys, unchanged. Drop every other entry (after the data pull request,
    the three after-first-use entries).

  Today this equals `storage.json`. After the data pull request it is
  still exactly the same Eliquis-only file. No AC in this spec depends on
  which other records or entries the live file holds.
- **Rule for every test file in this spec:** `field_entries` must hold
  exactly the 17 data keys plus each optional key that at least one record
  in that file carries. A test that adds an optional key to a record also
  adds its `field_entries` entry. A test that removes the last record
  carrying an optional key also removes that entry. The only exceptions
  are the AC-9 cases that break this rule on purpose.
- **The test copy**: built inside the test, starting from the Eliquis-only
  data file, by structural changes only:
  - an exact copy of the Eliquis record with `product_id` `test-copy-a`;
  - `after_first_use_statement` set to the copy's own `storage_statement`;
  - `after_first_use_temperature_range` set to the copy's own
    `storage_temperature_range`;
  - `after_first_use_duration` set to `null`.

  `field_entries` gains exactly the 3 optional keys, each an exact copy of
  the Eliquis-only file's `field_entries["storage_statement"]` value. It is
  never taken from the live file's own after-first-use entries, which
  exist only after the data pull request. The data file holds exactly two
  records: the Eliquis record and the test copy.
  - This is a structural fixture, like Eliquis AC-8's `test-copy-a`. The
    values are not a clinical claim about any product, and the fixture is
    never served outside tests.
- **The new page labels**:
  - `Storage after first use:` (statement);
  - `Temperature after first use:`;
  - `Storage period after first use:`.

  None of them contains an existing label as a substring.

**Products without after-first-use storage (Eliquis unchanged)**

- AC-1: Given the current date, when `name=ELIQUIS` through `client`:
  - the Eliquis spec's AC-1 still holds (HTTP 200, `found`, one result
    `eliquis-tablet`, the 12 display keys equal the record, no approval key
    at the top level);
  - `results[0]` also has each of the 3 optional keys, each exactly
    `null`;
  - `results[0]` has no other new key. Its keys are exactly the 15 display
    keys plus `freshness`.
- AC-2: The Eliquis page is unchanged. For `GET /?name=Eliquis` at the
  current date:
  - the Eliquis spec's AC-9 and AC-10 still hold;
  - none of the 3 new page labels appears anywhere in the response's
    visible text.
- AC-3: A data file with no optional keys still starts. With `start_app`
  and the Eliquis-only data file:
  - `started` is `True`;
  - `name=ELIQUIS` returns the AC-1 result, with the 3 optional keys
    `null`.

  The Eliquis record in `storage.json` carries none of the 3 optional keys,
  before and after the data pull request.
  - Revised 2026-12-21 per Codex P1 on PR #4: this AC no longer asserts
    anything about the live file's `field_entries`.

**Products with after-first-use storage**

- AC-4: JSON. With `start_app` and the test copy, at the current date,
  `name=apixaban` returns `found` with two results, `eliquis-tablet` then
  `test-copy-a`:
  - for `test-copy-a`, each of the 15 display keys equals the test copy's
    value exactly (`after_first_use_duration` is `null`);
  - for `eliquis-tablet`, the 3 optional keys are `null`.
- AC-5: Page. With the same app, `GET /?name=apixaban`:
  - `test-copy-a`'s result block shows `Storage after first use:` followed
    by its `after_first_use_statement`;
  - it shows `Temperature after first use:` followed by its
    `after_first_use_temperature_range`;
  - `Storage period after first use:` does not appear in that block,
    because the value is `null`;
  - within the block, the after-first-use labels appear after
    `Storage statement:` and `Temperature:` and before `Source:`;
  - `eliquis-tablet`'s block shows none of the 3 new labels.
- AC-6: Page, with a non-null period. As AC-5, but with the test copy's
  `after_first_use_duration` set to the copy's own
  `storage_temperature_range` (any exact excerpt of the copy's
  `after_first_use_statement` works). `Storage period after first use:`
  appears in `test-copy-a`'s block, followed by that value.
- AC-7: Escaping. The page escapes after-first-use values like every other
  value: no `|safe`, no `Markup`. There is no new user input. Reviewed in
  code (Review focus 3), and covered by the Eliquis AC-15 tests, which
  still pass.

**Freshness (warn, never withhold)**

- AC-8: The after-first-use values follow their record's freshness. With
  `start_app` and the test copy, and `fixed_clock` set to the test copy's
  `recheck_date` plus 1 day, `name=apixaban`:
  - `test-copy-a`'s `freshness.status` is `"not_reverified"`, with reasons
    `["past_recheck_date"]`;
  - its 3 optional keys are still returned with the test copy's values
    (not withheld);
  - the page shows `Not re-verified since <last_verified>.` inside
    `test-copy-a`'s block, together with `Storage after first use:`.

**Start-up checks (fail closed)**

- AC-9: Each case uses `start_app` and expects `started` `False`, `client`
  `None`, and `error_code` `data_file_invalid`. Every case starts from the
  test copy data file and makes one change:
  - **Partial group.** Each case keeps `field_entries` consistent with the
    records, so that only the group rule is broken:
    - remove one of the 3 optional keys from `test-copy-a`, and remove
      its `field_entries` entry too (3 cases);
    - starting from the Eliquis-only data file, add only
      `after_first_use_duration` (value `null`) to the Eliquis record, and
      add its `field_entries` entry (a copy of
      `field_entries["storage_statement"]`).
  - **Statement.** `after_first_use_statement` is `null`, `""`, a number,
    or has a leading or trailing space.
  - **Excerpt fields.** `after_first_use_temperature_range` or
    `after_first_use_duration` is `""` or a number. Or it is not inside
    `after_first_use_statement`, for example the statement's text with `X`
    appended.
  - **Excerpt of the wrong statement.** Set `test-copy-a`'s
    `after_first_use_statement` to the copy's own `storage_excursion`
    value, and keep `after_first_use_temperature_range` as
    `storage_temperature_range`. The range is still inside
    `storage_statement` but not inside the new `after_first_use_statement`,
    so start-up must fail. This pins down the rule: excerpts are checked
    against `after_first_use_statement` only.
    - Precondition, which the test checks first and fails with a message
      if broken: the Eliquis record's `storage_excursion` is not `null`,
      and does not contain its `storage_temperature_range`. Both are true
      for the approved data.
  - **field_entries mismatch.**
    - The test copy is present, but `field_entries` lacks one of the 3
      optional keys.
    - Or: the Eliquis-only data file, with `field_entries` also carrying
      one of the 3 optional keys (a copy of
      `field_entries["storage_statement"]`). An optional key that no record
      uses is not allowed.
  - **Unknown keys are still refused.** Eliquis AC-18's `extra_key` and
    `unexpected_key` cases are unchanged.
- AC-10: Approval. With the test copy data file, set
  `field_entries["after_first_use_duration"]` to `Draft`, `Expired`, or
  `Replaced`, or its verification to `UNVERIFIED`. Each refuses start-up
  with `entry_not_approved`. Because the data-file check runs first, any
  AC-9 problem in the same file wins and gives `data_file_invalid`.
- AC-11: The start-up check order and every existing Eliquis AC-18 case are
  unchanged.

**Traceability**

- AC-12: Log records are unchanged: the same keys, one per lookup, no
  search term. A lookup that returns `test-copy-a` logs it in
  `product_ids` like any other product. Version labels are on every
  answer, as before.

## Interface contract

### Routes
Unchanged: `GET /api/storage` and `GET /`, with the same envelope, status
codes, messages, matching, and freshness rules
(`docs/specs/eliquis-storage-lookup.md`).

`ProductResult` gains three keys, always present, after
`protect_from_moisture`:

```json
{
  "...": "the Eliquis spec's 12 display keys, unchanged",
  "after_first_use_statement": "string | null",
  "after_first_use_temperature_range": "string | null",
  "after_first_use_duration": "string | null",
  "freshness": { "...": "unchanged" }
}
```

`null` means the record carries no after-first-use storage, or, for the two
excerpt fields, that its after-first-use statement has no such excerpt.
`null` never means "no limit" or "any temperature."

Page, inside each product's result block, after the as-supplied lines and
before `Source:`. Each line is shown only when its value is not `null`:

```
Storage after first use: <after_first_use_statement>
Temperature after first use: <after_first_use_temperature_range>
Storage period after first use: <after_first_use_duration>
```

### Data file rules (`docs/clinical/data/storage.json`)
- **Record keys.** Each record has exactly the 17 data keys, or exactly
  the 17 data keys plus all 3 optional keys. Anything else is
  `data_file_invalid`.
- **When the 3 optional keys are present:**
  - `after_first_use_statement` follows the same rules as the Eliquis
    spec's required text fields: a non-empty string with no leading or
    trailing whitespace. It is never `null`.
  - `after_first_use_temperature_range` and `after_first_use_duration` are
    each a non-empty string or `null`.
  - When not `null`, each must appear exactly inside the same record's
    `after_first_use_statement`.
- **`field_entries`** holds exactly:
  - the 17 data keys;
  - plus each optional key that at least one record carries.

  Nothing else is allowed. Each value has the same shape and approval rule
  as today.
- **Approval:** unchanged. Every record's copy and every `field_entries`
  value must be Approved by Founder. Otherwise the app refuses to start.
- **The app never opens `DATA_DICTIONARY.md`** (ADR-0002, unchanged).

### Entry point and start-up
Unchanged: same `create_app` inputs, error codes, and check order. The new
rules belong to the "data file" group, and they fail with
`data_file_invalid`.

### Test fixtures
Unchanged: `client`, `fixed_clock`, `start_app`, and `caplog`, as defined
in the Eliquis spec. No new fixture. No fake external services.
`tests/conftest.py` needs no change for this spec. If the Engineer finds it
does, the change must be explained in the code pull request.

### Version fields
Unchanged: `code_version` and `clinical_data_version` on every response,
on every page that answers a `name`, and in every log record.

### Approved data files
`docs/clinical/data/storage.json`, unchanged by this spec. Tests modify
only copies of it, through `start_app`. Each test builds the Eliquis-only
data file or the test copy from it, so the tests stay valid when the data
pull request adds the pen record.

### Code layout
Unchanged. The changes stay inside the sensitive zones in
`docs/SECURITY.md`:
- `backend/clinical/` (loading and checks);
- `backend/web/` (JSON and template).

## Clinical content
**None.** The three new data dictionary field entries define formats only:
- `after_first_use_statement`;
- `after_first_use_temperature_range`;
- `after_first_use_duration`.

All three are Approved by Founder 2026-12-21 (Gate 2, Q12) in
`DATA_DICTIONARY.md`. Their `field_entries` copies are not yet in
`storage.json`, because no record uses these keys yet. The copies go in
with the pen record in the data pull request. The first values come with
`docs/specs/ozempic-pen-storage.md`.

**When a value is past its re-check date or outside its effective dates:**
unchanged. The record's "Not re-verified since [date]" warning covers its
after-first-use values too, and they are still shown (AC-8).

## Applicable skills
- `clinical-schema-integrity`: applies. The group rule, the excerpt-inside
  rule, and the `field_entries` rule must be enforced when the app loads
  the file, not only described in the dictionary.
- `clinical-testing-strategy`: applies. Changed core logic (loader) and
  both routes. Unit tests are needed for every AC-9 case and for the
  Eliquis regression. CI must run them.
- `clinical-state-machines`: not applicable. No status changes.
- `clinical-access-control`: not applicable. No patient-level or
  organization-level data, no roles.
- `clinical-concurrency`: not applicable. Read-only, no side effects.
- `clinical-dependency-resilience`: not applicable. No external calls.
- `clinical-interop-standards`: not applicable. No FHIR, NCPDP, or X12.
- `clinical-hipaa-safeguards`: not applicable. No PHI.

## Constraints and non-negotiables in play
- **Breaking an existing interface:** this change is additive. Eliquis's
  JSON gains three `null` keys and its page is unchanged (AC-1, AC-2). The
  Founder accepted this at Q2 on 2026-12-21.
- **What a clinician sees:** this adds information shown to the user, so
  it is an escalation by definition. That is why it is a spec.
- **No new dependency.**
- **No clinical value in code.** The labels are interface text, not
  clinical content.
- **Deterministic boundary:** no AI anywhere.
- **Delivery order (Q1):** the code for this spec must be on `main`
  before any record with the optional keys reaches `storage.json`. The
  automatic checks run the full test suite on spec pull requests too.

## Verification expectation
- VE-1: Eliquis regression. The full Eliquis acceptance suite passes
  against the new code and whatever `storage.json` is on `main` at the
  time: Eliquis only in the code pull request, Eliquis plus the pen after
  the data pull request. AC-5 and AC-8 of that suite are as amended in
  this pull request: `Wegovy` and `Rybelsus` replace `Ozempic` and
  `semaglutide`, and AC-8's test data keeps only the `field_entries` its
  records use.
- VE-2: The new values come from the data file, not code. With
  `start_app`, change only the test copy's
  `after_first_use_temperature_range` to another exact excerpt of its
  `after_first_use_statement` (for example `20°C to 25°C`). The JSON and
  the page show the new excerpt.
- VE-3: An unapproved optional field entry is never served (AC-10). After
  that failure, `client` is `None`.

## Scope boundary
- In scope:
  - the three optional fields;
  - the group rule and the excerpt rule;
  - the `field_entries` rule;
  - JSON and page display;
  - the Eliquis regression.
- Out of scope:
  - any clinical value (see the companion spec);
  - a product-presentation field to tell apart two products with the same
    brand, generic, and dosage form (companion Q6);
  - in-use storage that differs by condition (more than one
    after-first-use paragraph);
  - storage after mixing, travel guidance, and excursion advice;
  - every other exclusion in the brief.

## Regulatory checklist
These are the Founder's answers (Wasem Gawish, PharmD, 2026-12-21),
accepting the Architect's proposals. They are recorded in
`docs/regulatory/ozempic-pen-storage.md`, which covers both specs.
- **SaMD: not a device function.**
  - The app shows general, non-patient-specific storage text copied from
    public FDA labeling, with the source.
  - Based on FDA's *Clinical Decision Support Software* final guidance
    (January 6, 2026, re-issued January 29, 2026). No newer version was
    found on 2026-12-21.
- **PHI / BAA: not applicable.** No patient data.
- **Information blocking: not applicable.** No electronic health
  information. Stale values are warned about, not withheld.

## Review focus
1. **Group-rule holes:** a record with one or two optional keys that still
   loads, or an optional key in `field_entries` that no record uses.
2. **Excerpt check against the wrong statement:** after-first-use excerpts
   must be checked against `after_first_use_statement`, never against
   `storage_statement`.
3. **Escaping:** the new template lines use autoescaped expressions only.
4. **Eliquis drift:** any change to Eliquis's JSON beyond the 3 `null`
   keys, or any change to its page.
5. **`null` shown as a value:** the page must never print "None",
   "null", or an empty label.
6. **Spec gaps:** anything a test couldn't be written from.

## Open questions for the Founder
None remain. The Founder decided Q1 to Q4 on 2026-12-21, on spec PR #4. The
companion spec's questions use the same numbering. The Founder approved
this spec (Gate 1) and the three field definitions (Gate 2) on 2026-12-21:
"I approve, as Founder, 2026-12-21."

**Decisions recorded (Founder, 2026-12-21):**
- **Q1, delivery order: agreed.** Four pull requests, in this order, with
  two specs (ADR-0003, Consequences):
  1. this spec pull request, which leaves `storage.json` unchanged;
  2. the code pull request for this spec. In this pull request the Test
     Author:
     - writes this spec's acceptance tests;
     - updates the Eliquis acceptance tests for amended AC-5 and amended
       AC-8. AC-8's test data must keep only the `field_entries` its
       records use.

     The Engineer builds the loader, page, and API changes. All of this
     lands before pull request 3 adds the pen data.
  3. a data spec pull request that adds the Ozempic record (appended after
     `eliquis-tablet`, so `records[0]` stays Eliquis) and its three
     `field_entries`, and changes Eliquis GS-013;
  4. the Test Author's pull request for the companion spec.

  Why: a record with new keys or a Draft status in `storage.json` stops
  the current app from starting. With one spec, the guard would need the
  pen's golden set verified before the code pull request.
- **Q2, Eliquis JSON: option A.** The 3 keys always appear, `null` for
  Eliquis.
  - Eliquis's record in `storage.json` and its page are unchanged.
  - Its JSON answer gains three `null` keys.
- **Q3: agreed.** Products without after-first-use storage show nothing
  new.
- **Q4: agreed.** Three fields: statement, temperature range, period.
- **Risk level 1 and Public / no PHI: confirmed.**
- **Codex P1 on AC-3: agreed.** AC-3 now uses the Eliquis-only data file
  built inside the test, not the live `storage.json`.
- **Same dependency checked in every other AC and VE:**
  - AC-1 and AC-2 use `client`, so they read the live file. They check
    only the Eliquis result, which the data pull request does not change,
    so they stay valid.
  - AC-4 to AC-10 now build from the Eliquis-only data file.
  - VE-1 is reworded to run against whatever `storage.json` is on `main`
    at the time.
- **Codex round 2 P1 (Eliquis AC-8): agreed, per the Founder's
  instruction, 2026-12-21.**
  - Eliquis AC-8 is amended so its test data keeps only the
    `field_entries` its records use. The Test Author's update is added to
    pull request 2 above.
  - The rest of the pattern (test data built from the live `records` or
    `field_entries`) was checked again:
    - In this spec, the Eliquis-only data file is now defined as a filter
      of the live file (records by `product_id`, `field_entries` by the 17
      data keys).
    - A rule now keeps every test file's `field_entries` consistent with
      its records.
    - The AC-9 partial-group cases now adjust `field_entries` so each
      breaks only the group rule.
    - The Eliquis spec's other ACs are recorded as checked in its
      amendment history.
    - In the Ozempic spec, AC-12 and VE-2 change only the pen record in the
      full live file, so they still start or refuse as stated.

**`[rules]` items for the Founder:** none required.
`scripts/validate_clinical_data.py` already requires a `field_entries` copy
for every record key that is a dictionary field, and compares it.
