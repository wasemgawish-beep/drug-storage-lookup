# Spec: Ozempic (semaglutide) tablets storage
- Status: Approved by Founder (2026-12-22)
- Approval scope: this approval covers the spec (Gate 1) only. The `ozempic-tablet` product entry, all of its clinical values, and the Ozempic tablets golden set stay Draft / UNVERIFIED until the Founder verifies them at Gate 2 in the data pull request.
- Track: Feature
- Data classification: Public / no PHI (unchanged; `docs/SECURITY.md`)
- Risk level: 1 — Low: a reference lookup showing public FDA label storage statements, with no PHI and no patient-specific calculation or recommendation. The wrong-product risk rises (two products per name), and it is controlled by the coverage notice, per-result identification, and golden rows, not by a higher level (Q6).
  (charter Section 4a; confirmed by the Founder 2026-12-22, on spec PR #9, Q6)
- Depends on: `docs/specs/coverage-notice.md` (contract change) and
  ADR-0004 (Accepted by Founder 2026-12-22). Amends `docs/specs/ozempic-pen-storage.md` and
  `docs/specs/eliquis-storage-lookup.md` (see "Amendments to approved
  specs").

## Objective
Add **OZEMPIC (semaglutide) tablets** to the storage lookup: the brief's
third and last trial product, and its hardest case. One brand name
("Ozempic") and one generic name ("semaglutide") each match two products
with different storage: the pen (refrigerate before first use) and the
tablets (room temperature, keep dry).

This spec also closes the gap the Founder named in the pen spec (Q6
must-fix), through the companion contract change.

## What the label covers (research 2026-12-22; all UNVERIFIED)
Source: DailyMed, "OZEMPIC (ORAL SEMAGLUTIDE) TABLET RYBELSUS (ORAL
SEMAGLUTIDE) TABLET [NOVO NORDISK PHARMACEUTICAL INDUSTRIES, LP]":
- SET ID `27f15fac-7d98-4114-a2ec-92494a91da98`;
- SPL version 14 (document `versionNumber` 14, published on DailyMed
  2026-08-19, the latest). The document `effectiveTime` is 20260130, and so
  is Section 16's;
- link: https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=27f15fac-7d98-4114-a2ec-92494a91da98

One label, **two brands, one storage text.** Section 16, How Supplied:
- **OZEMPIC tablets:** 1.5 mg, 4 mg, 9 mg; white to light yellow, round,
  debossed "1.5" / "4" / "9" and "novo"; bottle of 30; NDCs 0169-1715-30,
  0169-1704-30, 0169-1709-30.
- **RYBELSUS:** 3 mg, 7 mg, 14 mg (oval); bottle of 30; NDCs 0169-4303-30,
  0169-4307-30, 0169-4314-30. The SPL product data also lists RYBELSUS
  NDCs 0169-4815, 0169-4804, 0169-4809 (not read in Section 16; not used).

Section 16, "Storage and Handling", two paragraphs (verbatim text in
`DATA_DICTIONARY.md`, "Source notes"). They name both brands and apply to
both. Section 16 has **no after-first-use or after-opening storage
paragraph**.

How the label names the drug (this matters for search, Q2):
- Highlights title: "OZEMPIC (semaglutide) tablets, for oral use";
- carton text: "(semaglutide) Tablets";
- Medication Guide: "Active Ingredient in RYBELSUS and OZEMPIC: semaglutide";
- but the SPL product data's generic name, and so the DailyMed page title,
  is "oral semaglutide".

## Decision context
- **One record, `ozempic-tablet`, for all three OZEMPIC tablet strengths.**
  Section 16 gives one storage text for the bottle. Strengths and NDCs are
  out of scope, as for Eliquis and the pen.
- **`product_id` is `ozempic-tablet`, chosen so it sorts after
  `ozempic-pen`.** Results are ordered by `product_id`, so "Ozempic"
  returns `["ozempic-pen", "ozempic-tablet"]`. The pen's approved golden
  test reads `results[0]` as the pen; this keeps that true.
- **No after-first-use keys.** Section 16 has no such paragraph, so the
  record carries none of the three optional keys (ADR-0003). The API
  returns them as `null`, and the page shows no after-first-use lines in
  the tablet's block.
- **`storage_statement` is the whole "Storage and Handling" text:** the two
  paragraphs joined with one space, both word for word (same rule as the
  pen's Q8). The moisture instruction is in the second paragraph, and every
  excerpt must appear inside the statement.
- **`protect_from_moisture` is the whole second paragraph** (two
  sentences, one contiguous excerpt), the same pattern the Founder chose
  for the pen's `do_not_freeze` (pen Q9). "Store and dispense in the
  original bottle" (first paragraph) is shown in the statement and is not
  turned into a moisture instruction.
- **RYBELSUS stays out of search** (Founder decision Q1, 2026-12-22). The record's
  `brand_name` is `OZEMPIC`. The storage statement still says "Store
  RYBELSUS and OZEMPIC tablets ...", because it is copied word for word.
- **Coverage notice** (companion spec): every found answer says only the
  products shown are covered. "Semaglutide" now finds two products and
  still not Wegovy, the Ozempic prefilled syringe, or RYBELSUS. "Ozempic"
  still does not find the syringe.
- **All existing rules carry over:**
  - approval copy (ADR-0002);
  - start-up checks;
  - freshness warning (warn, never withhold);
  - version labels;
  - no PHI, no AI;
  - values copied, never interpreted.

## Requirements
- R1: The tablet record is in `docs/clinical/data/storage.json` as
  `records[2]`, after `eliquis-tablet` and `ozempic-pen` (both unchanged),
  added already Approved in the data pull request's approval commit.
- R2: `OZEMPIC` and `semaglutide` (any case, surrounding whitespace
  ignored) return both Ozempic products, pen first, each with its own brand
  name, generic name, dosage form, storage, source, and freshness.
- R3: Names not in the data stay `not_found`, including RYBELSUS (Q1),
  "oral semaglutide" (Q2), "Ozempic tablets", and strengths.
- R4: The tablet's block shows its storage lines and no after-first-use
  lines. The pen's block is unchanged.
- R5: Every found answer carries the coverage notice (companion spec).
- R6: Earlier products' tests keep passing as products are added (see
  "Amendments to approved specs").

## User stories
- As the Founder, I want to type "Ozempic" or "semaglutide" and see both
  the pen and the tablets, each clearly labelled with its dosage form and
  its own storage, so that I never read pen storage for tablets or the
  reverse.
- As the Founder, I want every answer to tell me that other products with
  the same name may exist and are not covered, so that I don't assume the
  list is complete.
- As the Founder, I want "Rybelsus," "oral semaglutide," "Ozempic tablets,"
  and "Wegovy" to return "not found," so that a name that isn't in the data
  never shows storage under another name.

## Out of scope
- RYBELSUS as a search name (Q1), and its strengths.
- The Ozempic single-dose prefilled syringe (pen label) and Wegovy.
- Strengths, NDCs, tablet descriptions, and doses.
- Medication Guide storage wording. It says "between 68°F and 77°F (20°C
  to 25°C)", which differs in wording from Section 16. The app uses Section
  16 only.
