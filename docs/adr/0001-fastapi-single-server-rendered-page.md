# ADR-0001: FastAPI backend with one server-rendered page (no separate frontend, no database)
- Status: Accepted
- Date: 2026-12-20

## Decision
CORE Storage Lookup is one FastAPI application. It serves a single HTML page
(search box, results shown on the same page) built on the server, plus one
small JSON endpoint carrying the same answer. There is no separate JavaScript
frontend and no database. The Founder chose this option ("Option A") in
brainstorming on 2026-12-20.

## Context
- The app is a deliberately tiny trial of the CORE process
  (`docs/PROJECT_BRIEF.md`): one user (the Founder), three products at most,
  public FDA labeling, no PHI, no AI, no login, no database, no editing screen.
- The point of the trial is the process, not the app. The architecture should
  add as little moving machinery as possible while still exercising every
  automatic check (Python build, tests, type checking, linting, formatting,
  clinical data validation, guard checks).
- Clinical values must come only from the approved data files in
  `docs/clinical/data/` (charter Section 6), and every answer must carry the
  code version and the clinical-data version.
- The starter kit assumes FastAPI on Python, with an optional Next.js frontend
  that the checks skip when `frontend/package.json` is absent.

## Alternatives considered
- **Option B: separate JavaScript frontend (Next.js) over a JSON API.** Two
  toolchains, two sets of checks (Node install, ESLint, Prettier, TypeScript,
  npm audit), cross-origin setup, and twice the surface for the Reviewer, all
  for one page used by one person. Not chosen: the cost is out of proportion,
  and it would make the trial measure frontend setup more than the process.
- **Option C: static or command-line tool.** (1) A command-line script that
  reads the data file and prints the answer, or (2) a static HTML page
  generated ahead of time. The script skips the web stack the real apps will
  use, so the trial would not test it. The static page would compute the
  "not re-verified" warning at build time, so the warning would go stale
  between builds, which breaks the freshness rule. Not chosen.
- **Option D: JSON API only, no page.** Easiest to test, but the Founder
  would need a separate tool to use it, and there is nothing to try by hand
  at Gate 3. Not chosen as the only interface; kept as the second route
  beside the page (see Consequences).

## Rationale
- Smallest design that meets the brief's MVP and still runs through every
  check the real apps will face.
- One process, one language, one set of checks. Nothing to deploy beyond
  what the Founder runs locally for the trial.
- No AI and no external calls at runtime: the app only reads files that were
  approved through a spec pull request. The deterministic boundary (CLAUDE.md
  Section 10.2) holds by construction.
- Easy to reverse (see Reversal cost).

## Consequences
**Easier**
- One codebase, one test client. The Test Author tests the JSON endpoint for
  exact values and the page for display and escaping, both through the
  `client` fixture.
- The frontend checks in `checks.yml` skip automatically (no
  `frontend/package.json`).

**Harder or ruled out**
- No rich client-side behavior (instant search, autocomplete). Fine for the
  brief, which excludes partial and fuzzy search anyway.
- The page reflects what the user typed back to them, so it must escape
  every value it writes into HTML (cross-site scripting risk; see
  `docs/SECURITY.md`).

**No database.** The brief excludes one. The app reads the approved data file
and the data dictionary from disk at start-up and keeps them in memory. As a
result:
- The spec's test fixtures do not include a database. `tests/conftest.py`'s
  starter `client` fixture depends on `database_url` and calls
  `create_app(database_url=...)`. That starter contract doesn't fit this app;
  the Engineer, who owns `tests/conftest.py`, adjusts it to the fixtures
  named in the spec.
- `requirements.txt` lists `sqlalchemy` and `alembic`, which this app won't
  use. They still get scanned for vulnerabilities and installed in CI.
  Removing them is a dependency change the Founder approves.

**How the app finds its clinical data and its version labels (contract level;
the implementation is the Engineer's).**
- The app reads clinical values from exactly one file,
  `docs/clinical/data/storage.json`, and reads approval status, effective
  dates, and re-check dates from `docs/clinical/DATA_DICTIONARY.md`. It reads
  both once at start-up, at fixed paths relative to the repository root.
  Tests may point it at other copies. It never reads clinical values from
  code, environment variables, the network, or anywhere else.
- The two version labels are supplied to the app when it starts, through the
  environment variables `APP_CODE_VERSION` (the commit the app was built from)
  and `APP_CLINICAL_DATA_VERSION` (the commit of the last change to
  `docs/clinical/data/`). Whoever starts the app sets them, for example from
  git. If either is missing or empty, the app refuses to start. It never
  serves an answer it cannot trace.
- Any problem with the data file, the dictionary, an entry's approval, or a
  version label stops start-up with a clear error. The spec defines the exact
  cases.

**Security, PHI, and auditability.** No PHI by design (data classification
proposed as Public / no PHI). The search term is the only free-text input. It
is escaped on the page and is not written to logs. Each answer, and its log
entry, carries both version labels.

**Open questions for the Founder (this ADR does not decide them)**
1. **Templating dependency.** Building HTML on the server in FastAPI usually
   means Jinja2, which is not in `requirements.txt`. Adding it is the
   Founder's decision.
   - *Recommended:* add Jinja2 with automatic escaping on for every template,
     and never mark a value derived from user input or data as "safe." With
     automatic escaping (the technical term is *autoescaping*), every value is
     escaped unless someone deliberately opts out. That safe default is worth
     one widely used dependency, and it is FastAPI's conventional pattern.
   - *Alternative:* no new dependency. Build the HTML in Python and escape
     every value explicitly with the standard library's `html.escape`. This
     works, but it relies on never forgetting a single value. One missed call
     is a cross-site scripting hole.
   - Either way, the spec's escaping criterion (AC-15) is the same test.
2. **Clinical-data version and the dictionary.** The app takes approval status
   and dates from `DATA_DICTIONARY.md`, but the charter defines the
   clinical-data version as the last change to `docs/clinical/data/` only. An
   approval or expiry that changes only the dictionary would not change the
   label. *Recommended:* the Founder widens the definition to "the commit of
   the last change to `docs/clinical/data/` or
   `docs/clinical/DATA_DICTIONARY.md`." That is a charter change, so a
   `[rules]` pull request by the Founder. See the spec's open questions.
3. **Unused dependencies.** Remove `sqlalchemy` and `alembic` from
   `requirements.txt` for this app? *Recommended:* yes, in the code pull
   request, with the Founder's approval.

## Reversal cost
Low. The clinical logic (loading, approval checks, matching, freshness) sits
in its own folder (`backend/clinical/`), apart from the HTML. The JSON
endpoint already exists. A separate frontend could be added later over that
endpoint without touching the clinical logic. Adding a database later would
be a new ADR plus a data model, and the file-based approval check would move
with it. Expect about a day of rework at this app's size.
