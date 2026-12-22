# Security: CORE Storage Lookup

Foundation version, written with the spec `docs/specs/eliquis-storage-lookup.md`.
The data classification, the threat model, and the access-rule assumption were
approved by the Founder (Wasem Gawish, PharmD) on 2026-12-20, at the spec gate.

## Data classification
**Public / no PHI**, confirmed by the Founder (Wasem Gawish, PharmD,
2026-12-20). The app holds only
storage statements copied from public FDA labeling, plus label links and
versions. It collects no patient data. The only user input is a drug name
typed into the search box. It is not stored and not logged, so a patient
name typed by mistake is never kept.

## Threat model
| Data | Who can access it | How it could leak or be misused | Safeguard |
|---|---|---|---|
| Storage values in `docs/clinical/data/storage.json` | Anyone who can reach the running app (the Founder, locally); anyone with repo access can read the file | **Wrong value shown** (a transcription error, or the label changed after we copied it), which could lead to a spoiled medicine | Every value cites its label (link + version) in the data dictionary; the Founder verifies at Gate 2; each storage excerpt must appear exactly inside the verbatim statement (start-up check); golden set; source shown under every answer |
| Same | Same | **Stale value shown as current** (past re-check date or outside effective dates) | The "Not re-verified since [date]" warning is computed on every request from the dates copied into the data file; the weekly freshness check alerts the Founder 14 days ahead |
| Same | Same | **Wrong product's storage shown** (added 2026-12-21 with `docs/specs/ozempic-pen-storage.md`; the threat-model change was approved by the Founder (Wasem Gawish, PharmD) 2026-12-21). "Ozempic" and "semaglutide" find only the pen record, but other products share those names and have different storage: the Ozempic prefilled syringe (same label), Ozempic tablets, and Wegovy. None of them is in the data. Also, the pen's before-first-use and after-first-use storage could be confused with each other | Full-name matching only; every result shows brand, generic name, and dosage form, and the pen's own statements name "the OZEMPIC pen"; golden-set rows for `Wegovy`, `Rybelsus`, `Ozempic tablets`, and cross-matching with Eliquis; after-first-use values have their own labelled lines and are checked against their own statement at start-up (ADR-0003). Residual risk accepted by the Founder for the single-user trial only (spec Q6, 2026-12-21). Must-fix before any wider use: a generic-name search must not show one brand's storage without making clear that other products with that generic name are not covered. **Update 2026-12-22, approved by the Founder (Wasem Gawish, PharmD) 2026-12-22** (`docs/specs/ozempic-tablet-storage.md`, `docs/specs/coverage-notice.md`, ADR-0004): the Ozempic tablets join the data, so "Ozempic" and "semaglutide" return the pen and the tablets, which have different storage (refrigerated pen; room-temperature, keep-dry tablets). Added safeguards: a fixed coverage notice on every found answer (brand and generic searches) saying other products with the same name may exist and are not covered; each result in its own page block (`data-product-id`), so neither product's lines can appear under the other; golden rows for both products together, RYBELSUS, and "oral semaglutide". Remaining residual, accepted by the Founder for the trial only (2026-12-22): the notice does not name the missing products (the prefilled syringe, Wegovy, RYBELSUS). |
| Same | Same | **Unapproved value served** (a Draft, Expired, or Replaced entry, or a key with no entry) | The app refuses to start unless the copied approval of the product entry and of every field entry says Approved by Founder (spec AC-18) |
| Approval copy in `storage.json` vs. `DATA_DICTIONARY.md` | Anyone editing the clinical files (in a `[spec]` pull request) | **Copy drift**: the data file's copied Status, Verification, or dates differ from the dictionary. For example, approved in one file and not the other, or a re-check date updated in only one. A drifted copy could show a value as current or approved when the dictionary says otherwise | The app does **not** check this: it never opens the dictionary and serves the copy as written. So if the checks below are missing or bypassed, a drifted copy is served as-is. Safeguards (ADR-0002): `scripts/validate_clinical_data.py` compares the copy with the dictionary at pre-commit and in CI on every pull request, spec pull requests included (the Founder's rules pull request #3, merged 2026-12-21). Also: clinical files change only in `[spec]` commits, and the Founder reviews every spec pull request |
| Data file and dictionary on disk | Anyone with write access to the repo or the machine running the app | **Tampered file**: a value or approval status changed without review | Changes reach `main` only via a `[spec]` pull request that the Founder approves and merges (guard checks, branch protection); the clinical-data version on every answer traces it to a commit. Local edits on the running machine are not detected (accepted for a single-user trial) |
| The search term the user types | The user | **Reflected cross-site scripting**: a term containing HTML or script shown back on the page | Every value written to HTML is escaped (spec AC-15); the page uses `GET` only and sets no cookies |
| The search term | Anyone reading logs | **Free text in logs**: a patient name typed by mistake, or log injection | The search term is never logged (spec AC-17) |
| Version labels | Anyone reviewing an answer | **Missing or wrong labels**, so an answer can't be traced | The app refuses to start if either label is missing or malformed. A wrong but well-formed label (e.g. a stale environment variable) is not detected: the start command must compute both from git (documented in the README) |
| Error responses | The user | **Internal details leak** (stack traces, file paths) | Generic error messages; no stack traces in any response (spec AC-7, AC-15) |

## Access rules
None. There is no login, no roles, and no multi-tenant data.
- **Assumption:** a single user (the Founder) runs the app on their own
  machine for the trial. It listens on the local machine only and is not
  exposed to a network.
- If the app is ever exposed beyond the local machine, or used by anyone
  else, the access rules and this file must be revisited in a new spec
  before that happens.

## Sensitive zones
Every app folder holding clinical logic, login or permissions, PHI handling, or
database structure. One per line, in exactly this form; the guard checks read
this list from main. Never list a `docs/` folder.
- `backend/main.py` — app start-up: loads the data file, runs the approval checks, sets the version labels
- `backend/clinical/` — clinical logic: data file loading and checks, approval gate, matching, freshness
- `backend/web/` — the page and JSON route that display clinical values, including escaping
- `backend/auth/` — not used by this app (no login); listed so that adding login requires an approved spec
- `backend/db/` — not used by this app (no database); listed so that adding a database requires an approved spec
- `backend/models/` — not used by this app; listed so that adding data models requires an approved spec
- `migrations/` — not used by this app; listed so that adding database structure requires an approved spec

## Items needing human sign-off
- **Data classification (Public / no PHI):** confirmed by the Founder
  2026-12-20.
- **This threat model and the access-rule assumption** (single local user,
  local machine only): approved by the Founder (Wasem Gawish, PharmD)
  2026-12-20, at the spec gate.
- **Regulatory answers** (SaMD, PHI/BAA, information blocking): answered by
  the Founder 2026-12-20, all "not a device function / not applicable"; see
  `docs/regulatory/eliquis-storage-lookup.md`.
- **BAA:** not applicable: the classification was confirmed as Public / no
  PHI by the Founder 2026-12-20.
- **IT, compliance, privacy officer:** none needed for a Public / no PHI app
  run locally by the Founder. Revisit if the app is ever deployed or shared.
- **Full security review before first release:** owned by the Founder
  (charter Section 11).
