# Spec: Coverage notice and identifiable result blocks (contract change)
- Status: Approved by Founder (2026-12-22)
- Track: Feature
- Data classification: Public / no PHI (unchanged; `docs/SECURITY.md`)
- Risk level: 1 — Low: fixed, non-product-specific wording on a public reference lookup, plus a page attribute; no PHI and no patient-specific calculation or recommendation.
  (charter Section 4a; confirmed by the Founder 2026-12-22, on spec PR #9: Q6 in `docs/specs/ozempic-tablet-storage.md`)
- Decision record: ADR-0004 (Accepted by Founder 2026-12-22)
- Companion: `docs/specs/ozempic-tablet-storage.md` (the data). This spec
  has no clinical values.

## Objective
Meet the Founder's Q6 must-fix before a second semaglutide product
arrives: "Must-fix before any wider use: a generic-name search must not show one brand's storage without making clear that other products with that generic name are not covered."

Every `found` answer says, in fixed words, that only the products shown
are covered. The notice names no product, so it cannot go stale.

Also, give each result block on the page a stable `data-product-id`, so
that each product's page tests check only its own block. Without it,
every product added to the data can break another product's page tests.

## Requirements
- R1: Every `found` answer from `GET /api/storage` has the envelope key
  `coverage_notice`, equal to the **coverage notice text** below.
  `not_found` and `invalid_input` answers have `coverage_notice` `null`.
- R2: Every found page shows the coverage notice text once, in a `<p>`
  element with `id="coverage-notice"`, outside every result block and
  before the first one. Pages that are not found, invalid, or have no
  `name` do not show it.
- R3: Each result block is a `<section>` element with a `data-product-id`
  attribute equal to that result's `product_id`. One block per result, in
  `results` order. Everything the approved specs place "in the result" or
  "in the product's block" (AC-9, AC-10, AC-12 warning, `Last verified:`,
  the after-first-use lines) is inside that element.
- R4: Nothing else changes:
  - `ProductResult` keys (the 15 display keys plus `freshness`);
  - the log record keys and values (the notice is not logged);
  - routes, error codes, matching, freshness, start-up checks;
  - the data file and the data dictionary.
- R5: The notice is fixed app wording from this spec. It is not read from
  the data file, and it is the same whatever the data holds (ADR-0004).

**Coverage notice text** (Founder decision Q4, 2026-12-22, in
`docs/specs/ozempic-tablet-storage.md`: "The notice wording as proposed"):

> Only the products shown here are in this app. Other products with the same brand name or generic name may exist, are not covered here, and may need different storage. Check the dosage form and the label of the product you have.

One line, exactly as above, with single spaces. It contains no colon, and
none of the page labels (`Storage statement:`, `Temperature:`,
`Excursions:`, `Freezing:`, `Light:`, `Moisture:`, `Source:`,
`Last verified:`, the after-first-use labels), and not the text
`Not re-verified since`. So no existing label-based page check can match
it by accident.

## Out of scope
- Naming the products that are not covered (ADR-0004, alternative B).
  Accepted for the trial only (Q5, Founder 2026-12-22). Must-fix before any
  wider use: revisit a named list of the products that are not covered.
- Any change to which products match a name.
- A notice on not-found answers. The not-found message already says
  nothing was found.
- Styling beyond what is needed to show the text.

## Acceptance criteria

Definitions:
- **Notice text**: the coverage notice text above, character for
  character. Tests may hold it as a literal. It is app wording, not a
  clinical value.
- **Eliquis-only file**: as defined in `docs/specs/after-first-use-storage.md`
  (the live `storage.json`, records filtered to `eliquis-tablet`,
  `field_entries` filtered to the 17 data keys). Used where an AC needs
  data that does not change when products are added.
- Unless an AC says otherwise, requests use `client`, with `fixed_clock`
  set to the `eliquis-tablet` record's `effective_from`.

- [ ] AC-1: `name=ELIQUIS` and `name=apixaban` each return `found` with
  `coverage_notice` equal to the notice text.
- [ ] AC-2: For every name that the live data file matches by brand or
  generic name, the answer has `coverage_notice` equal to the notice text.
  The test reads the names from the live file (each record's `brand_name`
  and `generic_name`), so it covers later products without change.
- [ ] AC-3: `coverage_notice` is `null` for:
  - `not_found`: `warfarin`;
  - `invalid_input`: `name` absent, `name=`, and 101 characters.

  In each case the envelope still contains the `coverage_notice` key.
- [ ] AC-4: The notice does not depend on data. With `start_app` and the
  Eliquis-only file, `name=ELIQUIS` returns the same `coverage_notice` as
  AC-1.
- [ ] AC-5: Page, found (`GET /?name=Eliquis`):
  - the HTML has exactly one element with `id="coverage-notice"`, a `<p>`
    whose text (whitespace collapsed) equals the notice text;
  - the notice text occurs exactly once in the visible text;
  - that element is before the first `<section data-product-id=...>` in
    the HTML and inside none of them.
- [ ] AC-6: Page, not found (`GET /?name=warfarin`), invalid
  (`GET /?name=`), and no name (`GET /`): no element with
  `id="coverage-notice"`, and the notice text does not appear.
- [ ] AC-7: Result blocks. For `GET /?name=Eliquis`:
  - exactly one `<section>` with a `data-product-id` attribute, whose
    value is `eliquis-tablet`;
  - it contains the brand name, generic name, dosage form,
    `Storage statement:`, `Temperature:`, `Source:` and its link, and
    `Last verified:`.

  With `start_app` and the AC-8 two-record file from
  `docs/specs/eliquis-storage-lookup.md` (`eliquis-tablet` and
  `test-copy-a`), `GET /?name=apixaban` has exactly two such sections, with
  `data-product-id` `eliquis-tablet` then `test-copy-a`, matching the JSON
  `results` order.
- [ ] AC-8: The freshness warning is inside its own block. With `start_app`,
  the AC-8 two-record file, and only `test-copy-a`'s `recheck_date` changed
  to the day before the current date: `GET /?name=apixaban` shows
  `Not re-verified since` inside the `test-copy-a` section and not inside
  the `eliquis-tablet` section.
- [ ] AC-9: Nothing else changes.
  - Each `ProductResult` still has exactly the 15 display keys plus
    `freshness`.
  - The `storage_lookup` log record still has exactly its 7 keys, and the
    notice text appears in no log record.
  - The approved acceptance suites pass, with the test updates listed
    under "Test plan" (made in the same pull request).
- [ ] AC-10: The notice is escaped like every other value. The page HTML
  contains no unescaped `<` or `>` from it (the text has none), and no
  template marks it safe.

## Test plan
- **New acceptance tests** (Test Author): AC-1 to AC-10, in
  `tests/acceptance/test_coverage_notice.py`.
- **Updates to approved acceptance tests, in the same code pull request**
  (Test Author; each is an amendment approved with this spec pull request):
  - `tests/acceptance/test_ozempic_pen_storage.py`: the pen spec's amended
    AC-1, AC-3, AC-5, AC-6, AC-7, AC-8, AC-9 (both tests), AC-10, AC-11,
    VE-1, VE-2, VE-3. Each now uses the **expected results for a name**
    (defined in the amended pen spec): it reads the live data file, picks
    the pen's result by `product_id` and the pen's page block by
    `data-product-id`, and never assumes the pen is the only Ozempic
    product. They pass before and after the tablet data lands.
  - `tests/acceptance/TRACEABILITY.md`: updated rows.
  - No Eliquis or after-first-use test needs a change for this spec. They
    pass with the new envelope key (none checks the envelope's exact key
    set) and with one more line on the page (none of their label checks
    can match the notice text).
- **Unit tests** (Engineer): the envelope key on each status; the template
  renders the notice only for `found`; the block attribute.
- **Failure paths:** not-found and invalid answers carry `null`; the page
  shows no notice; an empty `results` list never renders a block.
- No data integrity concerns: read-only, no side effects.

## Interface contract
Additive changes to `docs/specs/eliquis-storage-lookup.md` (amended there):

`GET /api/storage` envelope gains one key:

```json
{
  "query": "string | null",
  "status": "found | not_found | invalid_input",
  "results": [ProductResult],
  "coverage_notice": "string (found) | null (not_found, invalid_input)",
  "message": "string | null",
  "error": "name_required | name_empty | name_too_long | null",
  "code_version": "string",
  "clinical_data_version": "string"
}
```

Key order in JSON is not part of the contract.

Page (found):

```html
<p id="coverage-notice">[notice text]</p>
<section class="result" data-product-id="eliquis-tablet"> ... </section>
```

- Fixtures: `client`, `fixed_clock`, `start_app`, `caplog`. No new fixture.
- Version fields: `code_version`, `clinical_data_version`, unchanged.
- Approved data files: unchanged. This spec reads none of them directly.

## Clinical content
None. The notice is fixed wording that names no product, drug, strength,
or storage fact (ADR-0004). No data dictionary change. Its wording is
approved at Gate 1 with this spec, not at Gate 2.

**When a value is past its re-check date or outside its effective dates:**
unchanged. The warning shows inside that product's block (AC-8). The
notice is shown whatever the freshness.

## Applicable skills
- `clinical-testing-strategy`: applies. A contract change with new
  acceptance tests and updates to approved tests.
- `clinical-schema-integrity`: applies lightly. The envelope gains a key
  with a fixed rule (text on `found`, `null` otherwise), enforced at the
  API, not only on the page.
- `clinical-state-machines`, `clinical-access-control`,
  `clinical-concurrency`, `clinical-dependency-resilience`,
  `clinical-interop-standards`, `clinical-hipaa-safeguards`: not
  applicable (no lifecycle, no access rules, no side effects, no external
  calls, no interoperability standard, no PHI).

## Constraints and non-negotiables in play
- **What a clinician sees:** the notice changes what every found answer
  says about coverage. That is an escalation by definition, so it is
  decided here, in an approved spec.
- **No clinical value in code:** the notice names no product. If a later
  change wants it to name products, that is a data-file change with its
  own spec (ADR-0004, alternative B).
- **No new dependency. No AI.**
- **Delivery order:** this code lands before the tablet record (see
  `docs/specs/ozempic-tablet-storage.md`, "Delivery plan").

## Verification expectation
- VE-1: The must-fix is met for brand and generic searches: every found
  answer, JSON and page, carries the notice (AC-1, AC-2, AC-5).
- VE-2: Adding a product does not break another product's tests: the pen's
  amended tests check only the pen's result and block (Test plan).
- VE-3: Eliquis is unchanged apart from the envelope key and the notice
  line: the full Eliquis suite passes unmodified.

## Regulatory checklist
The Founder's answers (Founder, 2026-12-22), accepting the Architect's
proposals (recorded in `docs/regulatory/ozempic-tablet-storage.md`, which
covers both specs):
- **SaMD: not a device function.** The notice is general wording about
  the app's coverage. It adds no patient data and no recommendation.
  Checked against FDA's *Clinical Decision Support Software* final
  guidance (docket FDA-2017-D-6569; January 6, 2026, re-issued January
  29, 2026). No newer version was found on 2026-12-22.
- **PHI / BAA: not applicable.** No new input; the notice is not logged.
- **Information blocking: not applicable.** It adds information; it
  withholds nothing.

## Review focus
1. The notice is identical on every found answer and absent elsewhere.
2. No `ProductResult` or log key changed.
3. The notice is not built from data and names no product.
4. Every block-scoped item is inside its `<section data-product-id>`.
5. The amended pen tests check only the pen's result and block, and do not
   assume a result count.
6. Spec gaps.

## Open questions
None remain from the question batch. The Founder decided them on
2026-12-22, on spec PR #9 (numbering from
`docs/specs/ozempic-tablet-storage.md`), and approved this spec and
ADR-0004 (Gate 1) the same day.

**Decisions recorded (Founder, 2026-12-22):**
- **Q3:** one fixed notice on every found answer, as app wording (R1, R2,
  R5; ADR-0004).
- **Q4:** the notice wording as proposed, exactly as in "Coverage notice
  text" above.
- **Q5:** the pen spec's Q6 must-fix is met for generic and brand searches
  for the trial. Must-fix before any wider use: revisit a named list of the
  products that are not covered (ADR-0004, alternative B).
- **Q6:** risk level 1.

Outside the batch, answered (Founder, 2026-12-22): the regulatory answers
in `docs/regulatory/ozempic-tablet-storage.md`, accepted as proposed.