- Alias or synonym search (for example making "oral semaglutide" match).
- Naming the products that are not covered (ADR-0004, alternative B).
- Every other exclusion in the brief.

## Acceptance criteria

Definitions (in addition to the Eliquis, pen, and companion specs):
- **The tablet record**: the record in `docs/clinical/data/storage.json`
  whose `product_id` is `ozempic-tablet`. Tests read its values from the
  file and never copy them into test code.
- **Expected results for a name N**: the records in the live
  `storage.json` whose `brand_name` or `generic_name`, casefolded, equals N
  with surrounding whitespace removed and casefolded, ordered by
  `product_id`. Tests compute it from the file. With the approved data,
  `OZEMPIC` gives `["ozempic-pen", "ozempic-tablet"]`.
- **The tablet's result**: the item in `results` whose `product_id` is
  `ozempic-tablet`. **The tablet's block**: the page's
  `<section data-product-id="ozempic-tablet">` (companion spec R3).
- **Tablet current date**: `fixed_clock` set to the tablet record's
  `effective_from`.
- **Tablet date preconditions** (checked first; fail naming the broken
  one): its `effective_until` is `open`; its `recheck_date` is at least 2
  days after its `effective_from`.
- **The 15 display keys**: as in the companion after-first-use spec.
- Unless an AC says otherwise, requests go to `GET /api/storage` through
  `client`, at the tablet current date.

**Matching**

