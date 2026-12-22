# Regulatory note: Ozempic tablets storage, and the coverage notice
Covers two specs in the same spec pull request:
- `docs/specs/ozempic-tablet-storage.md` (the data);
- `docs/specs/coverage-notice.md` (the contract change, ADR-0004).

Both are at risk level 1, confirmed by the Founder 2026-12-22
(ozempic-tablet-storage Q6). The SaMD, PHI/BAA, and information-blocking
answers below are the Founder's, for both specs, accepting the Architect's
proposals: "Yes: I accept the three regulatory answers (not a device
function; PHI/BAA not applicable; information blocking not applicable) for
both the Ozempic tablets spec and the coverage-notice spec ... Founder,
2026-12-22." The block on both specs for these answers is resolved
(2026-12-22).

- SaMD: Not a device function (Founder, 2026-12-22), for both specs, accepting the Architect's proposal.
  - The app shows general, non-patient-specific storage statements copied
    from public FDA labeling (the OZEMPIC and RYBELSUS tablets label,
    Section 16), with the source shown.
  - The coverage notice is fixed wording about what the app covers. It
    names no product and gives no recommendation.
  - It takes no patient data and computes nothing.
  - Checked against FDA's *Clinical Decision Support Software* final
    guidance (docket FDA-2017-D-6569; issued January 6, 2026, re-issued
    January 29, 2026). No newer version was found on 2026-12-22.
- PHI / BAA: Not applicable (Founder, 2026-12-22), for both specs, accepting the Architect's proposal.
  - No patient data is collected, stored, or processed.
  - The search term is not logged or stored.
  - These specs add no new input. The notice is not logged.
- Information blocking: Not applicable (Founder, 2026-12-22), for both specs, accepting the Architect's proposal.
  - The app holds no electronic health information.
  - Stale values are shown with a warning, not withheld.
  - The coverage notice adds information; it withholds none.
  - The tablet record reaches the app only in the data pull request's
    approval commit. That delays public reference data. It does not
    withhold patient information.

## Q6 must-fix from the pen spec
The Founder's words (pen spec Q6, 2026-12-21; also in
`docs/regulatory/ozempic-pen-storage.md`):

Must-fix before any wider use: a generic-name search must not show one brand's storage without making clear that other products with that generic name are not covered.

Proposed resolution (ozempic-tablet-storage Q3 to Q5): a fixed coverage
notice on every found answer, for brand and generic searches. Residual,
proposed for acceptance for the trial only: the notice does not name the
products that are missing (the Ozempic prefilled syringe, Wegovy,
RYBELSUS). The Founder records the must-fix status here.

- Must-fix status: Founder decision Q5 (2026-12-22): met for generic and brand searches, for the trial, by the coverage notice. Must-fix before any wider use: revisit a named list of the products that are not covered.

## Notes
- At risk level 1, the Founder's answers are enough. The organization's
  compliance team is needed only if the SaMD answer becomes "yes" or
  "unsure," or the risk level is raised to 3 or 4. In that case, the
  compliance team's answer must be recorded here before any tests or code
  are written.
