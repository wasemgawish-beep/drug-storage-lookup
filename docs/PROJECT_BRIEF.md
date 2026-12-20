# Project Brief: CORE Storage Lookup
- Decision: Build
- Date: 2026-12-20
- Track: New app

## Problem
"A user types a drug name and sees how the drug must be stored (for example,
refrigerate at 2–8°C), for 3 to 5 drugs, with values taken from FDA labeling.
No patient data. This is a deliberately tiny app to test the CORE process end
to end."

## Users and stakeholders
- **User:** the Founder only, for the length of the trial. No one else uses it.
- **Stakeholders:** the Founder as Owner and clinical authority (all three
  gates), plus every role in `TEAM_CHARTER.md` (Architect, Test Author,
  Engineer, Reviewer, automatic checks). The roles are what is being tested.

## Current workflow and bottlenecks
- Today a pharmacist finds storage requirements in section 16 ("How
  Supplied/Storage and Handling") of the FDA label. CoreTiers already shows
  storage for the Founder's team.
- So this app does not remove a real bottleneck in pharmacy work. The real
  unknown is the **process**: whether CORE can take an idea through the
  brief, spec, clinical content approval, acceptance tests, build, review,
  and release without breaking, stalling, or letting an unverified clinical
  value through.

## Why build this
- **Purpose:** a low-cost trial run of the CORE process. It is not a product.
- **What makes it a good trial:** it is small but still touches every gate.
  It has clinical values (needs a data dictionary, cited sources, and the
  Founder's verification), and it searches by name (needs a small golden set
  at risk level 1).
- **How we'll know it succeeded:**
  1. The app reaches Gate 3 (release approval) with every automatic check
     and guard check green.
  2. No clinical value reaches the app without an Approved data dictionary
     entry.
  3. Every place where the process stalled, was unclear, or needed a manual
     workaround is written down. These findings are the main output of the
     trial.
- **Alternatives:** the FDA label itself, and CoreTiers. Neither tests the
  process, which is the point.
- **Maintenance:** none planned. After the trial, the Founder decides whether
  to archive it.

## Smallest useful version (MVP)
- In:
  - A single search box. The user types a brand name or a generic name.
  - Matching ignores capital letters and extra spaces before or after the
    name. Only the full name matches (no partial or "did you mean" matching).
  - **One name can match more than one product.** When it does, the app shows
    every matching product, each labeled with its brand name, generic name,
    and dosage form, so the user never sees one product's storage under
    another product's name.
  - For each product: the storage requirements **for the unopened product
    only**, as stated in its FDA label: temperature range (including any
    permitted temperature excursions stated in the same storage statement),
    "do not freeze," and protect-from-light or protect-from-moisture
    instructions when the label includes them.
  - The source shown under each answer: FDA label link and its version or
    revision date.
  - A clear "not re-verified since [date]" warning when a value is past its
    re-check date or outside its effective dates. Tested with the fixed test
    clock, so no made-up dates are needed in the real data.
  - A plain "not found" message for any name not in the data.
  - The code version and clinical-data version on every answer (charter
    Section 6).
  - **Products in the trial** (three products, two drugs). Every storage fact
    is UNVERIFIED until the Founder approves it at the clinical content gate:
    1. **Eliquis (apixaban) tablets.** Room-temperature storage. The simple,
       everyday case, and the tracer bullet (below). Tests that both the
       brand name and the generic name find the same product.
    2. **Ozempic (semaglutide) injection pen.** Refrigerated before first
       use, do not freeze, per its label. Tests a refrigerated product with
       a do-not-freeze instruction.
    3. **Ozempic (semaglutide) tablets.** FDA approved "Ozempic" as the brand
       name for oral semaglutide in February 2026 (previously sold as
       Rybelsus, in different strengths). Its storage must be taken from its
       own current label. Tests the hardest real case: **one brand name and
       one generic name that each match two products with different
       storage.**
- Explicitly not in:
  - Storage after opening or in use (for example, how long an opened pen
    lasts), storage after mixing, travel guidance, and what to do after a
    temperature excursion.
  - Any other drugs, including Rybelsus.
  - Partial-name, misspelling, or fuzzy search.
  - Login, user accounts, a database, or a screen for editing data.
  - Any use by anyone other than the Founder, and any deployment beyond what
    the Founder runs for the trial.
  - Any AI.

## AI vs. deterministic
No AI anywhere. This is a fixed lookup: the app reads the approved data file
in `docs/clinical/data/` and shows what it says. Nothing is generated,
summarized, or rewritten at runtime.

## Expected data classification
**Public / no PHI.** The data is public FDA labeling. There is no patient
data, and the only user is the Founder.

## Key risks
- **Clinical — wrong storage shown.** A wrong value could lead to a spoiled
  medicine. Controls: every value cited to its FDA label in the data
  dictionary, verified by the Founder, and checked by the golden set.
- **Clinical — wrong product's storage shown.** "Ozempic" and "semaglutide"
  each match two products with different storage. If the app matched by name
  alone and showed one result, it could show refrigeration rules for a tablet
  or room-temperature rules for a pen. Control: the multi-match behavior in
  the MVP, with golden-set rows for these exact names.
- **Clinical — labels change.** Semaglutide labeling changed several times in
  2026. Each value needs an effective date and a re-check date in the data
  dictionary, and the weekly validation alert must cover it.
- **Operational — scope creep.** The easiest way to spoil the trial is adding
  "just one more" field or drug. Anything outside the MVP list waits until
  after the trial.
- **Operational — process cost.** The process may cost far more effort than
  the app. That is a valid finding to record, not a failure.
- **Operational — the starter kit's first real run.** Checks, guard checks,
  test setup (`tests/conftest.py`), and the Test Author command have not run
  on a real app yet. Expect setup problems. Record each one.

## Open regulatory questions
Flagged here, not resolved. The Founder answers each at the spec gate.
- **SaMD:** Proposed answer: not a device function. It displays general
  storage statements from FDA labeling and makes no patient-specific
  recommendation. To be checked at the spec stage against FDA's *Clinical
  Decision Support Software* guidance (January 2026), after confirming no
  newer version exists.
- **PHI / BAA:** Proposed answer: not applicable. No patient data of any
  kind.
- **Information blocking:** Proposed answer: not applicable. The app holds no
  patient information. It shows a warning for values past their re-check date
  rather than hiding them, so it doesn't withhold information.

## Tracer bullet
**Eliquis only, end to end, through the full process:** one data dictionary
entry, approved by the Founder → one approved data file entry → the spec
pull request (Codex reviews it) → Gates 1 and 2 → the Test Author writes
acceptance tests from the golden set → the Engineer builds the lookup for
that one product → code pull request → automatic checks and guard checks →
Codex review → Gate 3.

The riskiest assumption isn't the app logic, which is simple. It is that all
the CORE pieces work together on a real project. If this slice reaches
Gate 3, the two Ozempic products are added through the same steps.
