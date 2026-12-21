# Spec: Ozempic (semaglutide) injection pen storage
- Status: Draft
- Track: Feature
- Data classification: Public / no PHI (unchanged; `docs/SECURITY.md`)
- Risk level: 1 — Low: a reference lookup showing public FDA label storage statements (before and after first use), with no PHI and no patient-specific calculation or recommendation.
  (charter Section 4a; Architect proposes, Founder confirms)
- Depends on: `docs/specs/after-first-use-storage.md` (the contract change) and ADR-0003 (Proposed)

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
  - `do_not_freeze`: its do-not-freeze sentence (Q9).
  - `storage_excursion`, `protect_from_light`, `protect_from_moisture`:
    `null`, because that paragraph states none of them. "Must be kept in
    the original carton" is shown in the statement. It is **not**
    interpreted as a light instruction, because the label doesn't say why.
- **"After first use" uses the three optional fields**
  (`docs/specs/after-first-use-storage.md`):
  - `after_first_use_statement`: the "After first use" paragraph.
  - `after_first_use_temperature_range` and `after_first_use_duration`:
    excerpts of it.
  - The needle paragraph is not included (Q8).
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
- Unless an AC says otherwise, requests go to `GET /api/storage` through
  `client`, at the pen current date.

**Matching**

- AC-1: When `name=OZEMPIC`:
  - HTTP 200, `status` `"found"`;
  - exactly one result, `product_id` `"ozempic-pen"`;
  - each of the 15 display keys equals the pen record's value exactly
    (JSON `null` stays `null`);
  - no approval key appears at the top level of the result.
- AC-2: When `name=semaglutide`, the response is identical to AC-1's
  except for `query`.
- AC-3: Case and surrounding whitespace are ignored. Each of these gives
  the AC-1 result:
  - `Ozempic`, `ozempic`, `SEMAGLUTIDE`;
  - `"  Ozempic  "`, `"\tsemaglutide\n"`.
- AC-4: Each of these returns the Eliquis spec's AC-4 `not_found`
  response:
  - `Wegovy` (same generic name, not in the data);
  - `Rybelsus` (on the Ozempic tablets label, not in the data);
  - `Ozempic tablets`, `Ozempic pen`, `semaglutide injection`, `Ozempic
    0.5 mg` (full-name matching only);
  - `Ozempik`, `semaglutid` (no fuzzy matching).
- AC-5: No cross-matching:
  - `ELIQUIS` and `apixaban` each return exactly one result,
    `eliquis-tablet`;
  - `OZEMPIC` and `semaglutide` never include `eliquis-tablet`.

**What the answer shows**

- AC-6: Page. For `GET /?name=Ozempic`, the pen's result block shows:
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
- AC-7: The JSON is copied unchanged. `results[0].after_first_use_statement`,
  `after_first_use_temperature_range`, and `after_first_use_duration` equal
  the pen record's values, and none of the three is `null`.

**Freshness (warn, never withhold)**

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

  With the clock set **on** `recheck_date`, `status` is `"current"`.
- AC-10: With `fixed_clock` set to the pen record's `effective_from`
  minus 1 day: `status` `"not_reverified"`, `reasons`
  `["before_effective_from"]`, and all 15 display keys still returned.

**Traceability and start-up**

- AC-11: `name=OZEMPIC` writes one `storage_lookup` log record, with
  `outcome` `"found"`, `product_ids` `["ozempic-pen"]`, and both version
  labels. The search term is not logged.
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

  `field_entries` gains copies for the 3 optional keys.

## Clinical content
All values are **Draft / UNVERIFIED**. Each is copied from the label named
above. The verbatim text and reading notes are under "Source notes" in
`DATA_DICTIONARY.md`.

