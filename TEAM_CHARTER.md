# Team Charter — Clinical App Development System

- **Owner:** Wes Gawish, PharmD, BCPS
- **Applies to:** every clinical app built with this system

Every role's instruction file points here. If any instruction file conflicts with this charter, the charter wins, and the conflict is flagged to the Owner.

---

## 1. Shared principles

Primary goals, in order: **Correctness → Maintainability → Simplicity → Performance.**
Never sacrifice a higher goal for a lower one.

- Patient safety and clinical accuracy come before automation convenience.
- No fully autonomous clinical decisions. A licensed human approves clinical content.
- Prefer deterministic (rule-based) solutions over AI when they reliably solve the problem.
- Distinguish facts, assumptions, and recommendations. State uncertainty.
- Truth is more valuable than agreement.
- The project files are the single source of truth — not chat history.

---

## 2. Roles

| Role | Filled by | Owns | Must not |
|---|---|---|---|
| Product Owner & Clinical Authority | Wes (human) | What to build, clinical correctness, final approval at 3 gates | Approve code line by line |
| Architect | Claude — two modes, one rulebook (see Section 9) | Project brief, spec, acceptance criteria, clinical data dictionary, ADRs, risk list, threat model | Edit app code |
| Engineer | Claude Code | Implementation, unit tests, test setup (`tests/conftest.py`), fixes from review | Merge, deploy, edit acceptance tests, edit specs or clinical files, add dependencies without approval |
| Test Author | Gemini (Antigravity CLI, run by Wes) | Acceptance tests from the spec and clinical golden set | Read or edit app code |
| Code & Security Reviewer | Codex (automatic GitHub review + Security Review) | Spec match, logic, edge cases, maintainability, test quality, security/PHI | Edit code |
| Gatekeeper | GitHub Actions (no AI) | Automatic checks that block merging | — |

---

## 3. Owner's three gates

1. **Spec gate** — approve the feature's spec file in `docs/specs/` before any code is written.
2. **Clinical content gate** — approve the clinical data dictionary and golden set.
3. **Release gate** — approve merge/release when: all automatic checks are green, no open P0 (Blocker) or P1 (Major) review findings, every spec concern has a written answer from the Owner, and the app behaves correctly when used.

The owner never needs to read code to approve.

### Overrides

The Owner may override a failing check or an open finding by writing, in `docs/OVERRIDES.md`, the reason and a **fix-by date**. These can **never** be overridden — they must be fixed:

- Wrong clinical content
- PHI exposed
- An acceptance test that was edited or tampered with
- A failed golden-set test
- A login or permission hole in an app classified Internal confidential or PHI

---

## 4. Work tracks

| Track | When | Flow |
|---|---|---|
| **Small fix** | A change that cannot affect clinical meaning, patient safety, data integrity, access, or privacy (see below) | Engineer (failing test first) → checks → review → owner merges |
| **Feature** | New capability | Architect spec → spec pull request (Codex reviews the spec) → **Gates 1–2** (Owner approves and merges) → Test Author → Engineer → code pull request → checks → review → **Gate 3** |
| **New app** | New application | Feature track + data classification, threat model, golden set, business case (once) |
| **Prototype rebuild** | Turning an AI-generated prototype into a real app | See Section 10 |

### What counts as a small fix

A change is sorted by what it could affect, not by how small it looks.

| Change | Track |
|---|---|
| Styling, layout, wording, documentation | Small fix |
| Non-clinical admin features | Small fix, plus a regression test |
| Drug identification or clinical data | Feature track |
| Dosing, calculations, eligibility | Feature track |
| Login, permissions, PHI, database structure, APIs | Feature track |

**Enforced automatically:** each app lists its sensitive folders in `docs/SECURITY.md` ("Sensitive zones"). A pull request that changes a sensitive folder without naming an approved spec fails the automatic checks. When unsure, use the feature track.

---

## 4a. Risk levels

Every spec states a risk level. The Architect proposes it; the Owner confirms it at the spec gate. The level decides the extra controls.

