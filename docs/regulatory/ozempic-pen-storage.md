# Regulatory note: Ozempic pen storage, and after-first-use storage fields
Covers two specs in the same spec pull request:
- `docs/specs/ozempic-pen-storage.md` (the data);
- `docs/specs/after-first-use-storage.md` (the contract change).

Both are proposed at risk level 1. The Founder's answers are pending, and
both features are blocked until they are recorded.

- SaMD: **Proposed: not a device function.** Founder's answer: pending.
  - The app shows general, non-patient-specific storage statements copied
    from public FDA labeling (OZEMPIC Section 16), with the source shown.
  - It takes no patient data.
  - The new after-first-use text, including "56 days," is the same for
    every patient. The app computes no date, discard time, or
    recommendation from it.
  - Checked against FDA's *Clinical Decision Support Software* final
    guidance (docket FDA-2017-D-6569; issued January 6, 2026, re-issued
    January 29, 2026). No newer version was found on 2026-12-21.
- PHI / BAA: **Proposed: not applicable.** Founder's answer: pending.
  - No patient data is collected, stored, or processed.
  - The search term is not logged or stored.
  - These specs add no new input.
- Information blocking: **Proposed: not applicable.** Founder's answer:
  pending.
  - The app holds no electronic health information.
  - Stale values are shown with a warning, not withheld.
  - Unapproved public reference data is not served.
  - The delivery order means the pen record reaches the app only after its
    code and approval. That delays public reference data. It does not
    withhold patient information.

## Notes
- At risk level 1, the Founder's answers are enough. The organization's
  compliance team is needed only if the SaMD answer becomes "yes" or
  "unsure," or the risk level is raised to 3 or 4. In that case a
  compliance answer line must be added here, with the compliance team's
  answer, before any tests or code are written.
- One thing to watch, which is not a regulatory trigger today: an in-use
  period is closer to "how long can this patient keep using this pen" than
  an unopened storage range is. If a later feature computes a discard date
  for a specific pen or patient, the SaMD and risk-level questions must be
  asked again.
