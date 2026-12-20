---
name: project-docs-templates
description: Standard document structures for project briefs, feature specs and the spec index, ADRs, clinical data dictionaries, golden sets, security files, bug reports, tasks, PRDs, domain models, and data models. Use whenever creating one of these documents for any project, so every project follows the same structure without needing template files copied into it.
---

# Project Documentation Templates

When creating any of the documents below, follow its structure exactly.
Create the actual file directly in the project's `docs/[type]/` folder
(creating that folder if it doesn't exist) — never require a pre-existing
template file in the project itself. This skill IS the template.

## ADR (Architecture Decision Record)

Path: `docs/adr/000X-[short-title].md`

```
# ADR-XXXX: [Short decision title]
- Status: Proposed | Accepted | Superseded by ADR-XXXX
- Date: YYYY-MM-DD

## Decision
[What was decided, one or two sentences]

## Context
[What problem/constraints forced this]

## Alternatives considered
- Option A — description, why not chosen
- Option B — description, why not chosen

## Rationale
[Why the chosen option won]

## Consequences
[What gets easier, what gets harder, what this rules out — and any
impact on data security, PHI exposure, or auditability]

## Reversal cost
[How hard would this be to undo later, and what would it take?]
```

An ADR is written only after the Founder agrees to the decision. Status
starts at Accepted, not Proposed, unless the Founder asks to record a
proposal.

## Feature spec

Path: `docs/specs/[feature-name].md` — one file per feature.

Every acceptance criterion must state an exact input and the exact expected
result, so the Test Author can write a test from it before any code exists.

```
# Spec: [Feature name]
- Status: Draft | Approved by Founder (YYYY-MM-DD)
  (Any edit after approval sets this back to Draft until re-approved.)
- Track: Feature | New app | Prototype rebuild
- Data classification: Public / no PHI | Internal confidential | PHI
- Risk level: [1 | 2 | 3 | 4] — [Low | Moderate | High | Very high]: [one sentence why]
  (The line must start "- Risk level: " followed by the digit; the guard checks read it.)
  (charter Section 4a; Architect proposes, Founder confirms)

## Objective
[What outcome, and why now — one or two plain sentences]

## Decision context
[Decision, alternatives considered, rationale. Link related ADRs.]

## User stories
- As a [role], I want [action] so that [outcome]

## Acceptance criteria
- AC-1: Given [starting state], when [exact input/action], then [exact
  expected result]
- AC-2: [Failure case — invalid input, missing data, empty result,
  unauthorized user, external service down]

## Interface contract
[Exact endpoints, request fields and types, response fields and types,
and error responses (status code + body) that the tests will call]

### Test fixtures
- `client` — calls the app (tests run against a real temporary database)
- [fake external services this feature depends on, with modes: slow, down, error]
- [fixed clock, if the feature depends on dates or times]

### Version fields
- [field name] — code version: the commit the app was built from
- [field name] — clinical-data version: the commit of the last change to
  `docs/clinical/data/`
(Every clinical answer carries both.)

### Approved data files
[Files in `docs/clinical/data/` this feature reads — written by the Architect,
approved by the Founder; the tests may read them as expected values]

## Clinical content
[Data dictionary entries this feature uses. Any new entry is marked
UNVERIFIED until the Founder approves it.]

When a value is past its re-check date or outside its effective dates:
[Show a "not re-verified since [date]" warning | Withhold the answer — and
what the user sees instead]

## Applicable skills
[Which clinical skills apply and why — or "None apply" and why]

## Constraints and non-negotiables in play
[Which of the Engineer's non-negotiables this touches]

## Verification expectation
- VE-1: [What must be proven, including required failure-path behavior
  for anything touching login, PHI, or an external service]

## Scope boundary
- In scope:
- Out of scope:
- Deferred:

## Regulatory checklist
- SaMD: [answer, or open question — based on FDA's Clinical Decision
  Support Software guidance, naming the version used. Yes/unsure, or
  patient-specific recommendations → the organization's compliance team
  reviews before building]
- PHI / BAA: [answer, or open question]
- Information blocking: [answer, or open question]

## Review focus
[Risk areas the Reviewer should weight heavily]

## Open questions for the Founder
[Anything unresolved. The feature is blocked until each is answered.]
```

## Regulatory note (risk level 3 or 4)

Path: `docs/regulatory/[feature-name].md`

```
# Regulatory note: [Feature name]
- SaMD: [the Architect's proposed answer, naming the FDA guidance version]
- PHI / BAA: [answer]
- Information blocking: [answer]
- Compliance answer: [blank until the Founder records the compliance team's answer: (who, YYYY-MM-DD)]
```

The guard checks block a level 3 or 4 feature's code until the
`- Compliance answer:` line is filled in.

## Spec index

Path: `docs/specs/README.md`

```
# Feature specs

| Feature | File | Status | Approved | Notes |
|---|---|---|---|---|
| [Feature name] | [feature-name].md | Draft / Approved by Founder | YYYY-MM-DD | |
```

## Bug report

Path: `docs/bugs/[short-description].md`

```
# Bug: [Short description]

## Expected behavior
## Actual behavior
## Steps to reproduce
1.

## Environment
## Failing test
path/to/test_file::test_name (write this BEFORE the fix, per CLAUDE.md)

## Root cause (fill in once found)
## Fix summary (fill in once resolved)
```

## Task

Path: `docs/tasks/[short-description].md`

```
# Task: [Short description]

## Objective
## Steps
- [ ] Step 1

## Tracer bullet
[Thinnest slice proving the riskiest part works end-to-end]

## Definition of done
[Reference CLAUDE.md Section 8 — scale to task size]

## Engineering notes
- Why this design?
- Alternatives considered?
- Tradeoffs?
- Future scaling concerns?
```

## PRD (Product Requirements Document)

Path: `docs/prd/[initiative-name].md`

```
# PRD: [Product / initiative name]

## Problem
## Goals
## Non-goals
## Users / user stories
## Success metrics
## Constraints and assumptions
## Compliance & Security
[Regulatory frameworks, PHI/PII handling requirements, data isolation
rules, or audit obligations this initiative must follow. Leave as N/A if
genuinely not applicable — don't skip the check.]
## Related specs / ADRs
```

## Domain model

Path: `docs/domain/[app-name]-domain-model.md`

```
# Domain Model: [Project name]

## Entities
[Core nouns of the system]

## Relationships
## Events
[Meaningful state transitions / things that happen]

## Business concepts and rules
[Domain logic not obvious from the UI]

## Glossary
[Domain terms and what they actually mean here]
```

## Data model

Path: `docs/data/[app-name]-data-model.md`

```
# Data Model: [Project name]

## Tables / collections

### [table_name]
| Field | Type | Required | Notes |
|---|---|---|---|

- Owner: [module/service responsible for writes — per CLAUDE.md's
  architectural ownership rule]
- Retention: [how long, why; flag PII/PHI explicitly]
- Audit: [does this need created_by/updated_at, or a full audit log?
  Default yes for anything clinical, financial, or compliance-relevant]
- Indexes: [what's indexed and why]

## Relationships
[Foreign keys, on-delete/on-update behavior]

## Schema decisions worth flagging
[Non-obvious choices; significant ones may warrant their own ADR]
```

## Project brief

Path: `docs/PROJECT_BRIEF.md` — written in brainstorming mode, saved by the
Founder into the new project.

```
# Project Brief: [App name]
- Decision: Build | Don't build
- Date: YYYY-MM-DD
- Track: New app | Prototype rebuild

## Problem
[In the Founder's words]

## Users and stakeholders

## Current workflow and bottlenecks

## Why build this
[Business viability summary: who uses it, who benefits, alternatives,
why this is worth maintaining]

## Smallest useful version (MVP)
- In:
- Explicitly not in:

## AI vs. deterministic
[Is AI needed at all? Which parts are deterministic?]

## Expected data classification
[Public / no PHI | Internal confidential | PHI — and why]

## Key risks

## Open regulatory questions
[SaMD, PHI/BAA, information blocking — flagged, not resolved]

## Tracer bullet
[Thinnest end-to-end slice that tests the riskiest assumption]
```

## Clinical data dictionary

Path: `docs/clinical/DATA_DICTIONARY.md`

Every clinical field or rule the app uses. Nothing clinical may be used in
the app unless it appears here as Approved.

```
# Clinical Data Dictionary: [App name]

| Field / rule | Plain-language meaning | Allowed values or format | Source (link + version) | Effective from | Effective until | Status | Verification | Re-check |
|---|---|---|---|---|---|---|---|---|
| [name] | [meaning] | [values / format] | [link to FDA label, REMS program, payer document, guideline — and its version] / Founder / prototype | YYYY-MM-DD | YYYY-MM-DD or "open" | Draft / Approved / Expired / Replaced | UNVERIFIED / Approved by Founder YYYY-MM-DD | [How often, and the next date — or "not needed" and why] |
```

The Architect finds and cites the source for every entry; the Founder opens
the source and verifies before approving.

## Golden set

Path: `docs/clinical/golden_sets/[feature-name].csv` — one file per feature.

Scenarios with answers the Founder has verified. Whether a feature needs one
depends on its risk level (charter Section 4a): level 1 only for features
that search, filter, match, or combine data (a few rows); level 2+ always.

- The Architect proposes scenarios, including tricky and boundary cases
  (missing, zero, extreme, malformed, expired, wrong organization or role).
- Levels 1–2: the Architect may draft each expected answer with its cited
  `source`; the Founder verifies each against that source.
- At level 1, `source` may be the data dictionary entry the answer comes from.
- Level 3+: the Architect leaves answers blank; the Founder writes them, and
  a second pharmacist verifies them. Add `second_verified_by` and
  `second_verified_date` columns after `verified_date`; the Test Author skips
  rows where they are empty.
- `verified_by` and `verified_date` are filled only when the Founder confirms.
  The Test Author turns every row with a `verified_by` value into a test and
  skips rows without one — but the guard checks block the feature's release
  while any row is unverified. Verify it, or remove it in a spec pull request.

```
scenario_id,description,input_field_1,input_field_2,expected_field_1,expected_field_2,source,verified_by,verified_date
GS-001,[plain description],[value],[value],[expected],[expected],[link + version],[initials],YYYY-MM-DD
```

Column names after `description` (up to `source`) match this feature's
interface contract.

## Security file

Path: `docs/SECURITY.md`

```
# Security: [App name]

## Data classification
[Public / no PHI | Internal confidential | PHI — and why]

## Threat model
| Data | Who can access it | How it could leak or be misused | Safeguard |
|---|---|---|---|

## Access rules
[Roles, row-level scoping, multi-tenancy — see clinical-access-control]

## Sensitive zones
[Every app folder holding clinical logic, login or permissions, PHI
handling, or database structure — one per line, in this exact form, so the
automatic checks can read it. A change to any of them needs an approved
spec. Never list a `docs/` folder: specs and clinical files are protected
by the spec pull request rule instead.]
- `backend/clinical/` — [what it holds]
- `backend/auth/` — [what it holds]

## Items needing human sign-off
[IT, compliance, privacy officer, BAA — each with status]
```
