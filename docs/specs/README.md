# Feature specs

| Feature | File | Status | Approved | Notes |
|---|---|---|---|---|
| Eliquis storage lookup (tracer bullet) | eliquis-storage-lookup.md | Draft (amendment pending Founder re-approval; first approved by Founder 2026-12-20) | 2026-12-20 (before amendment) | New app foundation spec. Risk level 1 (confirmed by Founder 2026-12-20). ADR-0001, ADR-0002. Amended 2026-12-21 for the Ozempic pen: AC-5 names, AC-8 test data keeps only the field_entries its records use (Codex round 2), AC-18 optional keys, three null keys in ProductResult (Founder agreed, ozempic-pen-storage.md Q11). |
| After-first-use storage fields (contract change) | after-first-use-storage.md | Draft | — | Risk level 1 (confirmed by Founder 2026-12-21). ADR-0003 (Proposed; Founder agreed Q1–Q4 2026-12-21). Adds three optional after-first-use fields; no clinical values. Its code reaches main before the Ozempic pen record enters storage.json (Q1). |
| Ozempic (semaglutide) injection pen storage | ozempic-pen-storage.md | Draft | — | Risk level 1 (confirmed by Founder 2026-12-21). One record for all three pens, storage before and after first use. Depends on after-first-use-storage.md. Pen only for the trial, with a must-fix before wider use (Q6). Values and golden set verified in the data pull request (Q12, Q16). |