| Entry | Kind | Proposed value for ozempic-pen |
|---|---|---|
| ozempic-pen | Product entry | Label: DailyMed SET ID adec4fd2-6858-4c99-91d4-531f5f2a2d79, SPL version 20, effective 2026-06-01, "Revised: 5/2026"; effective from 2026-06-01, until open; re-check every 30 days, next 2027-01-20 (Q10) |
| product_id | Field | `ozempic-pen` |
| brand_name | Field | `OZEMPIC` |
| generic_name | Field | `semaglutide` |
| dosage_form | Field | `injection, solution` |
| storage_statement | Field | `Prior to first use, the OZEMPIC pen should be stored in a refrigerator between 2°C to 8°C (36°F to 46°F). Do not store in the freezer or directly adjacent to the refrigerator cooling element. Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen. OZEMPIC must be kept in the original carton until time of administration.` |
| storage_temperature_range | Field | `2°C to 8°C (36°F to 46°F)` |
| storage_excursion | Field | `null` (the paragraph states none) |
| do_not_freeze | Field | `Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen.` |
| protect_from_light | Field | `null` (the paragraph states none) |
| protect_from_moisture | Field | `null` (the paragraph states none) |
| after_first_use_statement | Field | `After first use of the OZEMPIC pen, the pen can be stored for 56 days at controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F). Do not freeze. Keep the pen cap on when not in use. OZEMPIC should be protected from excessive heat and sunlight.` |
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
  "do_not_freeze": "Do not freeze OZEMPIC and do not use OZEMPIC if it has been frozen.",
  "protect_from_light": null,
  "protect_from_moisture": null,
  "after_first_use_statement": "After first use of the OZEMPIC pen, the pen can be stored for 56 days at controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F). Do not freeze. Keep the pen cap on when not in use. OZEMPIC should be protected from excessive heat and sunlight.",
  "after_first_use_temperature_range": "controlled room temperature 15°C to 30°C (59°F to 86°F) or in a refrigerator 2°C to 8°C (36°F to 46°F)",
  "after_first_use_duration": "56 days",
  "label_url": "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=adec4fd2-6858-4c99-91d4-531f5f2a2d79",
  "label_version": "DailyMed SPL version 20 (effective 2026-06-01); label Revised: 5/2026",
  "entry_status": "Draft",
  "entry_verification": "UNVERIFIED",
  "effective_from": "2026-06-01",
  "effective_until": "open",
  "recheck_date": "2027-01-20"
}
```

The same pull request adds these to `field_entries`, each copying its
dictionary row:
- `after_first_use_statement`;
- `after_first_use_temperature_range`;
- `after_first_use_duration`.

**The same data pull request also changes the Eliquis golden set.** Row
GS-013 (`Ozempic`) changes from `not_found` to `found` with
`ozempic-pen`, as the row itself anticipated. The Founder re-verifies it.

With that row, the Eliquis golden-set test checks the pen's freshness at
the Eliquis current date (2026-08-17). It is `current` there, because
2026-06-01 ≤ 2026-08-17 ≤ 2027-01-20. If the pen's re-check date is ever
earlier than 2026-08-17, that row fails. This is noted for the Test
Author's `[OWNER]` question, if it arises.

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
- VE-1: Wrong product never shown. Every AC-4 name returns `not_found`,
  and every AC-5 search returns only its own product.
- VE-2: Values come from the data file. With `start_app`, replace the pen
  record's `after_first_use_duration` with another exact excerpt of its
  `after_first_use_statement` (for example `15°C to 30°C`). The JSON and
  the page show the new excerpt.
- VE-3: Eliquis unchanged. The full Eliquis acceptance suite passes with
  the pen record present. AC-5 is as amended, and GS-013 is as changed in
  the data pull request.

## Scope boundary
- In scope: one pen record covering all three pen presentations, storage
  before and after first use, the golden set, and Eliquis GS-013.
- Out of scope:
  - Ozempic single-dose prefilled syringes;
  - Ozempic tablets;
  - Wegovy and Rybelsus;
  - strengths, NDCs, and doses;
  - the needle paragraph (Q8);
  - Medication Guide and Instructions for Use storage wording;
  - excursion advice;
  - travel guidance;
  - every other exclusion in the brief.
- Deferred: Ozempic tablets, in their own spec (Q6).

## Regulatory checklist
Proposed answers. The Founder's answers are pending. Recorded in
`docs/regulatory/ozempic-pen-storage.md`.
- **SaMD:** proposed not a device function.
  - Checked against FDA's *Clinical Decision Support Software* final
    guidance (docket FDA-2017-D-6569; January 6, 2026, re-issued January
    29, 2026). No newer version was found on 2026-12-21.
  - The in-use period ("56 days") is general labeling text, the same for
    every patient. The app takes no patient data and computes no date or
    discard time. It shows the label's words and source.
- **PHI / BAA:** proposed not applicable. No patient data, and the search
  term is not logged.
- **Information blocking:** proposed not applicable. No electronic health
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
Q1 to Q4 are in `docs/specs/after-first-use-storage.md`. Every question
below has a proposed answer and a reason.

- **Q5: One record for all three pens, or one per pen?**
  - **Proposed:** one record, `ozempic-pen`.
  - **Reason:** Section 16 gives one storage text for every pen strength,
    and strengths and NDCs are out of scope. Three records would return
    three identical answers for "Ozempic."
- **Q6: "Ozempic" and "semaglutide" will return only the pen, while two
  other Ozempic products exist** (the prefilled syringe on this label, and
  the tablets on their own label). Wegovy is another semaglutide product.
  - **Proposed:** accept this for the trial, add the tablets in the next
    spec, and leave the syringe out until it is marketed.
  - **Reason:**
    - The result block always shows the brand, generic, and dosage form.
      The pen's own statements say "the OZEMPIC pen." So a reader sees
      which product the answer is for.
    - The tablets' dosage form ("tablet") will tell the two apart when the
      tablets are added. That is the brief's planned hardest case.
    - The syringe shares the brand, generic, and dosage form
      (`injection, solution`). Adding it would need a presentation field
      to tell the pen and syringe apart, which is a new contract change.
      DailyMed shows a marketing start in 2030 for one syringe NDC
      (unverified).
  - **Alternatives:**
    - (a) A "not in this app's data" notice on Ozempic results. This
      needs a new data mechanism with its own approved, re-checked text.
    - (b) Add the tablets in this spec. That is more scope, and needs a
      second label to verify.
  - **Residual risk:** someone holding a syringe or Wegovy pen who types
    "semaglutide" sees pen storage, labelled OZEMPIC, injection, solution.
    For a single-user trial this is acceptable. It must be revisited
    before any wider use.
- **Q7: Scope change.** Storage after first use was excluded by the brief.
  - **Proposed:** bring it in for this pen only.
  - **Reason:** the Founder asked for it. The brief's other exclusions
    stand: after mixing, travel, and excursion advice.
- **Q8: The needle paragraph** ("Always remove and safely discard the
  needle after each injection and store the OZEMPIC pen without an
  injection needle attached. Always use a new needle for each
  injection.").
  - **Proposed:** leave it out of `after_first_use_statement`.
  - **Reason:** it is a separate paragraph that is mostly about needle
    handling. Including it would join two paragraphs into one string.
  - **Alternative:** include it. Its first sentence does give a storage
    condition (no needle attached).
- **Q9: The `do_not_freeze` excerpt.**
  - **Proposed:** the single sentence "Do not freeze OZEMPIC and do not use
    OZEMPIC if it has been frozen."
  - **Alternative:** also include the sentence before it ("Do not store in
    the freezer or directly adjacent to the refrigerator cooling
    element."), as one contiguous excerpt.
  - Either way, both sentences are shown in the storage statement.
- **Q10: Re-check cadence.**
  - **Proposed:** every 30 days, next 2027-01-20.
  - **Reason:** this label had three versions in 2026 (18 in January, 19 in
    May, 20 in June). The brief flags semaglutide labeling changes.
  - Note: the weekly check alerts 14 days ahead, so it warns from
    2027-01-06. If the Founder approves later than 2026-12-21, move the
    date so it is 30 days after approval.
- **Q11: Eliquis spec amendment.**
  - **Proposed:** made in this pull request.
    - AC-5 replaces `Ozempic` and `semaglutide` with `Wegovy` and
      `Rybelsus`. Both are names the brief excludes and the data will
      never hold.
    - AC-18's key rules allow the companion spec's optional keys.
    - The Interface contract notes the three `null` keys.
  - The Eliquis spec's Status is back to Draft until the Founder
    re-approves it. GS-013 is **not** changed in this pull request,
    because it stays true until the pen record lands. It changes in the
    data pull request.
  - **Reason:** the Test Author must update the Eliquis AC-5 test (which
    TEST_AUTHOR.md allows) in the companion code pull request, before the
    data makes "Ozempic" found.
- **Q12: When to approve the Ozempic values (Gate 2).**
  - **Proposed:**
    - The three field definitions are approved in this pull request, so
      the companion code can use them.
    - The `ozempic-pen` product entry and this golden set are approved in
      the data pull request, which is when the values go live.
  - **Reason:** the re-check clock then starts when the values are served.
  - **Alternative:** approve everything now, and update the re-check date
    in the data pull request.
- **Q13: Risk level 1** for this spec. Please confirm.
- **Q14: Page labels.**
  - **Proposed:** `Storage after first use:`, `Temperature after first
    use:`, and `Storage period after first use:`.
  - The as-supplied lines keep their approved labels (`Storage
    statement:`, `Temperature:`). The pen's statement itself begins "Prior
    to first use."
- **Q15: Regulatory answers.** Please confirm or change the three proposed
  answers above.
- **Q16: Label version text.** "Revised: 5/2026" was read from the label
  highlights, and the SPL is effective 2026-06-01.
  - Please confirm both against the label.
  - Please also confirm that the four "Prior to first use" sentences are
    one paragraph.
  - Please confirm that "controlled room temperature 15°C to 30°C" has a
    plain space and no punctuation between "temperature" and "15°C".
  - These were read through a summarizing web tool.

**`[rules]` items for the Founder:** none required.

**Process finding for the trial** (the Founder's call, not blocking): the
charter's feature flow assumes a spec pull request can carry its data. Once
an app exists, a data change that needs a code change cannot, because:
- spec pull requests run the full test suite;
- golden-set failures can't be overridden;
- the guard needs the golden set verified before the code pull request.

The four-step order above is the workaround. The charter or
`/new-feature` may want a sentence on it.
