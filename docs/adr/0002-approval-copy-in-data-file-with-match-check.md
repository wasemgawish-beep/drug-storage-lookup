# ADR-0002: Approval status and dates copied into the data file; the automatic checks compare the copy
- Status: Accepted
- Date: 2026-12-20

## Revision history
- 2026-12-20, first version: the app took approval and dates from the copy in
  `storage.json`, and at start-up compared that copy with
  `DATA_DICTIONARY.md` (error code `dictionary_mismatch`).
- **2026-12-20, revised per the Founder** (spec Q10 and Q11):
  - The app **never opens `DATA_DICTIONARY.md`** for any reason. The
    comparison moves out of the app and into the automatic checks only.
  - The `field_entries` copy of each field entry's approval is kept
    (Q10: yes).
  - The `dictionary_mismatch`, `dictionary_missing`, and
    `dictionary_invalid` start-up codes are removed.
- **2026-12-21, item (a) landed.** The Founder's rules pull request #3 made
  `scripts/validate_clinical_data.py` compare the approval copy with the
  dictionary, on every pull request including spec pull requests.
  - Gap (c) is closed.
  - The interim unit test from item (b),
    `tests/unit/test_copy_matches_dictionary.py`, is now redundant. Its
    removal will be proposed in the next code pull request
    (`docs/specs/after-first-use-storage.md`).
  - Items (a) to (c) under Consequences are kept below as history.

## Decision
The app reads clinical values, approval status, and freshness dates only from
the approved data file, `docs/clinical/data/storage.json`, and trusts the
copied approval fields there. It never opens `DATA_DICTIONARY.md`.

What the data file carries:
- **Each record** copies its product entry's Status, Verification,
  Effective from, Effective until, and next re-check date (`entry_status`,
  `entry_verification`, `effective_from`, `effective_until`,
  `recheck_date`).
- **A top-level `field_entries` object** copies each field entry's Status
  and Verification.

**Keeping the copy equal to the dictionary is the job of the automatic
checks** (CI and pre-commit), never the app. The Founder decided this on
2026-12-20.

## Context
- The Engineer's rules say the app reads clinical data only from
  `docs/clinical/data/`.
- Approval and freshness are recorded in `DATA_DICTIONARY.md`. The validator
  and the weekly freshness alert read them there.
- The charter defines the clinical-data version as the commit of the last
  change to `docs/clinical/data/`. Because approvals are copied into that
  folder, an approval or expiry moves the version label.
- The rule files that run the automatic checks are the Founder's to edit:
  `scripts/validate_clinical_data.py`, `.pre-commit-config.yaml`, and
  `.github/workflows/checks.yml`. What they run today:
  - `.pre-commit-config.yaml` runs the validator on commit, but only when
    files under `docs/clinical/` change. It runs `pytest` (the unit tests)
    on push.
  - `checks.yml` runs the validator and `pytest tests
    --ignore=tests/acceptance` on every pull request.

## Alternatives considered
- **App reads the dictionary directly** (the spec's first draft). Not
  chosen: it breaks the data-files-only rule, and approval-only changes
  would not move the clinical-data version.
- **App compares the copy at start-up** (this ADR's first version). Not
  chosen by the Founder: the app must never open the dictionary.
- **Copy with no comparison at all.** Not chosen: drift would go unnoticed.
- **Generate the copy with a build step.** Not chosen: extra machinery for
  the trial. Revisit if hand-copying proves error-prone.

## Rationale
- The running app depends on one file only, which is simple and matches the
  rule.
- The clinical-data version on each answer covers approval changes.
- Drift is a data-integrity question about files in the repository, so the
  repository's checks own it.

## Consequences
- Every change to an entry's Status, Verification, or dates must edit both
  `DATA_DICTIONARY.md` and `storage.json` in the same `[spec]` commit.
- **Where the comparison runs:**
  - **(a) `[rules]` item for the Founder:** extend
    `scripts/validate_clinical_data.py` to compare `storage.json`'s copied
    fields with `DATA_DICTIONARY.md` and fail on any difference. Once that
    lands, it runs at pre-commit (when `docs/clinical/` changes) and in CI
    on every pull request, spec pull requests included. It is also the
    right long-term home, because it works even in pull requests with no
    app code.
  - **(b) Until (a) lands:** the Engineer writes a unit test in `tests/`
    (outside `tests/acceptance/`) in the code pull request. It does the
    same comparison and runs at pre-push and in CI. The comparison code
    lives in the test, not in `backend/`, so the app holds no code that
    reads the dictionary.
  - **(c) The gap until (a) lands:**
    - A spec pull request that changes only `docs/` gets no automatic
      comparison before the code pull request adds the test in (b). That
      includes this pull request's approval commit.
    - Pre-commit runs the validator, not the unit tests. Pre-push runs the
      unit tests only where the Engineer has them locally.
    - So the person making the change must compare the two files by hand,
      or by a script run by hand.
    - **Recommendation:** the Founder lands (a) before the next spec pull
      request (the Ozempic products).
- **The app no longer verifies the copy.** If the checks were bypassed or
  missing, a copy that drifted from the dictionary would be served exactly
  as written. Examples: marked Approved in `storage.json` but not in the
  dictionary, or a stale re-check date. The safeguards are the checks above,
  the `[spec]`-only rule for clinical files, and the Founder's review of
  every spec pull request.
- No impact on PHI. Auditability improves: an approval change gets its own
  clinical-data version.

## Reversal cost
Low. Remove the copied keys, their dictionary rows, and the comparison
check. The app's loading code in `backend/clinical/` and the data file
change; nothing else does.
