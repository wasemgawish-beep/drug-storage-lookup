# ADR-0004: A fixed coverage notice on every found answer, and identifiable result blocks
- Status: Accepted (Founder, 2026-12-22)
- Date: 2026-12-22

## Revision history
- 2026-12-22, Proposed, with `docs/specs/coverage-notice.md` and
  `docs/specs/ozempic-tablet-storage.md` on spec PR #9.
- 2026-12-22, **Accepted.** The Founder decided Q1 to Q7 "all seven as
  recommended" (including Q3, the approach; Q4, the wording as proposed;
  Q5, the must-fix met for generic and brand searches for the trial, with a
  named list to revisit before any wider use) and approved this ADR with
  both specs at Gate 1: "Gate 1: I approve
  docs/specs/ozempic-tablet-storage.md, docs/specs/coverage-notice.md and
  ADR-0004." At acceptance, two sentences below were updated to record the
  decisions: the wording reference under "Decision" (Q4) and the residual
  under "Consequences" (Q5). Nothing else changed.

## Decision
1. **Coverage notice.** Every `found` answer carries one fixed coverage
   notice, the same text for every search:
   - in the JSON, as a new envelope key `coverage_notice`, which is the
     notice text on `found` and `null` on `not_found` and `invalid_input`;
   - on the page, once, above the first result block.

   The notice names no product, drug, strength, or storage fact. It is
   fixed app wording, written in the approved spec, like the existing
   not-found message. It is not a value in the data file.
2. **Result blocks.** On the page, each product's result block is a
   `<section>` element whose `data-product-id` attribute equals that
   result's `product_id`. There is exactly one block per result, in the
   same order as `results`.

The wording is the Founder's decision (Q4 in
`docs/specs/ozempic-tablet-storage.md`, decided 2026-12-22 as proposed),
written in `docs/specs/coverage-notice.md`.

## Context
- The Founder's must-fix from the pen spec (Q6, 2026-12-21): "Must-fix
  before any wider use: a generic-name search must not show one brand's
  storage without making clear that other products with that generic name
  are not covered."
- The Ozempic tablets make "Ozempic" and "semaglutide" return two products.
  Even then, other products with those names stay out of the data: the
  Ozempic single-dose prefilled syringe (brand OZEMPIC, on the pen's
  label), Wegovy, and RYBELSUS. A brand search ("Ozempic") hides a product
  too (the syringe), so the gap is not only on generic searches.
- Rules that constrain the design:
  - no AI, and the same input gives the same output (deterministic);
  - no clinical value hard-coded in the app; every drug, storage rule, or
    product fact lives in an approved data file with freshness;
  - a value that names products is a clinical claim. It can go stale and
    needs a source and re-checks.
- Today the page has no stable way for a test to find "the pen's block."
  Once two products share a page, tests that read the whole page (for
  example "`Excursions:` does not appear") are wrong for one of them. The
  pen's approved AC-6 is one of those.
- No acceptance test checks the exact set of envelope keys. Tests do check
  the exact keys of each `ProductResult` and of the log record. So a new
  envelope key is additive; a new `ProductResult` or log key is not.

## Alternatives considered
- **A. Do nothing; rely on each result showing brand, generic name, and
  dosage form** (the brief's original control). Not chosen: it does not
  meet the must-fix. A user who sees two semaglutide results has no sign
  that a third and fourth product exist.
- **B. A per-product "not covered" list in the data file** (for example
  "Not covered: Ozempic prefilled syringe; Wegovy"). It is the most
  precise. Not chosen:
  - each list is a clinical claim about other products, which needs its
    own source, verification, and re-check;
  - it goes stale silently when a product is launched, renamed, or added
    to the data;
  - it needs new record keys, a schema change, and dictionary rows.
- **C. The generic notice text in `storage.json`, with an approval copy.**
  Not chosen: the text names nothing that can change, so a freshness date
  would have nothing to track. Adding it would need a new top-level key,
  loader and validator changes, and a dictionary row, for text no
  different in kind from the not-found message.
- **D. Show the notice only on generic-name searches, or only when more
  than one product matches.** Not chosen:
  - it misses the brand case (the syringe hides behind "Ozempic");
  - it adds a match-type rule to the lookup;
  - brand and generic answers for the same products would differ. The
    approved pen AC-2 and Eliquis AC-2 require them to be identical except
    for `query`.
- **E. Put the notice inside each `ProductResult`.** Not chosen: it repeats
  the same text per result, and it breaks the approved tests that check
  each result's exact key set.
- **For result blocks: test by text position instead of an attribute.**
  Not chosen: it is fragile and depends on block order and wording.

## Rationale
- It meets the must-fix for generic and brand searches with no
  product-naming text, so nothing in it can go stale.
- It is deterministic and data-independent: the same text on every found
  answer, whatever the data holds.
- It is additive: no `ProductResult` key, log key, route, or data-file key
  changes. Existing approved tests keep passing, except the ones listed in
  the specs that wrongly assume one Ozempic product.
- `data-product-id` gives every later product's tests a stable way to
  check one block, so adding data stops breaking page tests.

## Consequences
**Easier**
- Each later product is a data change again, with tests scoped to its own
  result and block.
- One notice serves every product, including Eliquis.

**Harder or ruled out**
- The notice does not tell the user *which* products are missing. The
  Founder accepted that residual for the trial only (Q5, 2026-12-22).
  Revisiting a named list (B) is a must-fix before any wider use, as its
  own spec.
- Every found page, Eliquis included, gains one line of text. The Eliquis
  spec's interface is amended to say so.
- The notice wording becomes part of the interface contract. Changing it
  is a spec change and an acceptance-test change.

**Delivery order** (same pattern as ADR-0003): the code that adds the
notice and the block attribute, and the Test Author's updates to the pen
tests, land before the tablet record. See
`docs/specs/ozempic-tablet-storage.md`, "Delivery plan."

**Security, PHI, auditability**
- No PHI impact and no new input.
- The notice is fixed text, escaped like every other value (autoescaping
  on). It is not logged.
- `data-product-id` holds the record's `product_id`, already public in the
  JSON. It is escaped as an attribute value.

## Reversal cost
Low. Removing the notice means deleting one envelope key, one page line,
and its tests. Removing the attribute breaks only tests that use it.