- [ ] AC-1: `name=OZEMPIC`:
  - HTTP 200, `status` `"found"`;
  - the `product_id`s of `results`, in order, equal the expected results
    for `OZEMPIC`, which include `ozempic-tablet`;
  - each of the tablet's result's 15 display keys equals the tablet
    record's value exactly. The 3 after-first-use keys are `null`;
  - every other result equals its own record's 15 display keys;
  - no approval key appears at the top level of any result.
- [ ] AC-2: `name=semaglutide` returns the response of AC-1 except for
  `query` (the generic name is `semaglutide`, Founder decision Q2,
  2026-12-22).
- [ ] AC-3: Case and surrounding whitespace are ignored. Each gives the AC-1
  results: `Ozempic`, `ozempic`, `SEMAGLUTIDE`, `"  Ozempic  "`,
  `"\tsemaglutide\n"`.
- [ ] AC-4: Each returns the Eliquis AC-4 `not_found` response:
  - `Rybelsus`, `RYBELSUS` (same label, not a search name; Q1);
  - `oral semaglutide` (Q2; full-name matching only);
  - `Ozempic tablets`, `Ozempic tablet`, `semaglutide tablets`,
    `Ozempic 9 mg` (full-name matching only);
  - `Wegovy` (not in the data);
  - `Ozempik` (no fuzzy matching).
- [ ] AC-5: No cross-matching and no mixing:
  - `ELIQUIS` and `apixaban` each return exactly `["eliquis-tablet"]`;
  - `OZEMPIC` and `semaglutide` never include `eliquis-tablet`;
  - in AC-1's response, the tablet's result has `dosage_form` equal to the
    tablet record's and the pen's result has the pen record's, and the two
    differ.

**What the answer shows**

- [ ] AC-6: Page. For `GET /?name=Ozempic`:
  - one block per expected result, in order (companion R3);
  - the tablet's block shows its `brand_name`, `generic_name`,
    `dosage_form`; `Storage statement:` with its `storage_statement`;
    `Temperature:` with its `storage_temperature_range`; `Excursions:` with
    its `storage_excursion`; `Moisture:` with its `protect_from_moisture`;
    `Source:` with a link whose `href` is its `label_url`, and its
    `label_version`;
  - the tablet's block contains none of `Freezing:`, `Light:`,
    `Storage after first use:`, `Temperature after first use:`,
    `Storage period after first use:`;
  - the pen's block still shows `Freezing:` and the three after-first-use
    lines with the pen record's values;
  - the coverage notice appears once, before the first block (companion
    AC-5).
- [ ] AC-7: JSON. The tablet's result's `storage_excursion` and
  `protect_from_moisture` equal the record's values; `do_not_freeze`,
  `protect_from_light`, and the 3 after-first-use keys are `null`.

**Freshness (warn, never withhold)**

- [ ] AC-8: At the tablet current date, the tablet's result's `freshness`
  is `status` `"current"`, `reasons` `[]`, `warning` `null`,
  `last_verified` the date in the tablet record's `entry_verification`,
  and `recheck_due`, `effective_from`, `effective_until` the record's
  values.
- [ ] AC-9: With `fixed_clock` at the tablet record's `recheck_date` + 1
  day: the tablet's result has `status` `"not_reverified"`, `reasons`
  `["past_recheck_date"]`, `warning` `"Not re-verified since
  <last_verified>."`, and all 15 display keys still returned. On the page,
  the warning is inside the tablet's block. On `recheck_date` itself, the
  tablet's result is `current` and the tablet's block has no warning.
- [ ] AC-10: With `fixed_clock` at the tablet record's `effective_from` − 1
  day: the tablet's result has `status` `"not_reverified"`, `reasons`
  `["before_effective_from"]`, all 15 display keys returned.

  In AC-9 and AC-10 the pen's result keeps its own freshness, computed from
  the pen's dates. Tests check only the tablet's result and block.

**Traceability and start-up**

- [ ] AC-11: `name=OZEMPIC` writes one `storage_lookup` log record:
  `outcome` `"found"`; `product_ids` equal to the expected results;
  `not_reverified_product_ids` equal to the `product_id`s of the results
  whose `freshness.status` is `not_reverified` in the same response; both
  version labels. The search term is not logged.
- [ ] AC-12: With the unmodified data file, `start_app()` starts. If only
  the tablet record's `entry_status` is changed to `Draft`, `Expired`, or
  `Replaced`, or its `entry_verification` to `UNVERIFIED`, start-up fails
  with `entry_not_approved`.
