# ADR-0003: Optional after-first-use storage fields on a product record
- Status: Accepted (Founder, 2026-12-21)
- Date: 2026-12-21

## Revision history
- 2026-12-21, Proposed. The Founder agreed to the decisions behind this ADR
  on spec PR #4:
  - Q1: four pull requests, two specs;
  - Q2: the three keys always appear, `null` for Eliquis;
  - Q3: nothing new is shown when a product has none;
  - Q4: three fields.
- 2026-12-21, **Accepted.** The Founder approved this ADR, together with
  `docs/specs/after-first-use-storage.md` and
  `docs/specs/ozempic-pen-storage.md` (Gate 1): "I approve, as Founder,
  2026-12-21." The Delivery-order text below was revised on PR #4 before
  acceptance, adding the Eliquis AC-8 test update to pull request 2.

## Decision
A product record may carry storage after first use as **three optional
fields that travel as a group**:
- `after_first_use_statement`;
- `after_first_use_temperature_range`;
- `after_first_use_duration`.

In the data file, a record either has all three keys or none of them.
- **None of them** means the product's label gives no separate
  after-first-use storage. Eliquis is in this case, and its record in
  `storage.json` stays unchanged, byte for byte.
- **All three** means `after_first_use_statement` is the label's
  after-first-use paragraph, copied character for character. The other two
  are word-for-word excerpts of that paragraph, or `null`.

In the API, every `ProductResult` always has all three keys, set to `null`
when the record doesn't carry them. The page shows each one only when it
is not `null`.

The existing storage fields keep their names and their meaning: storage of
the unopened product, which is the same thing as the label's "prior to
first use."

## Context
- The Eliquis spec (Approved 2026-12-20) promised that adding the Ozempic
  products would be "a data change, not a contract change." The Ozempic pen
  label breaks that promise. Section 16 gives two storage paragraphs:
  - one for before first use (refrigerate);
  - one for after first use (56 days, room temperature or refrigerated).

  The approved contract has nowhere to put the second one.
- The brief left storage after opening or in use out of scope. The
  Founder's request of 2026-12-21 brings it in, for the pen only.
- The rules that apply:
  - values are copied, never interpreted;
  - every storage component is an excerpt of a verbatim statement that a
    start-up check verifies;
  - fail closed at start-up;
  - stale values get a warning and are never withheld;
  - every record key is a data dictionary field with a copied approval in
    `field_entries` (ADR-0002).
- Two things are already true and constrain this decision:
  - **The running app rejects unknown keys.** A record with any key outside
    the 17 data keys refuses start-up (Eliquis AC-18).
  - **The automatic checks run the full unit and acceptance suites on
    every pull request, spec pull requests included**, now that `backend/`
    exists. A golden-set test failure can never be overridden (charter
    Section 3).

  So **new keys cannot reach `storage.json` before the code accepts them**,
  and the Eliquis record cannot be required to carry new keys before the
  code accepts it without them. See Consequences: delivery order.
- `scripts/validate_clinical_data.py` already handles new keys. Any record
  key that is a dictionary field must have a `field_entries` copy, and the
  copy must equal the dictionary. No validator change is needed.

## Alternatives considered
- **Required on every record, with explicit `null` on Eliquis.** This is
  the more explicit schema, because "absent" can't hide an omission. Not
  chosen, for three reasons:
  - It changes the Approved Eliquis record.
  - It changes the Eliquis AC-18 key count from 17 to 20.
  - It cannot be delivered. The code that requires the keys would refuse
    the current `storage.json`, so the code pull request's own tests would
    fail. The data pull request that adds the keys would fail against the
    current code. And a failing golden-set test can't be overridden.
  The all-or-none group rule gets most of the explicitness back: a record
  with one or two of the keys refuses start-up.
- **One nested object `after_first_use: {...} | null`.** Not chosen:
  - The validator and the dictionary treat top-level record keys as
    fields. The inner keys would have no dictionary entry and no approval
    copy.
  - It doesn't match the flat shape the Eliquis contract already uses.
