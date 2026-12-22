# Spec: Ozempic (semaglutide) injection pen storage
- Status: Approved by Founder (2026-12-22) — first approved 2026-12-21; re-approved as amended 2026-12-22
- Approval scope (history): the 2026-12-21 approval covered the spec (Gate 1) only. The `ozempic-pen` product entry, its clinical values, and the golden set were approved by the Founder at Gate 2 on 2026-12-22 (data pull request PR #7).
- Track: Feature
- Data classification: Public / no PHI (unchanged; `docs/SECURITY.md`)
- Risk level: 1 — Low: a reference lookup showing public FDA label storage statements (before and after first use), with no PHI and no patient-specific calculation or recommendation.
  (charter Section 4a; confirmed by the Founder 2026-12-21, on spec PR #4, Q13)
- Depends on: `docs/specs/after-first-use-storage.md` (the contract change) and ADR-0003 (Accepted by Founder 2026-12-21); since the 2026-12-22 amendment, also `docs/specs/coverage-notice.md` (the result block attribute)

## Amendment history
- **2026-12-22, re-approved by the Founder (Wasem Gawish, PharmD,
  2026-12-22) as amended** (ozempic-tablet-storage Q7: "Re-approve the
  amended pen and Eliquis specs"). Status is Approved again. Made for
  `docs/specs/ozempic-tablet-storage.md` and `docs/specs/coverage-notice.md`.
  Once the tablets are in the data, "Ozempic" and "semaglutide" return two
  products, so every AC that assumed the pen is the only result is
  restated. Nothing about the pen's record, values, matching, or page lines
  changes.
  - New definitions: **expected results for a name**, **the pen's result**,
    **the pen's block** (below).
  - AC-1, AC-3, AC-5, AC-7, AC-8, AC-9, AC-10, AC-11, VE-1, VE-2, VE-3:
    restated with those definitions. Each test passes before and after the
    tablet record lands.
  - AC-6 and the AC-9 page checks: inside the pen's block only.
  - AC-2, AC-4, AC-12, AC-13: unchanged. AC-13 reads `results[0]`, which
    stays the pen because `ozempic-pen` sorts before `ozempic-tablet`. Any
    later product that matches "Ozempic" or "semaglutide" and sorts before
    `ozempic-pen` would need AC-13 amended.
  - The Test Author updates the pen tests in the `coverage-notice` code pull
    request, before the tablet data pull request.
  - Golden rows OZ-001, OZ-002, OZ-003, OZ-004, OZ-013, OZ-014, OZ-015
    change to `ozempic-pen;ozempic-tablet` only in the tablet data pull
    request's approval commit, with the Founder's re-verification.
  - Scope boundary and Q6: the tablets are now in their own spec. The
    must-fix status follows the Founder's answer to
    `ozempic-tablet-storage.md` Q5 (2026-12-22): met for generic and brand
    searches for the trial by the coverage notice; revisiting a named list
    of the products not covered is a must-fix before any wider use.

## Objective
Add the **OZEMPIC (semaglutide) injection pen** to the storage lookup. It
shows the label's storage before first use and after first use. This is the
brief's second trial product. It also tests the first product whose label
has more than one storage state.

**Deliberate scope change from the brief.** The brief excluded "storage
after opening or in use (for example, how long an opened pen lasts)." The
Founder's request of 2026-12-21 brings it in **for this pen only** (Q7).

## What the label covers (research, 2026-12-21; all UNVERIFIED)
Source: DailyMed, "OZEMPIC- semaglutide injection, solution," Novo Nordisk
Pharmaceutical Industries, LP:
- SET ID `adec4fd2-6858-4c99-91d4-531f5f2a2d79`;
- SPL version 20 (document `versionNumber` 20, `effectiveTime` 20260601),
  published on DailyMed 2026-06-10;
- the page's highlights read "Revised: 5/2026" (Q16);
- link: https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adec4fd2-6858-4c99-91d4-531f5f2a2d79

The label covers **two presentations with different storage**.

1. **Single-patient-use pens (with multiple weekly doses).** Section 16 How
   Supplied table (cell text as read):

   | Dose per Injection | Use For | Total Strength per Total Volume | Carton Contents | NDC |
   |---|---|---|---|---|
   | 0.25 mg / 0.5 mg | Initiation / Maintenance | 2 mg/3 mL (0.68 mg/mL) | 1 pen, 6 NovoFine® Plus needles | 0169-4181-13 |
   | 1 mg | Maintenance | 4 mg/3 mL (1.34 mg/mL) | 1 pen, 4 NovoFine® Plus needles | 0169-4130-13 |
   | 2 mg | Maintenance | 8 mg/3 mL (2.68 mg/mL) | 1 pen, 4 NovoFine® Plus needles | 0169-4772-12 |

   The "Total Strength" and "Doses per Pen" cells came through a page
   summary, not a verbatim read. They are not used by the app, and they
   are shown only to identify the pens.

   All three pens share **one** storage text in Section 16, "Recommended
   Storage Conditions for OZEMPIC." Nothing in it differs by strength.

2. **Single-dose prefilled syringes** (0.25 mg, 0.5 mg, 1 mg per 0.5 mL;
   NDCs 0169-1302-14, 0169-1305-14, 0169-1310-14). Their storage is
   different:
   - "Store the OZEMPIC prefilled syringe refrigerated at 2°C to 8°C (36°F
     to 46°F)."
   - "If needed, the syringe can be kept from 8°C to 30°C (46°F to 86°F) up
     to 28 days."
   - "Protect OZEMPIC from light."

   DailyMed's packaging table shows a marketing start date of 12/01/2030
   for NDC 0169-1310-14 (unverified; it may not be marketed yet). **Not in
   this spec** (Q6).

Not on this label: **Ozempic tablets** (oral semaglutide). They have their
own DailyMed label, shared with RYBELSUS: SET ID
`27f15fac-7d98-4114-a2ec-92494a91da98`, found by search and not opened.
**Not in this spec** (Q6).

## Decision context
- **One record, `ozempic-pen`, for all three pens** (Q5). Section 16 gives
  one storage text for every pen strength. Strengths and NDCs are out of
  scope, as they were for Eliquis. One record means "Ozempic" returns one
  pen answer, not three identical ones.
- **"Before first use" maps onto the existing as-supplied fields.** The
  label's "Prior to first use" paragraph is the unopened product's storage,
  which is exactly what `storage_statement` and its excerpts mean.
  - `storage_statement`: the "Prior to first use" paragraph.
  - `storage_temperature_range`: its temperature excerpt.
  - `do_not_freeze`: its two freezing sentences, as one contiguous
    excerpt (Q9, decided 2026-12-21).
  - `storage_excursion`, `protect_from_light`, `protect_from_moisture`:
    `null`, because that paragraph states none of them. "Must be kept in
    the original carton" is shown in the statement. It is **not**
    interpreted as a light instruction, because the label doesn't say why.
- **"After first use" uses the three optional fields**
  (`docs/specs/after-first-use-storage.md`):
  - `after_first_use_statement`: the "After first use" paragraph followed
    by the needle paragraph, joined with a single space, both word for word
    (Q8, decided 2026-12-21).
  - `after_first_use_temperature_range` and `after_first_use_duration`:
    excerpts of the first of those two paragraphs. Both are still exact
    substrings of the joined statement.
- **Name matching is unchanged.** `OZEMPIC` and `semaglutide` find this
  record. With only this record, "semaglutide" returns the pen only. It
  never implies Wegovy, the syringe, or the tablets, none of which are in
  the data (Q6).
- **All existing rules carry over to this record:**
  - approval copy (ADR-0002);
  - start-up checks;
  - freshness warning (warn, never withhold);
  - version labels;
  - no PHI, no AI;
  - values copied, never interpreted.
- **Delivery order (companion spec Q1).** This spec's record reaches
  `storage.json` only in a later data spec pull request, after the code for
  `after-first-use-storage` is on `main`. Until then, the exact record is
  written below under "Clinical content" for review.

## User stories
- As the Founder, I want to type "Ozempic" or "semaglutide" and see the
  pen's storage before first use and after first use, each clearly
  labelled, with the label link and version.
- As the Founder, I want "Wegovy," "Rybelsus," or "Ozempic tablets" to
  return "not found," so that a name that isn't in the data never shows
  this pen's storage under another product's name.
- As the Founder, I want Eliquis searches to return only Eliquis, exactly
  as approved.

## Acceptance criteria

Definitions used below (in addition to the Eliquis spec and the companion
spec):
- **The pen record**: the record in `docs/clinical/data/storage.json`
  whose `product_id` is `ozempic-pen`. Tests read its values from the file
  and never copy them into test code.
- **Pen current date**: set `fixed_clock` to the pen record's
  `effective_from`.
- **Pen date preconditions**, which tests check first and fail with a
  message naming the broken precondition:
  - the pen record's `effective_until` is `open`;
  - its `recheck_date` is at least 2 days after its `effective_from`.
- **The 15 display keys**: as defined in the companion spec.
- **Expected results for a name N** (amended 2026-12-22): the records in
  the live `storage.json` whose `brand_name` or `generic_name`, casefolded,
  equals N with surrounding whitespace removed and casefolded, ordered by
  `product_id`. Tests compute it from the file and never hard-code it.
  Before the tablet data it is `["ozempic-pen"]` for `OZEMPIC`; after, it
  is `["ozempic-pen", "ozempic-tablet"]`.
- **The pen's result** (amended 2026-12-22): the item in `results` whose
  `product_id` is `ozempic-pen`. **The pen's block**: the page's
  `<section data-product-id="ozempic-pen">` (`docs/specs/coverage-notice.md`
  R3).
- Unless an AC says otherwise, requests go to `GET /api/storage` through
  `client`, at the pen current date.

**Matching**

- AC-1 (amended 2026-12-22): When `name=OZEMPIC`:
  - HTTP 200, `status` `"found"`;
  - the `product_id`s of `results`, in order, equal the expected results
    for `OZEMPIC`, which include `ozempic-pen`;
  - each of the pen's result's 15 display keys equals the pen record's
    value exactly (JSON `null` stays `null`);
  - no approval key appears at the top level of any result.
- AC-2: When `name=semaglutide`, the response is identical to AC-1's
  except for `query`.
- AC-3 (amended 2026-12-22): Case and surrounding whitespace are ignored.
  Each of these gives the AC-1 response except for `query`, and the pen's
  result equals the pen record's 15 display keys:
  - `Ozempic`, `ozempic`, `SEMAGLUTIDE`;
  - `"  Ozempic  "`, `"\tsemaglutide\n"`.
- AC-4: Each of these returns the Eliquis spec's AC-4 `not_found`
  response:
  - `Wegovy` (same generic name, not in the data);
  - `Rybelsus` (on the Ozempic tablets label, not in the data);
  - `Ozempic tablets`, `Ozempic pen`, `semaglutide injection`, `Ozempic
    0.5 mg` (full-name matching only);
  - `Ozempik`, `semaglutid` (no fuzzy matching).
- AC-5 (amended 2026-12-22): No cross-matching:
  - `ELIQUIS` and `apixaban` each return exactly one result,
    `eliquis-tablet`;
  - `OZEMPIC` and `semaglutide` each return their expected results, which
    include `ozempic-pen` and never `eliquis-tablet`.

**What the answer shows**

- AC-6 (amended 2026-12-22: every check below is made inside the pen's
  block only, so another product's block on the same page cannot affect
  it): Page. For `GET /?name=Ozempic`, the pen's result block shows:
  - its `brand_name`, `generic_name`, and `dosage_form`;
  - `Storage statement:` followed by its `storage_statement`;
  - `Temperature:` followed by its `storage_temperature_range`;
  - `Freezing:` followed by its `do_not_freeze`;
  - `Storage after first use:`, `Temperature after first use:`, and
    `Storage period after first use:`, each followed by its value;
  - `Source:` with a link whose `href` is its `label_url`, and its
    `label_version`.

  For each of `storage_excursion`, `protect_from_light`, and
  `protect_from_moisture` that is `null`, its label (`Excursions:`,
  `Light:`, `Moisture:`) does not appear in the block.
- AC-7 (amended 2026-12-22: the pen's result, not `results[0]` with a
  count of one): The JSON is copied unchanged. The pen's result's
  `after_first_use_statement`, `after_first_use_temperature_range`, and
  `after_first_use_duration` equal the pen record's values, and none of the
  three is `null`.

**Freshness (warn, never withhold)**

In AC-8 to AC-10 (amended 2026-12-22), "`freshness`" and "the 15 display
keys" mean the pen's result's, and "the pen's block" is the page block
defined above. Other results keep their own freshness and are not checked
here.

- AC-8: At the pen current date, `freshness` is:
  - `status` `"current"`, `reasons` `[]`, `warning` `null`;
  - `last_verified`: the date in the pen record's `entry_verification`;
  - `recheck_due`, `effective_from`, `effective_until`: the pen record's
    values.
- AC-9: With `fixed_clock` set to the pen record's `recheck_date` plus 1
  day:
  - `status` is `"not_reverified"`, `reasons` `["past_recheck_date"]`;
  - `warning` is `"Not re-verified since <last_verified>."`;
  - all 15 display keys are still returned;
  - the page shows the warning inside the pen's block.

  With the clock set **on** `recheck_date`, `status` is `"current"`, and
  the pen's block shows no `Not re-verified since` text.
- AC-10: With `fixed_clock` set to the pen record's `effective_from`
  minus 1 day: `status` `"not_reverified"`, `reasons`
  `["before_effective_from"]`, and all 15 display keys still returned.

**Traceability and start-up**

- AC-11 (amended 2026-12-22): `name=OZEMPIC` writes one `storage_lookup`
  log record, with `outcome` `"found"`, `product_ids` equal to the expected
  results for `OZEMPIC`, `not_reverified_product_ids` equal to the
  `product_id`s of the results whose `freshness.status` is
  `not_reverified` in the same response, and both version labels. At the
  pen current date `ozempic-pen` is not in `not_reverified_product_ids`; at
  the pen's `recheck_date` + 1 day it is. The search term is not logged.
- AC-12: With the unmodified data file, `start_app()` starts. If the pen
  record's `entry_status` is changed to `Draft`, start-up fails with
  `entry_not_approved` (fail closed for this record too).

**Golden set**

- AC-13: Every verified row of `docs/clinical/golden_sets/ozempic-pen-storage.csv`
  gives its expected HTTP status, `status`, and product ids, in order, at
  that row's `clock`. Where the row gives them:
  - `expected_freshness_status`: equals `results[0].freshness.status`;
  - `expected_after_first_use`: `present` means the 3 optional keys equal
    the record's values and the statement is not `null`; `null` means all
    3 are `null`.

  Clock values name a record and a date field, with an optional `+1 day`
  or `-1 day`, for example `ozempic-pen.recheck_date + 1 day`. The empty
  value `-` means the clock doesn't matter (not-found or invalid rows). The
  test sets the pen current date for those rows.

## Interface contract
Unchanged from `docs/specs/eliquis-storage-lookup.md`, plus the three
`ProductResult` keys and page lines from
`docs/specs/after-first-use-storage.md`. There are no new routes, fields,
fixtures, or error codes.
- **Fixtures:** `client`, `fixed_clock`, `start_app`, `caplog`.
- **Version fields:** `code_version`, `clinical_data_version`, as before.
- **Approved data file:** `docs/clinical/data/storage.json`. After the data
  pull request, `records` holds:
  - `eliquis-tablet` as `records[0]`, unchanged (the Eliquis AC-18 tests
    change `records[0]`);
  - `ozempic-pen` as `records[1]`.

  `field_entries` gains copies for the 3 optional keys. (Amended
  2026-12-22: later products, starting with `ozempic-tablet`, are appended
  after `ozempic-pen`; `records[0]` and `records[1]` do not move. The
  envelope's `coverage_notice` and the block's `data-product-id` come from
  `docs/specs/coverage-notice.md`.)

## Clinical content
All values are **Draft / UNVERIFIED**. Each is copied from the label named
above. The verbatim text and reading notes are under "Source notes" in
`DATA_DICTIONARY.md`.

| Entry | Kind | Proposed value for ozempic-pen |
|---|---|---|
| ozempic-pen | Product entry | Label: DailyMed SET ID adec4fd2-6858-4c99-91d4-531f5f2a2d79, SPL version 20, effective 2026-06-01, "Revised: 5/2026"; effective from 2026-06-01, until open; re-check every 30 days, next = 30 days after the Founder's approval in the data pull request (Q10). The dictionary row holds a provisional date, 2027-01-20, only because the validator requires a date in that cell |
| product_id | Field | `ozempic-pen` |
| brand_name | Field | `OZEMPIC` |
| generic_name | Field | `semaglutide` |
| dosage_form | Field | `injection, solution` |
| storage_statement | Field | `Prior to first use, the OZEMPIC pen should be stored in a refrigerator between 2°C to 8°C (36°F to 46°F). Do not store in the freezer or directly adjacent to the refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen. OZEMPIC must be kept in the original carton until time of administration.` |
| storage_temperature_range | Field | `2°C to 8°C (36°F to 46°F)` |
| storage_excursion | Field | `null` (the paragraph states none) |
| do_not_freeze | Field | `Do not store in the freezer or directly adjacent to the refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen.` (an exact contiguous substring of storage_statement; Q9) |
| protect_from_light | Field | `null` (the paragraph states none) |
| protect_from_moisture | Field | `null` (the paragraph states none) |
| after_first_use_statement | Field | `After first use of the OZEMPIC pen, the pen can be stored for 56 days at controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F). Do not freeze. Keep the pen cap on when not in use. OZEMPIC should be protected from excessive heat and sunlight. Always remove and safely discard the needle after each injection and store the OZEMPIC pen without an injection needle attached. Always use a new needle for each injection.` (two label paragraphs joined with one space; Q8) |
| after_first_use_temperature_range | Field | `controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F)` |
| after_first_use_duration | Field | `56 days` |
| label_url | Field | `https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adec4fd2-6858-4c99-91d4-531f5f2a2d79` |
| label_version | Field | `DailyMed SPL version 20 (effective 2026-06-01); label Revised: 5/2026` |

**The exact record for the data pull request.** It goes into
`storage.json` as `records[1]`. Its approval copy is updated to match the
dictionary at that time:

```json
{
  "product_id": "ozempic-pen",
  "brand_name": "OZEMPIC",
  "generic_name": "semaglutide",
  "dosage_form": "injection, solution",
  "storage_statement": "Prior to first use, the OZEMPIC pen should be stored in a refrigerator between 2°C to 8°C (36°F to 46°F). Do not store in the freezer or directly adjacent to the refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen. OZEMPIC must be kept in the original carton until time of administration.",
  "storage_temperature_range": "2°C to 8°C (36°F to 46°F)",
  "storage_excursion": null,
  "do_not_freeze": "Do not store in the freezer or directly adjacent to the refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen.",
  "protect_from_light": null,
  "protect_from_moisture": null,
  "after_first_use_statement": "After first use of the OZEMPIC pen, the pen can be stored for 56 days at controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F). Do not freeze. Keep the pen cap on when not in use. OZEMPIC should be protected from excessive heat and sunlight. Always remove and safely discard the needle after each injection and store the OZEMPIC pen without an injection needle attached. Always use a new needle for each injection.",
  "after_first_use_temperature_range": "controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F)",
  "after_first_use_duration": "56 days",
  "label_url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adec4fd2-6858-4c99-91d4-531f5f2a2d79",
  "label_version": "DailyMed SPL version 20 (effective 2026-06-01); label Revised: 5/2026",
  "entry_status": "Draft",
  "entry_verification": "UNVERIFIED",
  "effective_from": "2026-06-01",
  "effective_until": "open",
  "recheck_date": "<the Founder's approval date in the data pull request + 30 days, YYYY-MM-DD>"
}
```

The `recheck_date` above is a placeholder rule, not a value (Q10). In the
data pull request:
- it is set to the Founder's approval date plus 30 days;
- the dictionary row's provisional date is replaced with the same date;
- `entry_status` and `entry_verification` are updated to match the
  dictionary.

Checks done on this record:
- `storage_temperature_range` and `do_not_freeze` are exact substrings of
  `storage_statement`;
- `after_first_use_temperature_range` and `after_first_use_duration` are
  exact substrings of the joined `after_first_use_statement`.

The same pull request adds these to `field_entries`, each copying its
dictionary row:
- `after_first_use_statement`;
- `after_first_use_temperature_range`;
- `after_first_use_duration`.

**The same data pull request also changes the Eliquis golden set.** Row
GS-013 (`Ozempic`) changes from `not_found` to `found` with
`ozempic-pen`, as the row itself anticipated. The Founder re-verifies it.

With that row, the Eliquis golden-set test checks the pen's freshness at
the Eliquis current date (2026-08-17). It is `current` there, because the
pen's `effective_from` (2026-06-01) is on or before 2026-08-17, and its
re-check date (30 days after an approval in late 2026 or later) is after
it. That holds as long as the pen's re-check date stays on or after
2026-08-17.

**When a value is past its re-check date or outside its effective dates:**
the app shows "Not re-verified since [date]" in the pen's block and still
shows every value, before and after first use (AC-9, AC-10). Values whose
copied approval is not Approved are never served: the app does not start
(AC-12).

## Applicable skills
- `clinical-schema-integrity`: applies. A new record must pass every
  start-up rule, including the companion spec's group and excerpt rules.
- `clinical-testing-strategy`: applies. New acceptance and golden-set
  coverage for a real record.
- `clinical-state-machines`: not applicable.
- `clinical-access-control`: not applicable.
- `clinical-concurrency`: not applicable.
- `clinical-dependency-resilience`: not applicable.
- `clinical-interop-standards`: not applicable.
- `clinical-hipaa-safeguards`: not applicable (no PHI).

## Constraints and non-negotiables in play
- **Clinical values only from approved data files.** No Ozempic text in
  code.
- **New data source:** a second FDA label feeds a user-facing value. That
  is an escalation by definition, so it is approved here.
- **The data reaches `storage.json` only after the companion code is on
  `main`** (companion Q1).
- **This spec needs no app code change.** If the Test Author's tests in
  pull request 4 fail against the merged code, that is a real defect. The
  Engineer fixes it in that pull request.
- **No new dependency. No AI.**

## Verification expectation
- VE-1 (amended 2026-12-22): Wrong product never shown. Every AC-4 name
  returns `not_found`, and every AC-5 search returns exactly its expected
  results (Eliquis names only `eliquis-tablet`; Ozempic names never
  `eliquis-tablet`).
- VE-2 (amended 2026-12-22): Values come from the data file. With
  `start_app`, replace the pen record's `after_first_use_duration` with
  another exact excerpt of its `after_first_use_statement` (for example
  `15°C to 30°C`). The pen's result and the pen's block show the new
  excerpt.
- VE-3 (amended 2026-12-22): Eliquis unchanged. The full Eliquis
  acceptance suite passes with the pen record present. AC-5 and AC-8 are as
  amended (AC-8's test data keeps only the `field_entries` its records
  use). For GS-013, the test reads the row's `expected_product_ids` (it
  does not hard-code `ozempic-pen`), checks that they equal the expected
  results for the row's `input_name` and the response, and checks the
  pen's result and its freshness. `records[0]` is `eliquis-tablet` and
  `records[1]` is `ozempic-pen`; later products are appended after them.

## Scope boundary
- In scope: one pen record covering all three pen presentations, storage
  before and after first use, the golden set, and Eliquis GS-013.
- Out of scope:
  - Ozempic single-dose prefilled syringes;
  - Ozempic tablets;
  - Wegovy and Rybelsus;
  - strengths, NDCs, and doses;
  - Medication Guide and Instructions for Use storage wording;
  - excursion advice;
  - travel guidance;
  - every other exclusion in the brief.
- Deferred: Ozempic tablets, in their own spec (Q6). Amended 2026-12-22:
  now `docs/specs/ozempic-tablet-storage.md`, with the coverage notice in
  `docs/specs/coverage-notice.md`.
- Accepted for the trial only (Q6, Founder 2026-12-21): "Ozempic" and
  "semaglutide" return only the pen, while the prefilled syringe, Ozempic
  tablets, and Wegovy are not in the data.
  - Must-fix before any wider use: a generic-name search must not show one brand's storage without making clear that other products with that generic name are not covered.
  - Status (amended 2026-12-22, Founder decision ozempic-tablet-storage
    Q5): met for generic and brand searches, for the trial, by the coverage
    notice (`docs/specs/coverage-notice.md`). Must-fix before any wider
    use: revisit a named list of the products that are not covered.

## Regulatory checklist
These are the Founder's answers (Wasem Gawish, PharmD, 2026-12-21),
accepting the Architect's proposals (Q15). They are recorded in
`docs/regulatory/ozempic-pen-storage.md`.
- **SaMD: not a device function.**
  - Checked against FDA's *Clinical Decision Support Software* final
    guidance (docket FDA-2017-D-6569; January 6, 2026, re-issued January
    29, 2026). No newer version was found on 2026-12-21.
  - The in-use period ("56 days") is general labeling text, the same for
    every patient. The app takes no patient data and computes no date or
    discard time. It shows the label's words and source.
- **PHI / BAA: not applicable.** No patient data, and the search term is
  not logged.
- **Information blocking: not applicable.** No electronic health
  information. Stale values are shown with a warning. Unapproved public
  reference data is not served.

## Review focus
1. **Verbatim text:** every value must be a character-for-character copy
   of the label. Watch especially:
   - the degree signs;
   - "between 2°C to 8°C";
   - "controlled room temperature 15°C";
   - spaces where the label breaks paragraphs.
2. **Wrong-product risk:** any path where "semaglutide" or "Ozempic" could
   return text from another product, or where "Wegovy" matches.
3. **Interpretation creep:** for example, turning the carton sentence into
   a light instruction, or computing a discard date from "56 days."
4. **Delivery order:** this record must not appear in `storage.json`
   before the companion code is on `main`.
5. **Spec gaps:** anything a test couldn't be written from.

## Open questions for the Founder
None remain in this pull request. The Founder decided Q5 to Q15 on
2026-12-21, on spec PR #4 (Q1 to Q4 are in
`docs/specs/after-first-use-storage.md`). Q16 is deferred to the data pull
request.

