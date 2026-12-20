---
name: reverse-engineer-prototype
description: Turns a vibe-coded prototype (AI Studio, Bolt, Lovable, v0, or similar) into a production-grade app. Use when the user has a working prototype they want rebuilt properly, or asks to "reverse engineer," "productionize," or "rebuild" a prototype into the real app.
---

# Reverse-Engineering a Prototype into a Production App

Rebuild a vibe-coded prototype as a modular, production-grade app — one
module at a time, each verified against the prototype's real behavior
before moving to the next. Follow every step in order. Don't skip ahead.

This is the **prototype rebuild track** in `TEAM_CHARTER.md` (Section 10).
Follow the charter; if anything here conflicts with it, the charter wins.

This skill relies on the `project-docs-templates` skill for document
structures — no template files need to exist in the project itself.

## Core rules

- **The prototype is evidence, not the spec.** The Founder decides which
  behaviors carry over.
- **Every clinical fact found in the prototype is unverified until the
  Founder confirms it.** Prototypes often contain clinical details an AI
  invented, and they look convincing because the app works.
- **Rebuild from the approved specs, never from the prototype's code.**
  Never build on top of it or copy its code.

## Who does what

| Steps | Role |
|---|---|
| Setup and Steps 1–4 | **Architect** (building mode) — documents only, no application code |
| Step 5 | Each module goes through the **feature track**: Test Author → Engineer → automatic checks → Reviewer → Founder approval |
| Step 6 | **Founder**, with the Engineer's help |

Note: CLAUDE.md's default is to prefer modifying existing code over
rewriting it. This skill is an intentional, scoped exception — a
vibe-coded exploratory prototype wasn't built to CLAUDE.md's standards
(no tests, no architecture, no ADRs), so treating it as reference and
building the real implementation fresh is the right call here, not a
violation of that default.

## Setup

Confirm with the Founder:
1. `docs/PROJECT_BRIEF.md` exists and records a **Build** decision. If not,
   stop — the decision to rebuild comes first, in brainstorming mode.
2. The prototype's exported source code is in `reference/prototype/`
   (reference only).
3. You are working inside the real production project, not the prototype
   folder.

**Before proceeding to Step 1**, confirm the `project-docs-templates`
skill is installed and available — every step below depends on it for
document structure. If it can't be found, stop and tell the Founder.
Do not invent document structures from general knowledge as a silent
fallback; an inconsistent, unverified structure is worse than stopping
to ask.

## Step 1 — Extract requirements and domain model from the prototype's real behavior (Architect)

Read through the prototype source. Write a plain-language requirements
document covering every screen/feature and what it does, what data it
collects/stores/displays, inferred edge cases and validation, and any
business rules (not just UI behavior).

Save this to `docs/prd/[app-name]-prototype-requirements.md`, using the
PRD structure from the project-docs-templates skill.

Alongside it, extract the domain model: the core entities, how they
relate to each other, meaningful events/state transitions, and business
rules that aren't obvious from the UI. Save this to
`docs/domain/[app-name]-domain-model.md`, using the domain model structure
from the project-docs-templates skill. This comes from the same source
material as the requirements doc — it's a different lens on the same
prototype, not a separate research step.

Also record:
- **A prototype-only list** in the requirements doc: fake data, hard-coded
  values, missing login, missing access control, missing error handling,
  missing tests, and anything else that would not be acceptable in
  production.
- **Every clinical fact found in the prototype** — drug, tier, storage
  rule, REMS requirement, dose, payer rule, or anything similar — in
  `docs/clinical/DATA_DICTIONARY.md`, with Source = "prototype" and
  Verification status = **UNVERIFIED**.

These documents go to the Founder in a spec pull request: they change only
`docs/`, in commits labeled `[spec]` (charter Section 6), and Codex reviews
them before the Founder approves.

If the prototype's source code is too convoluted to determine the exact
business rules for a given feature — messy state management, tangled
component trees, logic that isn't clearly traceable — stop and ask the
Founder to explain the expected behavior for that specific feature rather
than guessing from unclear code.

Then stop and tell the Founder:
1. Open the requirements and domain model next to the running prototype,
   click through every feature, and confirm or correct them.
2. **Decide what to keep** — which behaviors carry over, which are dropped,
   and which change. **(Gate 1)**