- [ ] AC-13: The tablet record carries none of the 3 after-first-use keys,
  and the app starts with it (the pen keeps its 3 keys and their
  `field_entries`). If only the tablet record is given
  `after_first_use_statement` alone, start-up fails with
  `data_file_invalid` (ADR-0003 group rule).

**Golden set**

- [ ] AC-14: Every verified row of
  `docs/clinical/golden_sets/ozempic-tablet-storage.csv` gives its expected
  HTTP status, `status`, and `product_id`s, in order, at that row's
  `clock`. Where the row gives them, for the result named in
  `check_product_id`:
  - `expected_freshness_status` equals its `freshness.status`;
  - `expected_after_first_use`: `present` means its 3 optional keys equal
    its record's values and the statement is not `null`; `null` means all 3
    are `null`;
  - `expected_coverage_notice`: `present` means `coverage_notice` equals
    the notice text; `null` means it is `null`.

  Clock values name a record and a date field, with an optional `+ 1 day`
  or `- 1 day` (for example `ozempic-tablet.recheck_date + 1 day`). `-`
  means the clock doesn't matter; the test uses the tablet current date.

## Test plan
- New acceptance tests (Test Author, pull request 4):
  `tests/acceptance/test_ozempic_tablet_storage.py`, AC-1 to AC-14.
- Edge cases covered: two products per name; brand vs generic; RYBELSUS on
  the same label; "oral semaglutide"; plural and strength forms; the pen's
  after-first-use lines not leaking into the tablet's block, or the
  reverse; freshness boundaries for the tablet alone; start-up refusal for
  an unapproved tablet record and a partial optional group.
- Approved tests that change, and when: see "Delivery plan."
- No side effects, so no idempotency or partial-write concerns.

## Interface contract
Unchanged from `docs/specs/eliquis-storage-lookup.md` and
`docs/specs/after-first-use-storage.md`, plus `coverage_notice` and the
result block attribute from `docs/specs/coverage-notice.md`. No new
routes, fields, fixtures, or error codes in this spec.
- **Fixtures:** `client`, `fixed_clock`, `start_app`, `caplog`.
- **Version fields:** `code_version`, `clinical_data_version`, as before.
- **Approved data file:** `docs/clinical/data/storage.json`. After the data
  pull request, `records` holds:
  - `eliquis-tablet` as `records[0]`, unchanged;
  - `ozempic-pen` as `records[1]`, unchanged;
  - `ozempic-tablet` as `records[2]`.

  `field_entries` does not change (the tablet uses only the 17 core keys).

## Clinical content
All values are **Draft / UNVERIFIED** until the Founder's Gate 2 check in
the data pull request. Each is copied from the label above. Verbatim text
and reading notes: `DATA_DICTIONARY.md`, "Source notes."

