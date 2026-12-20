---
description: Run the feature workflow from TEAM_CHARTER.md — spec pull request, approval, tests, build, code pull request
argument-hint: <plain-language description of the feature>
---

Run the **feature track** from `TEAM_CHARTER.md` for this request:

$ARGUMENTS

Every feature uses **two pull requests**: first the spec and clinical files (Steps 2–3),
then the tests and code (Steps 4–8). They never mix.

Follow these steps in order. **Stop wherever a step says STOP** and wait for the
Founder. Never skip a gate, and never treat silence as approval. **Never merge** —
only the Founder merges.

## Step 1 — Set up
1. Confirm you are on `main` with no unsaved changes, and that `main` is up to date.
2. Choose a short feature name in lowercase with dashes (for example
   `refrigeration-filter`) and tell the Founder.
3. Create the branch `spec/<feature-name>`.

## Step 2 — Spec (Architect)
Use the **architect** subagent, in building mode (MODE 4: spec writing), to:
- ask the Founder clarifying questions until the requirements are clear;
- write `docs/specs/<feature-name>.md` using the `project-docs-templates` feature
  spec template, with Status: Draft and a proposed **risk level**;
- update `docs/specs/README.md` and `docs/clinical/DATA_DICTIONARY.md`, with a cited
  source, effective dates, status, and re-check date for every clinical entry, and
  write any approved data files the feature reads in `docs/clinical/data/`;
- name the test fixtures and any approved data files in the spec's Interface contract;
- if the risk level calls for a golden set, propose scenarios — including tricky and
  boundary cases — in `docs/clinical/golden_sets/<feature-name>.csv`. Levels 1–2: the
  architect may draft answers with a cited source. Level 3+: answers stay blank.
  `verified_by` always stays blank.

## Step 3 — Spec pull request, then STOP: Founder approval (Gates 1 and 2)
1. Commit the documents with a message starting `[spec]` (the architect subagent
   can't run commands). Commit nothing outside `docs/`.
2. Push the branch and open a pull request into `main` titled `Spec: <feature-name>`
   (with `gh pr create`). Its description includes a line saying which Claude model
   wrote the spec. Codex reviews it automatically for gaps.
3. When the Founder says Codex's review is in, read it (`gh pr view`).

Present to the Founder, in plain language:
- a short summary of what the spec says the feature will do, and its risk level;
- the acceptance criteria;
- Codex's spec findings, and what the architect suggests for each;
- every new clinical value, marked UNVERIFIED, with its source link;
- the golden-set scenarios and any drafted answers, for the Founder to verify against
  their sources — or, at level 3+, to answer. The architect records only what the
  Founder confirms, with `verified_by` and `verified_date`;
- any open questions, including regulatory ones, with the architect's proposed answer
  for each.

Wait. If the Founder asks for changes, have the architect revise, commit with
`[spec]`, push, and present again.

Only when the Founder **explicitly** approves, use the **architect** subagent to:
- set the spec's Status to `Approved by Founder (YYYY-MM-DD)`, and its row in
  `docs/specs/README.md` to Approved with the date;
- mark approved data dictionary entries `Approved by Founder YYYY-MM-DD` and set their
  Status to Approved.

**Risk level 3 or 4 — STOP before Step 4.**
- Level 3: every golden-set row needs a `second_verified_by` value from a second
  pharmacist, and `docs/regulatory/<feature-name>.md` needs the line
  `- Compliance answer: <answer> (<who>, YYYY-MM-DD)`.
- Level 4: the same compliance answer line.
The test command and the guard checks both refuse to go on without them.
Wait until the Founder supplies them; the architect records them with `[spec]` commits.
Never continue to tests or code without them.

Commit with `[spec]`, push, and tell the Founder: **"The spec pull request is ready.
Please approve and merge it on GitHub."** STOP until the Founder says it's merged.

## Step 4 — STOP: Founder runs the test command
1. Update `main` (`git pull`) and confirm the approved spec is there.
2. Create the branch `feature/<feature-name>` from `main`.
3. Tell the Founder to run this in the VS Code terminal:

       ./scripts/write-acceptance-tests.sh <feature-name>

Wait for the Founder to say the tests are ready or that Gemini has questions.

- **Gemini has questions:** read `tests/acceptance/QUESTIONS.md`.
  - `[ARCHITECT]` questions: the architect subagent answers them.
  - `[OWNER]` questions (clinical rules, product behavior, priorities, golden-set
    answers): bring them to the Founder as written.
  - Every answer changes the spec, so it goes through a new spec pull request: branch
    `spec/<feature-name>-2` from `main`, then Step 3 (Status back to Draft, Codex
    review, Founder approves and merges). Then update `feature/<feature-name>` from
    `main` and ask the Founder to run the test command again.
- **Tests are ready:** confirm a commit starting `[test-author]` exists on this
  branch and read `tests/acceptance/TRACEABILITY.md`.

## Step 5 — Build (Engineer)
Follow `CLAUDE.md` in full. Build until every acceptance test for this feature
passes. Never edit, skip, or delete anything in `tests/acceptance/`. Never change
`docs/specs/`, `docs/clinical/`, `docs/SECURITY.md`, or any rule file (`.github/`,
`scripts/`, `.claude/`, the four instruction files, `docs/OVERRIDES.md`) here. Never change `tests/conftest.py` to make a test
easier to pass. If you believe an acceptance test is wrong, STOP and report it.

## Step 6 — Hand off
1. Run all local checks and confirm they pass.
2. Push the branch.
3. Open a pull request into `main` (with `gh pr create`), using the description
   required by `CLAUDE.md` Section 4: the plain-language summary for the Founder; the
   approved spec on a line of its own, written exactly
   `Spec: docs/specs/<feature-name>.md` with no bullet, bold, or backticks; the risk
   level; the Claude model used and the Gemini version from the `[test-author]` commit;
   and every change to `tests/conftest.py`.
4. Say **"Ready for review."** and give the Founder the pull request link.

## Step 7 — STOP: Review
Codex reviews automatically, and the automatic checks run on GitHub. Wait for the
Founder to say the review is in.

Then read the review comments and check results (with `gh pr view` and
`gh pr checks`), and respond per `CLAUDE.md` Section 4: fix findings, push, and
summarize what changed. **Maximum 2 rounds**, then escalate — to the architect
subagent for design questions, or to the Founder for clinical or priority questions.

If Codex raises a **spec concern**, bring it to the Founder: they must write a yes or
no answer on the pull request before merging. A spec change goes through a new spec
pull request (Step 3).

## Step 8 — STOP: Release (Gate 3)
Tell the Founder:
- whether every automatic check and guard check is green (the guard check
  `clinical-signoffs` fails if any golden-set row is still unverified);
- whether any P0 or P1 findings remain open. Either one blocks release unless the
  Founder records an override in `docs/OVERRIDES.md` with a reason and a fix-by date —
  and these can never be overridden: wrong clinical content, PHI exposed, an
  acceptance test that was edited or tampered with, a failed golden-set test, a login or permission hole in an app
  classified Internal confidential or PHI;
- whether every spec concern has the Founder's written answer;
- exactly how to try the feature by hand, including a few golden-set cases on screen
  for risk level 2 and up.

**Never merge.** The Founder approves and merges on GitHub. That is the release
approval. Merging is not deployment: putting the change in front of users is a
separate step the Founder owns (charter Section 11).
