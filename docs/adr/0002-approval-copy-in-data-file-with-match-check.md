# ADR-0002: Approval status and dates copied into the data file, with a match check
- Status: Accepted
- Date: 2026-12-20

## Decision
The app takes approval status and freshness dates only from the approved data
file, `docs/clinical/data/storage.json`. Each record carries a copy of its
data dictionary product entry's Status, Verification, Effective from,
Effective until, and next re-check date. A top-level `field_entries` object
copies each field entry's Status and Verification.

At start-up the app reads `docs/clinical/DATA_DICTIONARY.md` **only to compare**
it with that copy. If any copied value differs, the app refuses to start
(error code `dictionary_mismatch`). The same comparison also runs in the
automatic checks. The Founder decided this on 2026-12-20, answering Q4 of
the spec pull request.

## Context
- The Engineer's rules say the app reads clinical data only from
  `docs/clinical/data/`.
- Approval and freshness are recorded in `DATA_DICTIONARY.md`. The validator
  and the weekly freshness alert read them there.
- The first draft of the spec had the app read the dictionary directly. The
  Founder rejected that.
- The charter defines the clinical-data version as the commit of the last
  change to `docs/clinical/data/`. With the copy, an approval or expiry now
  changes that folder, so the version label covers it. This removes the gap
  raised as Q5.

## Alternatives considered
- **App reads the dictionary directly** (the first draft): a single source of
  truth. Not chosen: it breaks the rule that the app reads only
  `docs/clinical/data/`, and approval-only changes would not move the
  clinical-data version.
- **Copy without a match check:** simpler, but the copy and the dictionary
  could drift apart unnoticed. Not chosen.
- **Generate the copy with a build step:** removes hand-copying, but adds
  machinery and a tool the trial doesn't need. Not chosen. It could be
  revisited if hand-copying proves error-prone.

## Rationale
- Approval decisions come only from `docs/clinical/data/`, as the Engineer's
  rules require.
- The clinical-data version on each answer now changes whenever an approval
  changes.
- The match check makes drift between the two copies a loud failure, not a
  silent one.

## Consequences
- Every change to an entry's Status, Verification, or dates must edit both
  `DATA_DICTIONARY.md` and `storage.json` in the same `[spec]` commit. The
  Architect does this when recording approvals.
- **Where the comparison is enforced:**
  - (a) The app's start-up check (`dictionary_mismatch`).
  - (b) A test the Engineer writes in the code pull request. It runs the
    same comparison against the real files and runs in CI with the unit
    tests. Once `backend/` exists, it runs on every pull request, spec pull
    requests included.
  - (c) **A `[rules]` item for the Founder:** extend
    `scripts/validate_clinical_data.py` with the same comparison. The
    validator then catches drift even in pull requests with no app code, and
    in the weekly run.
- **Gap until (c) is done:** this first spec pull request has no `backend/`.
  So nothing automatic compares the two files here. The Architect checked
  them by hand.
- The app still opens `DATA_DICTIONARY.md` at start-up, but only to compare.
  The `dictionary_missing` and `dictionary_invalid` start-up errors remain.
- No impact on PHI. Auditability improves: an approval change gets its own
  clinical-data version.

## Reversal cost
Low. Remove the copied keys and their dictionary rows, and remove the
comparison. Only `backend/clinical/` and the data file change.