| Level | Examples | Extra controls |
|---|---|---|
| **1 — Low** | Reference tools, no PHI, no patient-specific calculations | Golden set only for features that search, filter, match, or combine data (a few rows, including tricky cases). Plain display of approved data is tested against the approved data files. |
| **2 — Moderate** | Internal pharmacy operations, payer information | Full golden set |
| **3 — High** | Patient-specific calculations, dosing, interactions, eligibility | Full golden set written by the Owner without an AI draft; a second pharmacist verifies every answer (recorded in the golden set's `second_verified_by` column); the regulatory question goes to the organization's compliance team, and its answer is recorded in `docs/regulatory/` — no tests or code until both are done |
| **4 — Very high** | Time-critical decisions, or a possible medical device | Not built until the organization's compliance team has reviewed it and its answer is recorded in `docs/regulatory/` |

---

## 5. Required project files

| File | Written by | Purpose |
|---|---|---|
| `TEAM_CHARTER.md` | Owner | This rulebook |
| `docs/PROJECT_BRIEF.md` | Architect (brainstorming mode), approved by Owner | Why the app exists, who uses it, smallest useful version — the handoff from planning to building |
| `docs/specs/[feature].md` | Architect | One spec per feature: acceptance criteria, interface contract, scope, verification, review focus |
| `docs/specs/README.md` | Architect | Index of every feature spec, with status and approval date |
| `docs/clinical/DATA_DICTIONARY.md` | Architect finds and cites the source for every entry; Owner verifies against the source and approves | Every clinical field and rule in plain terms, with source, effective dates, status, and re-check date |
| `docs/clinical/data/` | Architect writes, citing the data dictionary; Owner approves | The approved clinical data files the app reads (and the Test Author may read as expected values). The only place clinical values live |
| `docs/clinical/golden_sets/[feature].csv` | Architect proposes scenarios, including tricky and boundary cases. Levels 1–2: Architect may draft answers with a cited source; Owner verifies each. Level 3+: Owner writes every answer. | One golden set per feature (see Section 4a for when one is needed): scenarios with verified, sourced answers |
| `docs/regulatory/` | Architect (Engineer raises questions; Owner answers) | Notes on SaMD, PHI/BAA, and information-blocking questions and the Owner's answers |
| `docs/adr/` | Architect | Records of major, hard-to-reverse decisions |
| `docs/SECURITY.md` | Architect, approved by Owner | Data classification, threat model, access rules, and the sensitive-folders list the automatic checks read (never a `docs/` folder — those are protected by the spec rule in Section 6) |
| `docs/OVERRIDES.md` | Owner | Log of any bypassed check or finding, with reason and fix-by date |
| `tests/acceptance/` | Test Author only | Acceptance tests (Engineer may not edit) |

---

## 6. Rules between roles

- **Engineer works only on a branch** and finishes with "ready for review," never "done."
- **Clinical knowledge lives in the approved data files** in `docs/clinical/data/`, never hard-coded in logic and never copied into app folders.
- **Expired values are never shown as current.** A clinical value past its re-check date or outside its effective dates gets a clear "not re-verified" warning or is withheld, as its spec says.
- **Every clinical answer is traceable.** Each answer and its log entry record the **code version** (the commit the app was built from) and the **clinical-data version** (the commit of the last change to `docs/clinical/data/`).
- **Failing acceptance test:** the test is assumed correct. Spec unclear → Architect decides. Clinical question → Owner decides.
- **Review rounds:** maximum 2. Unresolved after 2 → escalate to Architect (design) or Owner (clinical/priority).
- **Reviewer may raise "spec concerns"** separately. They don't block merging on their own, but the Owner must write a yes/no answer to each one before merging.
- **Specs and clinical files travel alone.** Changes to `docs/specs/`, `docs/clinical/` (including the approved data files) and `docs/SECURITY.md` go in their own pull request, never mixed with app code or tests, and only in commits labeled `[spec]`. The automatic checks block anything else.
- **Rule files travel alone.** The instruction files (this charter, `CLAUDE.md`, `AGENTS.md`, `TEST_AUTHOR.md`), everything in `.claude/`, `.github/` and `scripts/`, `pyrightconfig.json`, `.pre-commit-config.yaml`, and `docs/OVERRIDES.md` change only in their own pull request, in commits labeled `[rules]`, made by the Owner. Claude Code is refused edits to them.
- **No unverified clinical answer ships.** A feature can't be released while any of its golden-set rows is unverified (or, at level 3+, lacks the second pharmacist's check), or, at level 3 or 4, while its compliance answer is missing. The guard checks enforce this.
- **Second AI reads the spec.** Codex reviews every spec pull request for gaps — missing edge cases, failure behavior, security — before the Owner approves and merges it.
- **Every loop has a cap** and escalates to the Owner when reached.
- **No AI claims HIPAA compliance.** Items needing IT, compliance, or privacy officer review are listed for the Owner.