- **A general list of storage phases** (`storage_phases: [{phase: ...}]`),
  with the existing fields moved into it. This is the most general design.
  Not chosen:
  - It breaks the approved Eliquis contract: the fields move, and AC-1,
    AC-9 and AC-18 all change.
  - It builds for phases the brief doesn't need (after mixing, travel).
- **Append the after-first-use paragraph to `storage_statement`.** Not
  chosen:
  - It breaks the field's approved meaning (the unopened product).
  - It makes component excerpts ambiguous: "2°C to 8°C (36°F to 46°F)"
    appears in both paragraphs.
  - The page could no longer tell the two states apart.
- **Omit the three keys from the API when absent**, so Eliquis JSON stays
  byte-identical. Kept as the alternative in spec Q2. Not recommended:
  - Result shapes would differ by product.
  - Clients and tests would have to tell "key missing" from "null," where
    the contract today has one meaning for "not stated": `null`.
- **Only the statement, without the two excerpt fields.** Kept as the
  alternative in spec Q4. It is simpler, but it loses the labelled
  at-a-glance temperature and period that the as-supplied block already
  gives.

## Rationale
- It is additive. No existing field changes name, meaning, or rules. The
  approved Eliquis acceptance tests still pass:
  - the AC-1 helper checks the 12 keys it knows and doesn't check for
    extra keys;
  - AC-2, AC-3 and the golden-set test compare responses that both carry
    the same `null`s;
  - every AC-18 mutation still fails for the same reason.
- It follows the rules already approved for the as-supplied block:
  - a verbatim statement that is always shown;
  - excerpts checked to appear inside it at start-up;
  - `null` meaning "not stated."
- It can be delivered in an order where `main` stays green and Eliquis
  keeps working at every step.
- It is the smallest change that shows what the Founder asked for.

## Consequences
**Easier**
- Any later product with an in-use period becomes a data change again,
  within the same three fields. Examples are the Ozempic tablets bottle, if
  its label has one, or another pen.
- Products without one need nothing: no new keys and no change to
  existing records.

**Harder or ruled out**
- Two valid record shapes (with the group, or without it). The loader and
  the dictionary must state the group rule exactly.
- `field_entries` must hold the 17 core keys plus exactly the optional keys
  that at least one record uses. An unused optional key in `field_entries`
  refuses start-up. Without this rule, two files could say the same thing
  two ways.
- Only one after-first-use paragraph per product. A product whose label
  gives different in-use storage for different conditions would need a new
  ADR.
- The Eliquis JSON response gains three `null` keys. Its page output does
  not change (spec Q2).

**Delivery order (consequence of the Context above)**
1. **Spec pull request** (this one): specs, this ADR, dictionary rows,
   golden set, regulatory note. `storage.json` is not changed.
2. **Code pull request** for `docs/specs/after-first-use-storage.md`:
   - the Test Author's tests, which use only structural copies of the
     Eliquis record;
   - the Test Author's updates to the Eliquis acceptance tests for amended
     AC-5 and amended AC-8. AC-8's test data keeps only the
     `field_entries` its records use;
   - the loader, page, and API changes.

   All of this lands before pull request 3 adds the pen data.
3. **Data spec pull request:** the Ozempic pen record (appended after
   `eliquis-tablet`, so `records[0]` stays Eliquis) and its 3
   `field_entries` copies go into `storage.json`. Eliquis golden-set row
   GS-013 changes to `found`. The Founder verifies the Ozempic golden set.
4. **Test pull request** for `docs/specs/ozempic-pen-storage.md`: the Test
   Author's tests for the real Ozempic record and its golden set.

**Security, PHI, auditability:**
- No PHI impact.
- No new input, route, or log field.
- The after-first-use values share their record's approval copy, freshness
  dates, and version labels, so they are traced and warned about exactly
  like the as-supplied values.

## Reversal cost
Low while only one product uses the fields. Reversing means removing:
- the three keys and their dictionary rows;
- the group check in `backend/clinical/`;
- the three page lines.

The Eliquis record is untouched either way. After more products use the
fields, each record's after-first-use text has to go somewhere else, and
that becomes a data migration reviewed in a spec pull request.