| Entry | Kind | Proposed value for ozempic-tablet | Source |
|---|---|---|---|
| ozempic-tablet | Product entry | Label SET ID 27f15fac-7d98-4114-a2ec-92494a91da98, SPL version 14, effective 2026-01-30; effective from 2026-01-30, until open; re-check every 30 days, next = 30 days after the Founder's Gate 2 approval | DailyMed SPL XML and version history |
| product_id | Field | `ozempic-tablet` | not clinical (key) |
| brand_name | Field | `OZEMPIC` | Highlights title "OZEMPIC (semaglutide) tablets, for oral use"; SPL product name |
| generic_name | Field | `semaglutide` (Q2) | Highlights title; carton "(semaglutide) Tablets" |
| dosage_form | Field | `tablet` | DailyMed title "OZEMPIC (ORAL SEMAGLUTIDE) TABLET"; SPL form code TABLET |
| storage_statement | Field | `Store RYBELSUS and OZEMPIC tablets at 20°C to 25°C (68°F to 77°F); excursions permitted to 15°C to 30°C (59°F to 86°F) [see USP Controlled Room Temperature]. Store and dispense in the original bottle. Store tablets in the original bottle until use to protect tablets from moisture. Store product in a dry place away from moisture.` | Section 16, Storage and Handling, both paragraphs joined with one space |
| storage_temperature_range | Field | `20°C to 25°C (68°F to 77°F)` | excerpt of the statement |
| storage_excursion | Field | `excursions permitted to 15°C to 30°C (59°F to 86°F)` | excerpt of the statement |
| do_not_freeze | Field | `null` | Section 16 is silent |
| protect_from_light | Field | `null` | Section 16 is silent |
| protect_from_moisture | Field | `Store tablets in the original bottle until use to protect tablets from moisture. Store product in a dry place away from moisture.` | the second paragraph, one contiguous excerpt |
| label_url | Field | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=27f15fac-7d98-4114-a2ec-92494a91da98` | DailyMed set page |
| label_version | Field | `DailyMed SPL version 14 (effective 2026-01-30); label Revised: 1/2026` | SPL versionNumber and effectiveTime; "Revised" date to confirm on the DailyMed page at Gate 2 |

Not carried: `after_first_use_statement`, `after_first_use_temperature_range`,
`after_first_use_duration` (Section 16 has no such paragraph).

**The exact record for the data pull request** (`records[2]`). It is added
already Approved, in the approval commit, with the approval copy filled
from the Founder's Gate 2 decision:

```json
{
  "product_id": "ozempic-tablet",
  "brand_name": "OZEMPIC",
  "generic_name": "semaglutide",
  "dosage_form": "tablet",
  "storage_statement": "Store RYBELSUS and OZEMPIC tablets at 20°C to 25°C (68°F to 77°F); excursions permitted to 15°C to 30°C (59°F to 86°F) [see USP Controlled Room Temperature]. Store and dispense in the original bottle. Store tablets in the original bottle until use to protect tablets from moisture. Store product in a dry place away from moisture.",
  "storage_temperature_range": "20°C to 25°C (68°F to 77°F)",
  "storage_excursion": "excursions permitted to 15°C to 30°C (59°F to 86°F)",
  "do_not_freeze": null,
  "protect_from_light": null,
  "protect_from_moisture": "Store tablets in the original bottle until use to protect tablets from moisture. Store product in a dry place away from moisture.",
  "label_url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=27f15fac-7d98-4114-a2ec-92494a91da98",
  "label_version": "DailyMed SPL version 14 (effective 2026-01-30); label Revised: 1/2026",
  "entry_status": "Approved",
  "entry_verification": "Approved by Founder <Gate 2 date, YYYY-MM-DD>",
  "effective_from": "2026-01-30",
  "effective_until": "open",
  "recheck_date": "<Gate 2 date + 30 days, YYYY-MM-DD>"
}
```

Checks done on this record:
- `storage_temperature_range`, `storage_excursion`, and
  `protect_from_moisture` are exact substrings of `storage_statement`;
- the only non-ASCII character in the values is U+00B0 DEGREE SIGN
  (to be confirmed byte for byte against the SPL XML by the Engineer, as
  for the pen).

**Reading notes for the Gate 2 check:**
- The first paragraph is split across several text runs in the SPL XML.
  The join before "[see USP Controlled Room Temperature]." is one space,
  as in the Eliquis label.
- "excursions permitted **to** 15°C to 30°C" is this label's wording (the
  Eliquis label says "between").
- "label Revised: 1/2026": the Medication Guide says "Revised: 1/2026"
  literally. The Highlights "Revised" line was not found in the parts of
  the XML read; DailyMed renders it from the effective date, as for the
  pen. The Founder confirms it on the DailyMed page.
- **Why effective 2026-01-30 with version 14 published 2026-08-19:** the
  document and Section 16 effectiveTime are both 20260130. Versions 12 to
  14 were re-published with the same effective date. The label text in
  force is dated 2026-01-30. The label_version names both facts, so an
  answer can be traced to the exact SPL version.

**When a value is past its re-check date or outside its effective dates:**
the app shows "Not re-verified since [date]" in the tablet's block and
still shows every value (AC-9, AC-10). Values whose copied approval is not
Approved are never served: the app does not start (AC-12).

## Amendments to approved specs
Both specs went back to Draft in this spec pull request and were
re-approved by the Founder on 2026-12-22 (Q7).

**`docs/specs/ozempic-pen-storage.md`** (pen ACs that assume the pen is
the only Ozempic product):
- AC-1, AC-3, AC-5, AC-7, AC-8, AC-9, AC-10, AC-11, VE-1, VE-2, VE-3 use
  the **expected results for a name** and check **the pen's result** by
  `product_id`.
- AC-6 and the AC-9 page checks look only inside **the pen's block**.
- AC-2, AC-4, AC-12, AC-13 are unchanged. AC-13 reads `results[0]`, which
  stays the pen because `ozempic-pen` sorts before `ozempic-tablet`.
- Scope boundary: the tablets move from "Deferred" to this spec; the Q6
  must-fix status is recorded per Q5 (met for generic and brand searches
  for the trial; a named list is a must-fix before any wider use).
- Golden rows that change in the data pull request (approval commit, with
  the Founder's re-verification): OZ-001, OZ-002, OZ-003, OZ-004, OZ-013,
  OZ-014, OZ-015.

**`docs/specs/eliquis-storage-lookup.md`** (no AC changes):
- Interface: the envelope gains `coverage_notice`; the found page shows
  the notice and each block has `data-product-id` (companion spec).
- Golden row GS-013 changes to `ozempic-pen;ozempic-tablet` in the data
  pull request, with the Founder's re-verification.

## Delivery plan
The pen taught two lessons: a Draft record cannot sit in `storage.json`
(the pre-push hook runs the full suite, and the app refuses to start), and
a test that assumes a result count breaks when data is added. So:

1. **Spec pull request (this one):**
   - this spec, `docs/specs/coverage-notice.md`, ADR-0004;
   - the pen and Eliquis amendments (re-approved 2026-12-22);
   - the dictionary product entry (Draft);
   - the tablet golden set (unverified);
   - the regulatory note and `SECURITY.md` update;
   - `storage.json` unchanged.
2. **Code pull request for `coverage-notice`:**
   - the Engineer adds `coverage_notice` and `data-product-id`;
   - the Test Author writes `tests/acceptance/test_coverage_notice.py` and
     updates `tests/acceptance/test_ozempic_pen_storage.py` to the amended
     pen ACs (list below). Those pass before and after the tablet lands.
3. **Data pull request** (Gate 2). Before approval it holds only notes; the
   exact record is shown in this spec and the PR. **One approval commit**
   then makes every data change together:
   - `ozempic-tablet` appended to `storage.json` as `records[2]`, already
     Approved, `recheck_date` = Gate 2 date + 30 days;
   - the dictionary row Approved, Re-check "Next: <date>";
   - `verified_by` / `verified_date` on every row of
     `ozempic-tablet-storage.csv`;
   - the changed pen rows (OZ-001, -002, -003, -004, -013, -014, -015) and
     Eliquis GS-013, each with `expected_product_ids`
     `ozempic-pen;ozempic-tablet` and the Founder's re-verification.

   The existing golden rows change only in that commit. Changing them
   earlier would break the pen's VE-3 and golden tests (a changed row with a
   blank `verified_by`, or a row expecting a product not yet in the file).
4. **Test pull request for `ozempic-tablet-storage`:** the Test Author's
   `tests/acceptance/test_ozempic_tablet_storage.py`.

**Exact list of approved tests and golden rows that change:**

| Item | Change | Pull request |
|---|---|---|
| `test_ozempic_pen_storage.py::test_AC_1_exact_brand_name_returns_ozempic_pen` | expected results; pen's result by id | 2 |
| `::test_AC_3_case_and_surrounding_whitespace_ignored` | drops `len == 1`; pen's result by id | 2 |
| `::test_AC_5_no_cross_matching_between_eliquis_and_ozempic` | Ozempic names give the expected results, never Eliquis | 2 |
| `::test_AC_6_page_shows_pen_before_and_after_first_use_and_omits_null_labels` | all checks inside the pen's block | 2 |
| `::test_AC_7_json_after_first_use_copied_unchanged_and_non_null` | pen's result by id | 2 |
| `::test_AC_8_current_date_freshness` | pen's result by id | 2 |
| `::test_AC_9_past_recheck_date_warns_without_withholding` | pen's result; warning inside the pen's block | 2 |
| `::test_AC_9_on_recheck_date_boundary_is_current` | pen's result; no warning inside the pen's block | 2 |
| `::test_AC_10_before_effective_from_warns_without_withholding` | pen's result; warning inside the pen's block | 2 |
| `::test_AC_11_lookup_writes_one_log_record_with_versions_and_without_search_term` | `product_ids` = expected results; `not_reverified_product_ids` from the response | 2 |
| `::test_VE_1_wrong_product_never_shown` | Ozempic names give the expected results | 2 |
| `::test_VE_2_pen_values_come_from_data_file_not_code` | pen's result by id; pen's block | 2 |
| `::test_VE_3_eliquis_unchanged_with_pen_record_present` | GS-013 ids read from the row and compared with the response and the expected results, not the literal `ozempic-pen` | 2 |
| `tests/acceptance/TRACEABILITY.md` | updated rows | 2 |
| `ozempic-pen-storage.csv` OZ-001, OZ-002, OZ-003, OZ-004, OZ-013, OZ-014, OZ-015 | `expected_product_ids` `ozempic-pen;ozempic-tablet`; descriptions; re-verified | 3 (approval commit) |
| `eliquis-storage-lookup.csv` GS-013 | `expected_product_ids` `ozempic-pen;ozempic-tablet`; description; re-verified | 3 (approval commit) |

Unchanged and checked: every Eliquis acceptance test (Eliquis names only,
or files built from `records[0]`; the tablet record is valid and Approved);
every after-first-use test (they use the Eliquis-only file or filtered
copies); pen AC-2 (brand and generic bodies stay identical, since the
generic name is `semaglutide`, Q2), AC-4 (RYBELSUS stays out, Q1), AC-12
(`results[0]` is the pen), AC-13 (`results[0]` is the pen in every row).

(Before the decisions, this section listed the extra changes if Q1 or Q2
went the other way. Both were decided as recommended on 2026-12-22, so
none of those changes apply.)

## Applicable skills
- `clinical-schema-integrity`: applies. The new record must pass every
  start-up rule, including excerpt-inside-statement and the optional group
  rule (none present).
- `clinical-testing-strategy`: applies. New acceptance and golden coverage,
  and updates to approved tests timed so `main` stays green.
- `clinical-state-machines`, `clinical-access-control`,
  `clinical-concurrency`, `clinical-dependency-resilience`,
  `clinical-interop-standards`, `clinical-hipaa-safeguards`: not
  applicable.

## Constraints and non-negotiables in play
- **Clinical values only from approved data files.** No Ozempic or
  RYBELSUS text in code or unit tests.
- **New data source:** a third FDA label feeds a user-facing value. That is
  an escalation by definition, so it is approved here.
- **The record reaches `storage.json` only in the approval commit**, after
  the companion code is on `main`.
- **This spec needs no app code beyond the companion spec.** If pull
  request 4's tests fail against the merged code, that is a defect fixed in
  that pull request.
- **No new dependency. No AI.**

## Verification expectation
- VE-1: The wrong product is never shown as the right one. Every AC-4 name
  returns `not_found`; every found answer shows each product under its own
  brand, generic name, and dosage form; the tablet's block holds no pen
  line and the pen's block holds no tablet line.
- VE-2: Values come from the data file. With `start_app`, replace the
  tablet record's `storage_temperature_range` with another exact excerpt
  of its `storage_statement` (for example `20°C to 25°C`). The JSON and the
  tablet's block show the new excerpt.
- VE-3: Earlier products unchanged. The full Eliquis, after-first-use,
  coverage-notice, and (amended) pen suites pass with the tablet record
  present.

## Scope boundary
- In scope: one OZEMPIC tablet record covering all three strengths;
  Section 16 storage; the tablet golden set; the pen and Eliquis
  amendments; the coverage notice (companion).
- Out of scope: see "Out of scope" above.
- Deferred: a product-specific "not covered" list (ADR-0004, B).
- Accepted for the trial only (Q5, Founder 2026-12-22): the coverage
  notice meets the pen spec's Q6 must-fix for generic and brand searches,
  but does not name the products that are not covered.
  - Must-fix before any wider use: revisit a named list of the products
    that are not covered (Founder decision Q5, 2026-12-22).

## Regulatory checklist
Proposed answers, for the Founder (recorded in
`docs/regulatory/ozempic-tablet-storage.md`):
- **SaMD: not a device function.**
  - The app shows general, non-patient-specific storage statements copied
    from public FDA labeling (Section 16), with the source shown, plus a
    fixed coverage notice. It takes no patient data and computes nothing.
  - Checked against FDA's *Clinical Decision Support Software* final
    guidance (docket FDA-2017-D-6569; January 6, 2026, re-issued January
    29, 2026). No newer version was found on 2026-12-22.
- **PHI / BAA: not applicable.** No patient data; the search term is not
  logged.
- **Information blocking: not applicable.** No electronic health
  information. Stale values are shown with a warning. The approval-commit
  delivery delays public reference data, not patient information.

## Review focus
1. **Verbatim text:** "excursions permitted to"; the degree signs; the
   single space joining the two paragraphs and the text runs; the brackets.
2. **Wrong-product risk:** any path where the pen's lines appear in the
   tablet's block, or the reverse; RYBELSUS or "oral semaglutide" matching.
3. **Interpretation creep:** turning "Store and dispense in the original
   bottle" into a moisture or light instruction; inventing an in-use
   period for the bottle.
4. **Delivery order:** the record must not reach `storage.json` before the
   coverage-notice code is on `main`, and existing golden rows change only
   in the approval commit.
5. **Spec gaps.**

## Open questions for the Founder
None remain in this pull request. The Founder decided Q1 to Q7 on
2026-12-22, on spec PR #9: "Decisions on PR #9 (Founder, 2026-12-22): all
seven as recommended."

The Founder approved this spec, `docs/specs/coverage-notice.md`, and
ADR-0004 (Gate 1), and re-approved the amended pen and Eliquis specs, on
2026-12-22. That approval does not cover the `ozempic-tablet` product
entry, its clinical values, or the golden set. Those stay Draft /
UNVERIFIED until the Founder verifies them at Gate 2 in the data pull
request.

Still open, outside the question batch (not covered by the Founder's
message, so not recorded as answered):
- the regulatory answers (SaMD, PHI/BAA, information blocking) in
  `docs/regulatory/ozempic-tablet-storage.md`, still the Architect's
  proposals;
- the proposed update to the wrong-product threat row in
  `docs/SECURITY.md`, still pending.

**Decisions recorded (Founder, 2026-12-22):**
1. **Q1: RYBELSUS stays out.** It is not a search name; the record's
   `brand_name` is `OZEMPIC`. The storage statement still names RYBELSUS,
   because it is copied word for word.
2. **Q2: The generic name is `semaglutide`**, as printed in the Highlights
   title and on the carton. "oral semaglutide" (SPL product data, DailyMed
   title) is not a search name.
3. **Q3: One fixed coverage notice on every found answer, as app wording**
   (brand and generic searches, Eliquis included; not a data-file value).
   See `docs/specs/coverage-notice.md` and ADR-0004.
4. **Q4: The notice wording, as proposed**, exactly: "Only the products shown here are in this app. Other products with the same brand name or generic name may exist, are not covered here, and may need different storage. Check the dosage form and the label of the product you have."
5. **Q5: The pen spec's Q6 must-fix is met for generic and brand searches,
   for the trial.** The residual (the notice does not name the missing
   products: the Ozempic prefilled syringe, Wegovy, RYBELSUS) is accepted
   for the trial only. Revisiting a named list is a must-fix before any
   wider use (see "Scope boundary").
6. **Q6: Risk level 1** for this spec and `docs/specs/coverage-notice.md`.
7. **Q7: The amended pen and Eliquis specs are re-approved** (2026-12-22).

**Decisions recorded by the Architect (technical, not for the Founder
unless you disagree):**
- D1: `product_id` `ozempic-tablet`, so the pen stays `results[0]`.
- D2: `dosage_form` `tablet` (DailyMed title, SPL form code).
- D3: `storage_statement` = both Section 16 paragraphs joined with one
  space; `protect_from_moisture` = the whole second paragraph. Confirmed by
  the Founder at Gate 2 with the values.
- D4: No after-first-use keys (Section 16 has none).
- D5: `effective_from` 2026-01-30 and `label_version` "DailyMed SPL version
  14 (effective 2026-01-30); label Revised: 1/2026". The "Revised" date is
  confirmed on the DailyMed page at Gate 2.
- D6: Re-check every 30 days, as for the pen. This label was re-published
  three times in 2026 (versions 12 in February, 13 in May, 14 in August),
  and the brief flags semaglutide label changes.
- D7: Coverage notice as an envelope key plus one page line, and
  `data-product-id` on each block (ADR-0004).
- D8: Pen tests made data-driven in pull request 2; existing golden rows
  change only in the data pull request's approval commit.
- D9: The tablet record goes in already Approved in the approval commit,
  never as Draft.
- D10: The tablet golden set has a `check_product_id` column, because the
  tablet is `results[1]` for Ozempic searches, and an
  `expected_coverage_notice` column.
