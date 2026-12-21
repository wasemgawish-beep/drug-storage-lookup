# CORE Storage Lookup

A deliberately tiny app for trying out the CORE process end to end
(`docs/PROJECT_BRIEF.md`). You type a drug's brand or generic name, and it shows
how the **unopened** product must be stored, copied word for word from its FDA
label, with the label link and version under the answer.

It currently holds one product: ELIQUIS (apixaban) tablet, film coated
(`docs/specs/eliquis-storage-lookup.md`). It is for the Founder's own use during
the trial. There is no login, no database, no patient data, and no AI.

## Set up (once)

Needs Python 3.12 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pre-commit install --hook-type pre-commit --hook-type pre-push
```

## Run it

The app must be told which code and clinical data it is running, so every answer
can be traced. Take both labels from git:

```bash
export APP_CODE_VERSION=$(git rev-parse --short HEAD)
export APP_CLINICAL_DATA_VERSION=$(git log -1 --format=%h -- docs/clinical/data/)
uvicorn backend.main:create_app_from_env --factory --port 8000
```

Then open http://127.0.0.1:8000 and type a name.

- **Code version** is the commit the app is running.
- **Clinical-data version** is the last commit that changed `docs/clinical/data/`.

If either label is missing, or the data file is missing, malformed, or contains
anything not approved by the Founder, the app **refuses to start** and prints the
reason (for example `version_label_missing` or `entry_not_approved`). It never
runs half-working. The app reads its data once, at start-up: after changing the
data, restart it.

There is also a JSON version of every answer, for checking by hand or by script:
`http://127.0.0.1:8000/api/storage?name=Eliquis`.

## What you see

- **Matching:** the whole brand or generic name, in any capitals, with spaces
  before or after ignored. Partial names and misspellings are "not found", on
  purpose.
- **Each result:** brand, generic name, and dosage form; the label's full storage
  statement; the temperature range; and, only when the label states them,
  excursions, freezing, light, and moisture instructions; then the label link and
  version, and the date the Founder last verified the values.
- **"Not re-verified since [date]":** shown on a result when today is past its
  re-check date or outside its effective dates. The values are still shown; the
  warning says they haven't been checked against the label again since that date.
- **Not found:** `No storage information found for "<name>".`

> **For the Founder to review (clinical framing):** the descriptions above of what
> the storage fields and the warning *mean* are the Engineer's wording. Please
> confirm or correct them before this ships.

## Logs

Each lookup writes one JSON line to the terminal: which route, the outcome, the
product IDs, which of them carried the warning, and both version labels. **The name
you typed is never logged**, including in the web server's own access log.

## Tests and checks

```bash
pytest tests                      # acceptance tests and unit tests
black --check . --extend-exclude '^/tests/acceptance/'
ruff check . --extend-exclude tests/acceptance
pyright
```

`tests/acceptance/` is written only by the Test Author. Never edit it.

## Undo a bad version (rollback)

Deployment is the Founder's (charter Section 11). For the trial, the app runs only
on the Founder's machine, so going back to the last good version is:

1. Stop the app (Ctrl+C).
2. `git checkout <last good commit on main>`
3. Set the two labels again (see "Run it") and start the app.

There is no monitoring or alerting: the app runs locally, by hand, for one user.
That is a deliberate gap for the trial, not an oversight.
