---
name: clinical-hipaa-safeguards
description: Use when a feature has been confirmed to touch protected health information (PHI), covering encryption, access logging, minimum-necessary-access design, and de-identification verification.
---

# HIPAA Technical Safeguards (beyond the BAA question)

The Section 10.5 regulatory checklist in CLAUDE.md covers *whether* a BAA
question is triggered. This skill covers the technical implications once
PHI is actually in scope.

- **Encryption in transit and at rest is a default requirement for any
  data store or transmission touching PHI**, not an optional hardening
  step to consider later.
- **Access to PHI itself must be logged** — not just changes to it.
  "Who viewed this specific patient's record, and when" is a distinct,
  required fact from "who changed this record," and a standard audit
  trail does not automatically cover read access unless explicitly built
  to.
- **Default to minimum-necessary access** when designing any new feature
  or role touching PHI — a role or query should be scoped to the
  narrowest data it actually needs, not granted broad access for
  convenience with the intent to restrict "later."
- **De-identification, where used, must be verified, not assumed.**
  Stripping obvious identifiers (name, MRN) is not sufficient if
  remaining fields (rare diagnosis + specific date + small facility)
  could still re-identify a patient in combination. Treat
  de-identification claims as a spec-stage question requiring an
  explicit answer, not a default assumption for "aggregate" data.
