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
from disk at start-up and keeps it in memory. As a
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
- The app reads clinical values, approval status, and freshness dates from
  exactly one file, `docs/clinical/data/storage.json` (see ADR-0002). It never
  opens `docs/clinical/DATA_DICTIONARY.md`. The automatic checks keep the
  copied approval and dates equal to the dictionary. It reads the file once at
  start-up, at a fixed path relative to the repository root. Tests may point
  it at another copy. It never reads clinical values from code, environment
  variables, the network, or anywhere else.
- The two version labels are supplied to the app when it starts, through the
  environment variables `APP_CODE_VERSION` (the commit the app was built from)
  and `APP_CLINICAL_DATA_VERSION` (the commit of the last change to
  `docs/clinical/data/`). Whoever starts the app sets them, for example from
  git. If either is missing or empty, the app refuses to start. It never
  serves an answer it cannot trace.
- Any problem with the data file, an entry's copied approval, or a version
  label stops start-up with a clear error. The spec defines the exact
  cases.

**Security, PHI, and auditability.** No PHI by design (data classification
proposed as Public / no PHI). The search term is the only free-text input. It
is escaped on the page and is not written to logs. Each answer, and its log
entry, carries both version labels.

**Follow-up questions, resolved by the Founder on 2026-12-20**
1. **Templating dependency: Jinja2 is added.**
   - Autoescaping is always on, for every template.
   - No value derived from user input or data is ever marked "safe" (no
     `|safe`, no `Markup`).
   - Not chosen: building HTML in Python with `html.escape` on every value.
     It relies on never forgetting a single call.
   - The Engineer adds Jinja2 to `requirements.txt` in the code pull
     request.
2. **Clinical-data version and the dictionary: superseded by ADR-0002.**
   - Approval status and dates are now copied into
     `docs/clinical/data/storage.json`, so an approval changes the
     clinical-data version.
   - The charter's definition stays as it is.
3. **Unused dependencies: removed.** The Engineer removes `sqlalchemy` and
   `alembic` from `requirements.txt` in the code pull request.

## Reversal cost
Low. The clinical logic (loading, approval checks, matching, freshness) sits
in its own folder (`backend/clinical/`), apart from the HTML. The JSON
endpoint already exists. A separate frontend could be added later over that
endpoint without touching the clinical logic. Adding a database later would
be a new ADR plus a data model, and the file-based approval check would move
with it. Expect about a day of rework at this app's size.