3. **Verify every clinical fact** in the data dictionary. **(Gate 2)**

Do not continue until the Founder has done all three.

## Step 2 — Propose the architecture (Architect)

Based on the approved requirements and domain model, propose a
production-grade architecture: module/folder structure, what logic should
be deterministic code vs. what needs an LLM call (respecting the
deterministic boundary — no generative AI in a live clinical request
path), how data flows between modules, and what needs tests. Explain it in
plain terms. Include real alternatives considered, not just the chosen
approach.

Also propose the **data classification** and draft the **threat model** in
`docs/SECURITY.md`, using the security file structure from the
project-docs-templates skill.

Stop and let the Founder review it. This step approves a plan, not code.
Once the Founder agrees, record the architecture as an ADR at
`docs/adr/000X-[app-name]-architecture.md`, using the ADR structure from
the project-docs-templates skill.

## Step 3 — Define the data model (Architect)

Based on the architecture and domain model, define the actual data model:
tables/collections, schemas, ownership (which module owns writes to
each), retention, indexes, and audit requirements. Flag anything
sensitive (PII/PHI) — that usually drives both the retention answer and
whether audit tracking is required. Explicitly define audit requirements
for each table: does this need to track who created or modified a
record, and when? Default to yes for anything clinical, financial, or
compliance-relevant. Apply the `clinical-schema-integrity` and
`clinical-state-machines` skills where they fit.

Save this to `docs/data/[app-name]-data-model.md`, using the data model
structure from the project-docs-templates skill.

## Step 4 — Build the implementation plan as feature specs (Architect)

Break the architecture and data model into an ordered list of modules to
build one at a time, starting with the simplest/most foundational. The
first module is the **tracer bullet**: the thinnest slice that proves the
riskiest part works end to end.

Write **each module as its own feature spec** in `docs/specs/`, using the
feature spec structure from the project-docs-templates skill, and list
them in order in the spec index `docs/specs/README.md`. Each spec's
acceptance criteria describe the behavior the Founder chose to keep in
Step 1 — not everything the prototype happened to do.

Give each module spec a risk level (charter Section 4a). For each module whose
risk level calls for a golden set, propose scenarios — including tricky and
boundary cases — in `docs/clinical/golden_sets/[module-name].csv`. Who writes
the answers follows the risk level: at levels 1–2 the Architect may draft them
with cited sources for the Founder to verify; at level 3+ the Founder writes them
without seeing an AI draft, a second pharmacist verifies them, and the
compliance team's answer is recorded before building.

Present the specs to the Founder for approval (Gates 1 and 2), one module
at a time or all together, as the Founder prefers. Specs travel in their own
pull request, never mixed with code; Codex reviews each spec pull request for
gaps first.

## Step 5 — Build one module at a time (feature track)

For each module, in order, run the full feature track from the charter:

1. The **Test Author** writes acceptance tests from the approved spec and
   golden set.
2. The **Engineer** builds just that module, on its own branch, until the
   tests pass. It may look at `reference/prototype/` to understand
   behavior, but never copies code from it. Don't start on any other
   module.
3. The **automatic checks** and the **Reviewer** check the pull request.
4. At the release gate **(Gate 3)**, the Engineer tells the Founder exactly
   how to test the module by hand against the running prototype. The
   Founder confirms it matches the behavior they chose to keep, then
   approves and merges.

If the Founder reports a mismatch, treat it as a bug: write a failing test
first (per CLAUDE.md), using the bug report structure from the
project-docs-templates skill if it's non-trivial, then fix it.

For apps where the core value is data transformation or business logic
(e.g. structured extraction, formatting, calculations) rather than UI
interaction, prioritize testing that logic over testing UI component
rendering — rendering tests tend to be brittle and low-signal, while
correctness of the underlying transformation is usually what actually
matters and what's actually risky if wrong.

## Step 6 — Final comparison pass (Founder)

Once every module is built and merged, walk the Founder through manually
verifying every kept feature in the requirements doc against the finished
app, side by side with the original prototype, one more time before
calling the rebuild complete. Before the first release, the charter's
pre-release steps apply: a security review of the whole app and sign-off
on any items in `docs/SECURITY.md` that need a human decision.