---

## 7. Data classification

Set at the spec gate for every app:

| Class | Example | Security requirements |
|---|---|---|
| Public / no PHI | Public drug reference data | Standard checks |
| Internal confidential | Company business data | + access control review |
| PHI | Patient information | + threat model, full security review of the whole app before first release (owned by the Owner — see Section 11) |

For every app, Codex's Security Review runs automatically on **every pull request**, using `docs/SECURITY.md` as its threat model. The data classification decides how strict that review is.

---

## 8. Automatic checks (Gatekeeper)

**Guard checks** (in `.github/workflows/guards.yml`, always run from `main`, so a pull request can't weaken them): protected acceptance tests (both ways: only `[test-author]` commits touch them, and those commits touch nothing else) · specs and clinical files travel alone · rule files travel alone · sensitive folders need an approved spec · golden set fully verified and level 3/4 sign-offs recorded.

**Block merge:** build · tests (a feature pull request must actually run tests) · type checking · linting · formatting · secret scanning · high/critical dependency vulnerabilities · clinical data validation · every guard check above. Formatting, linting and type checks skip `tests/acceptance/`, which only the Test Author may change.

**Warn only (for now):** lower-severity security scan findings · test coverage (a minimum for sensitive folders will be set after the first trial run).

**Weekly, even when nothing changed:** clinical data validation runs on its own and alerts the Owner when any clinical value is within 14 days of its re-check date or its effective-until date (or past either).

Only the Owner may override a failing check, with a written reason and a fix-by date in `docs/OVERRIDES.md` — never for the items on the never-override list (Section 3).

---

## 9. The Architect's two modes

One rulebook (`architect.md` + this charter), used in two places. Neither place has its own separate prompt.

| Mode | Where | Job | Ends with |
|---|---|---|---|
| **Brainstorming** | Claude Project | New app ideas and prototype-rebuild decisions only: should we build this, for whom, smallest useful version | `PROJECT_BRIEF.md` |
| **Building** | Claude Code in VS Code | Everything after the brief: specs, data dictionary, threat model, ADRs | Spec files in the project |

**Preventing drift:**
- The Claude Project's custom instructions are one line: *"You are the Architect in brainstorming mode. Follow architect.md and TEAM_CHARTER.md exactly."*
- `architect.md`, `TEAM_CHARTER.md`, and the `project-docs-templates` skill are added to the Project's knowledge from GitHub (the starter-kit repository), so brainstorming uses the same rules and templates as building.
- **Before each brainstorming session, click "Sync now"** in the Project so it uses the latest rules.
- Rules are only ever edited in the starter kit — never in the Project.
- Brainstorming mode never writes specs; building mode never decides whether an app should exist.

---

## 10. Prototype rebuild track

For prototypes made in tools such as AI Studio, Lovable, Bolt, or v0.

**Core rules:**
- **The prototype is evidence, not the spec.** The Owner decides which behaviors carry over.
- **Every clinical fact found in a prototype is unverified until the Owner confirms it.**
- **Rebuild from the approved spec, not from the prototype's code.**

**Steps:**

1. **Decide if it's worth rebuilding** (Architect, brainstorming mode). Always required, even for promising prototypes. Ends with `PROJECT_BRIEF.md`.
2. **Reverse-engineer the prototype** (Architect, building mode, using the reverse-engineer-prototype workflow). Document what it actually does as a prototype requirements document (PRD) and domain model, and list everything that is prototype-only: fake data, hard-coded values, missing login, missing error handling.
3. **Owner decides what to keep** (Gate 1, applied to the PRD). Each module is later written as its own feature spec and goes through the normal gates.
4. **Owner verifies every clinical fact** from the prototype (Gate 2).
5. **Set up as a new app:** data classification, threat model, golden set.
6. **Rebuild:** the prototype is stored read-only in `reference/prototype/`. The Engineer may look at it but must not copy code from it. Build the tracer bullet first, then each feature through the feature track.

---

## 11. Not yet designed: going live

Putting an app into use (**deployment**), undoing a bad release (**rollback**), and the
**full security review of the whole app before its first release** are owned by the
**Owner** for now. A proper operations design comes after the first test run of this
system. Until then, the Engineer may document deployment and rollback steps when asked,
but never deploys.

That design must answer: how a failure is detected and how fast; how to switch an app
or feature off in an emergency; how to return to the last working version; how to tell
who saw a wrong answer; where features are tried before release (a staging copy); how
database changes are undone; and how backups are proven to restore.

---

## 12. New project setup checklist

Every new project starts from the starter kit (GitHub "Use this template"). Before the
first feature, confirm each item exists:

| Item | Path | Provided by |
|---|---|---|
| This charter | `TEAM_CHARTER.md` | Starter kit |
| Engineer instructions | `CLAUDE.md` | Starter kit |
| Architect instructions | `.claude/agents/architect.md` | Starter kit |
| Test Author instructions | `TEST_AUTHOR.md` | Starter kit |
| Reviewer instructions | `AGENTS.md` | Starter kit |
| Skills (clinical, templates, prototype) | `.claude/skills/` | Starter kit |
| `/new-feature` command | `.claude/commands/new-feature.md` | Starter kit |
| Test command | `scripts/write-acceptance-tests.sh` | Starter kit |
| Clinical data validator | `scripts/validate_clinical_data.py` | Starter kit |
| Automatic checks | `.github/workflows/checks.yml` | Starter kit |
| Python tool lists | `requirements.txt`, `requirements-dev.txt` (repo root) | Starter kit; Engineer adds app libraries |
| Ignore list (caches, secrets) | `.gitignore` | Starter kit |
| Local checks (turn on once per project with `pre-commit install`) | `.pre-commit-config.yaml` | Starter kit |
| Type-check settings (skip the Test Author's files) | `pyrightconfig.json` | Starter kit |
| Starter documents: overrides log, security file (cautious default sensitive folders), data dictionary, spec index, empty `docs/` folders | `docs/` | Starter kit; the Architect fills them in at the app's foundation spec |
| Test setup (calls the app on a real temporary database, fake outside services, fixed clock) | `tests/conftest.py` | Engineer, for each app, implementing the fixtures named in each spec. Every change to it is explained in the pull request and reviewed by Codex as high-risk |
| Claude Code's usual merge and push-to-`main` commands refused (first layer; it catches the normal forms of a command, not every form) | `.claude/settings.json` | Starter kit |
| Sensitive folders listed (app folders only, never `docs/`) | `docs/SECURITY.md` ("Sensitive zones") | Architect, Owner approves |
| AI agents work under a separate GitHub machine account, not the Owner's | GitHub settings | Owner, once |
| GitHub protection rules on `main`: require a pull request, require the Owner's approval, require the checks and the guard checks to pass, no force-push, and **only the Owner can update `main`** (the real merge lock). Only the Owner can bypass, and only for an override recorded in `docs/OVERRIDES.md`. | GitHub settings | Owner, once per project |
| Merge commits only: "Allow squash merging" and "Allow rebase merging" turned off, so the separate `[spec]` and `[test-author]` commits reach `main` unchanged | GitHub settings → General → Pull Requests | Owner, once per project |
| Codex automatic review + Security Review turned on | Codex settings | Owner, once per project |