The Founder approved this spec (Gate 1) on 2026-12-21: "I approve, as
Founder, 2026-12-21." That approval does not cover the `ozempic-pen`
product entry, its clinical values, or the golden set. Those stay Draft /
UNVERIFIED until the Founder verifies them at Gate 2 in the data pull
request (Q12).

**Decisions recorded (Founder, 2026-12-21):**
- **Q5: one record, `ozempic-pen`,** for all three pens. Section 16 gives
  one storage text for every pen strength.
- **Q6: pen only, accepted for the trial.** "Ozempic" and "semaglutide"
  return only the pen. The prefilled syringe (same label), Ozempic tablets
  (own label, next spec), and Wegovy are not in the data. Recorded word for
  word in the scope boundary and in `docs/regulatory/ozempic-pen-storage.md`:
  "Must-fix before any wider use: a generic-name search must not show one brand's storage without making clear that other products with that generic name are not covered."
- **Q7: confirmed.** After-first-use storage is in scope for this pen only.
  The brief's other exclusions stand.
- **Q8: the needle paragraph is included.** `after_first_use_statement` is
  the "After first use" paragraph followed by the needle paragraph, joined
  with a single space, both word for word. The two excerpt fields still
  appear inside it.
- **Q9: two sentences.** `do_not_freeze` = "Do not store in the freezer or
  directly adjacent to the refrigerator cooling element. Do not freeze
  OZEMPIC and do not use OZEMPIC if it has been frozen." It is an exact
  contiguous substring of `storage_statement`.
- **Q10: re-check every 30 days.**
  - The next re-check date is 30 days after the Founder's approval in the
    data pull request.
  - Every AC and golden-set row is stated relative to the pen record's
    `recheck_date`, so none depends on the date chosen.
  - The dictionary row carries a provisional 2027-01-20 only because the
    validator requires a date. It is replaced in the data pull request.
- **Q11: agreed.** The Eliquis spec is amended as proposed in this pull
  request:
  - AC-5 uses `Wegovy` and `Rybelsus` instead of `Ozempic` and
    `semaglutide`;
  - AC-18 allows the optional keys;
  - the interface notes the three `null` keys;
  - GS-013 changes in the data pull request;
  - added after Codex round 2: AC-8's test data keeps only the
    `field_entries` its records use. The Test Author updates the AC-5 and
    AC-8 tests in pull request 2.
- **Q12: agreed.**
  - The three field definitions were approved in this pull request
    (Gate 2, Founder 2026-12-21).
  - The pen's values and this golden set are verified in the data pull
    request.
- **Q13: risk level 1, confirmed.**
- **Q14: page labels agreed.** `Storage after first use:`, `Temperature
  after first use:`, `Storage period after first use:`.
- **Q15: regulatory answers agreed** for both specs (Wasem Gawish, PharmD,
  2026-12-21, accepting the Architect's proposals).

**Deferred to the data pull request:**
- **Q16: final wording.** The Founder's Gate 2 check covers:
  - "Revised: 5/2026" and the SPL effective date 2026-06-01;
  - that the four "Prior to first use" sentences are one paragraph;
  - the plain space in "controlled room temperature 15°C";
  - the degree signs;
  - the single space joining the after-first-use and needle paragraphs.

  These were read through a summarizing web tool.
- **Q10: the concrete `recheck_date`.**

**`[rules]` items for the Founder:** none required.

**Process finding for the trial** (the Founder's call, not blocking): the
charter's feature flow assumes a spec pull request can carry its data. Once
an app exists, a data change that needs a code change cannot, because:
- spec pull requests run the full test suite;
- golden-set failures can't be overridden;
- the guard needs the golden set verified before the code pull request.

The four-step order above is the workaround. The charter or
`/new-feature` may want a sentence on it.
