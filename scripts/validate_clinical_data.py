#!/usr/bin/env python3
"""Clinical data checker — part of the automatic checks (TEAM_CHARTER.md Section 8).

Checks the project's clinical files are complete and correctly formatted:

  docs/clinical/DATA_DICTIONARY.md   every clinical field and rule
  docs/clinical/golden_sets/*.csv    verified scenarios, one file per feature
  docs/clinical/data/*               the approved data files the app reads

It also checks the approval copy: when a JSON data
file copies approval information from the data dictionary, every copied value
must equal the dictionary. A mismatch fails the check on every pull request,
spec pull requests included.

Two ways to run it:

  python scripts/validate_clinical_data.py
      Every pull request. Fails on any format problem. Values that are past their
      re-check date or outside their effective dates are reported as warnings.

  python scripts/validate_clinical_data.py --expiring-within 14
      The weekly check. Fails (so GitHub opens an issue for the Owner) if any value
      is past, or within 14 days of, its re-check date or its effective-until date.

It never changes a file. It uses only Python's standard library.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLINICAL = ROOT / "docs" / "clinical"
DICTIONARY = CLINICAL / "DATA_DICTIONARY.md"
GOLDEN_DIR = CLINICAL / "golden_sets"
DATA_DIR = CLINICAL / "data"

# Data dictionary columns, in template order (project-docs-templates skill).
DICT_COLUMNS = [
    "field",
    "meaning",
    "allowed",
    "source",
    "effective_from",
    "effective_until",
    "status",
    "verification",
    "recheck",
]
STATUSES = {"draft", "approved", "expired", "replaced"}
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
APPROVED_RE = re.compile(r"^Approved by Founder \d{4}-\d{2}-\d{2}$", re.IGNORECASE)

GOLDEN_REQUIRED = [
    "scenario_id",
    "description",
    "source",
    "verified_by",
    "verified_date",
]


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.due: list[str] = []

    def error(self, where: str, msg: str) -> None:
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str) -> None:
        self.warnings.append(f"{where}: {msg}")


def parse_date(text: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(text.strip())
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Data dictionary
# --------------------------------------------------------------------------
def read_dictionary(rep: Report) -> list[dict[str, str]]:
    """Return the dictionary's rows as dicts keyed by DICT_COLUMNS."""
    if not DICTIONARY.exists():
        return []
    rows: list[dict[str, str]] = []
    table_lines = [
        (n, line.strip())
        for n, line in enumerate(DICTIONARY.read_text(encoding="utf-8").splitlines(), 1)
        if line.strip().startswith("|")
    ]
    if not table_lines:
        return []

    header_n, header = table_lines[0]
    header_cells = [c.strip() for c in header.strip("|").split("|")]
    if len(header_cells) != len(DICT_COLUMNS):
        rep.error(
            f"DATA_DICTIONARY.md line {header_n}",
            f"the table has {len(header_cells)} columns; the template has "
            f"{len(DICT_COLUMNS)} (Field / rule, Plain-language meaning, Allowed values or "
            "format, Source, Effective from, Effective until, Status, Verification, Re-check).",
        )
        return []

    for n, line in table_lines[1:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue  # the |---|---| separator line
        if len(cells) != len(DICT_COLUMNS):
            rep.error(
                f"DATA_DICTIONARY.md line {n}",
                f"has {len(cells)} cells, expected {len(DICT_COLUMNS)}.",
            )
            continue
        row = dict(zip(DICT_COLUMNS, cells))
        if row["field"].startswith("[") and row["field"].endswith("]"):
            continue  # an unfilled template placeholder row
        row["_line"] = str(n)
        rows.append(row)
    return rows


def check_dictionary(
    rows: list[dict[str, str]], rep: Report, today: dt.date, window: int | None
) -> None:
    seen: set[str] = set()
    for row in rows:
        name = row["field"] or "(unnamed)"
        where = f"DATA_DICTIONARY.md line {row['_line']} ({name})"

        if not row["field"]:
            rep.error(where, "the Field / rule name is empty.")
        elif row["field"].lower() in seen:
            rep.error(where, "this Field / rule name appears more than once.")
        seen.add(row["field"].lower())

        for col, label in [("meaning", "Plain-language meaning"), ("source", "Source")]:
            if not row[col]:
                rep.error(
                    where,
                    f"{label} is empty. Every clinical value cites where it came from.",
                )

        start = parse_date(row["effective_from"])
        if not start:
            rep.error(where, "Effective from must be a date (YYYY-MM-DD).")
        until_text = row["effective_until"].strip().lower()
        until = None
        if until_text != "open":
            until = parse_date(row["effective_until"])
            if not until:
                rep.error(
                    where, 'Effective until must be a date (YYYY-MM-DD) or "open".'
                )
            elif start and until < start:
                rep.error(where, "Effective until is before Effective from.")

        status = row["status"].strip().lower()
        if status not in STATUSES:
            rep.error(where, "Status must be Draft, Approved, Expired, or Replaced.")

        verification = row["verification"].strip()
        is_approved = bool(APPROVED_RE.match(verification))
        if not (is_approved or verification.upper() == "UNVERIFIED"):
            rep.error(
                where,
                'Verification must be "UNVERIFIED" or "Approved by Founder YYYY-MM-DD".',
            )
        if status == "approved" and not is_approved:
            rep.error(
                where,
                'Status is Approved, but Verification doesn\'t say "Approved by Founder <date>".',
            )
        if is_approved and status == "draft":
            rep.error(where, "Verification says approved, but Status is still Draft.")

        recheck_text = row["recheck"]
        recheck_dates = DATE_RE.findall(recheck_text)
        recheck = parse_date(recheck_dates[-1]) if recheck_dates else None
        if not recheck and "not needed" not in recheck_text.lower():
            rep.error(
                where,
                'Re-check must include the next re-check date (YYYY-MM-DD), or say "not needed" and why.',
            )

        # Freshness: only values that are in use (Approved) can go stale.
        if status != "approved":
            continue
        horizon = today + dt.timedelta(days=window or 0)
        for label, date in [
            ("re-check date", recheck),
            ("effective-until date", until),
        ]:
            if not date:
                continue
            if date < today:
                msg = f"past its {label} ({date})."
                rep.due.append(f"{name}: {msg}")
                rep.warn(where, msg + " It must not be shown as current.")
            elif window is not None and date <= horizon:
                rep.due.append(f"{name}: {label} is {date}, within {window} days.")


# --------------------------------------------------------------------------
# Golden sets
# --------------------------------------------------------------------------
def check_golden_sets(rep: Report) -> None:
    if not GOLDEN_DIR.exists():
        return
    for path in sorted(GOLDEN_DIR.glob("*.csv")):
        where_file = f"golden_sets/{path.name}"
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            header = reader.fieldnames or []
            missing = [c for c in GOLDEN_REQUIRED if c not in header]
            if missing:
                rep.error(where_file, f"missing column(s): {', '.join(missing)}.")
                continue
            has_second = "second_verified_by" in header
            if has_second and "second_verified_date" not in header:
                rep.error(
                    where_file,
                    "has second_verified_by but no second_verified_date column.",
                )
            ids: set[str] = set()
            for n, row in enumerate(reader, 2):
                where = f"{where_file} line {n}"
                sid = (row.get("scenario_id") or "").strip()
                if not sid:
                    rep.error(where, "scenario_id is empty.")
                elif sid in ids:
                    rep.error(where, f"scenario_id {sid} appears more than once.")
                ids.add(sid)
                if (row.get("verified_by") or "").strip():
                    if not parse_date(row.get("verified_date") or ""):
                        rep.error(
                            where,
                            "verified_by is filled, so verified_date must be a date (YYYY-MM-DD).",
                        )
                    if not (row.get("source") or "").strip():
                        rep.error(where, "a verified answer must cite its source.")
                second_filled = (
                    has_second and (row.get("second_verified_by") or "").strip()
                )
                if second_filled and not parse_date(
                    row.get("second_verified_date") or ""
                ):
                    rep.error(
                        where,
                        "second_verified_by is filled, so second_verified_date must be a date.",
                    )


# --------------------------------------------------------------------------
# Approved data files
# --------------------------------------------------------------------------
def data_file_fields(path: Path, rep: Report) -> set[str]:
    """Return the field names a data file uses (CSV header, or JSON record keys)."""
    where = f"clinical/data/{path.name}"
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as f:
            header = next(csv.reader(f), [])
        if not header:
            rep.error(where, "the CSV file has no header row.")
        return {h.strip() for h in header if h.strip()}
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            rep.error(where, f"isn't valid JSON ({exc.msg}, line {exc.lineno}).")
            return set()
        records = (
            data
            if isinstance(data, list)
            else data.get("records", []) if isinstance(data, dict) else []
        )
        if not isinstance(records, list) or not all(
            isinstance(r, dict) for r in records
        ):
            rep.error(
                where,
                'JSON data files must be a list of records, or {"records": [...]}.',
            )
            return set()
        return {k for r in records for k in r}
    rep.error(where, "data files must be .csv or .json.")
    return set()


def check_data_files(rows: list[dict[str, str]], rep: Report) -> None:
    if not DATA_DIR.exists():
        return
    by_name = {r["field"].strip().lower(): r for r in rows if r["field"]}
    for path in sorted(
        p for p in DATA_DIR.iterdir() if p.is_file() and not p.name.startswith(".")
    ):
        where = f"clinical/data/{path.name}"
        for field in sorted(data_file_fields(path, rep)):
            entry = by_name.get(field.lower())
            if entry is None:
                rep.error(
                    where,
                    f'field "{field}" isn\'t in the data dictionary. Every clinical field needs an entry.',
                )
            elif entry["status"].strip().lower() != "approved":
                rep.warn(
                    where,
                    f'field "{field}" is in the data dictionary but not Approved yet.',
                )


# --------------------------------------------------------------------------
# Approval copy: the data file's copy must equal the data dictionary
# --------------------------------------------------------------------------
# Each record copies its product entry (the dictionary row named by product_id).
RECORD_COPY = {
    "entry_status": "status",
    "entry_verification": "verification",
    "effective_from": "effective_from",
    "effective_until": "effective_until",
    "recheck_date": "recheck",
}


def _same_copy(column: str, row_value: str, copy_value: object) -> bool:
    """Compare one copied value with its dictionary cell, by the column's rule."""
    if not isinstance(copy_value, str):
        return False
    row_value, copy_value = row_value.strip(), copy_value.strip()
    if column == "status":
        return row_value.lower() == copy_value.lower()
    if column == "effective_from":
        left, right = parse_date(row_value), parse_date(copy_value)
        return left is not None and left == right
    if column == "effective_until":
        if "open" in (row_value.lower(), copy_value.lower()):
            return row_value.lower() == copy_value.lower()
        left, right = parse_date(row_value), parse_date(copy_value)
        return left is not None and left == right
    if column == "recheck":
        dates = DATE_RE.findall(row_value)
        left, right = (parse_date(dates[-1]) if dates else None), parse_date(copy_value)
        return left is not None and left == right
    return row_value == copy_value  # verification: exact text


def check_approval_copies(rows: list[dict[str, str]], rep: Report) -> None:
    """Fail when a data file's approval copy differs from the data dictionary.

    Applies to JSON data files that use the copy: a top-level "field_entries"
    object, or records carrying "entry_status". It does not require approval;
    Draft values pass as long as both files agree.
    """
    if not DATA_DIR.exists():
        return
    by_name = {r["field"].strip().lower(): r for r in rows if r["field"]}
    for path in sorted(DATA_DIR.glob("*.json")):
        where = f"clinical/data/{path.name}"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue  # already reported by check_data_files
        if not isinstance(data, dict):
            continue
        records = data.get("records", [])
        if not isinstance(records, list):
            continue
        records = [r for r in records if isinstance(r, dict)]
        entries = data.get("field_entries")
        uses_copy = entries is not None or any("entry_status" in r for r in records)
        if not uses_copy:
            continue
        if not isinstance(entries, dict):
            rep.error(
                where,
                'uses the approval copy but has no "field_entries" object copying '
                "each field entry's Status and Verification.",
            )
            entries = {}

        for record in records:
            pid = record.get("product_id")
            if not isinstance(pid, str) or not pid.strip():
                rep.error(
                    where, "a record has no product_id, so its copy can't be checked."
                )
                continue
            row = by_name.get(pid.strip().lower())
            if row is None:
                rep.error(
                    where,
                    f'record "{pid}" has no product entry in the data dictionary.',
                )
                continue
            for key, column in RECORD_COPY.items():
                if key not in record:
                    rep.error(where, f'record "{pid}" has no "{key}" copy.')
                elif not _same_copy(column, row[column], record[key]):
                    rep.error(
                        where,
                        f'record "{pid}" {key} differs from its data dictionary entry. '
                        "Change both files in the same commit.",
                    )

        keys = {k for r in records for k in r} | set(entries)
        for key in sorted(keys):
            row = by_name.get(key.lower())
            if row is None:
                continue  # reported by check_data_files for record keys
            entry = entries.get(key)
            if not isinstance(entry, dict):
                rep.error(where, f'field "{key}" has no copy in field_entries.')
                continue
            for column in ("status", "verification"):
                if not _same_copy(column, row[column], entry.get(column)):
                    rep.error(
                        where,
                        f'field_entries["{key}"] {column} differs from the data dictionary. '
                        "Change both files in the same commit.",
                    )


# --------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--expiring-within",
        type=int,
        metavar="DAYS",
        help="weekly mode: fail if any Approved value is past, or within DAYS of, its re-check or effective-until date",
    )
    parser.add_argument("--today", help=argparse.SUPPRESS)  # for testing only
    args = parser.parse_args()
    today = (
        dt.date.fromisoformat(args.today)
        if args.today
        else dt.datetime.now().astimezone().date()
    )

    rep = Report()
    rows = read_dictionary(rep)
    check_dictionary(rows, rep, today, args.expiring_within)
    check_golden_sets(rep)
    check_data_files(rows, rep)
    check_approval_copies(rows, rep)

    if not CLINICAL.exists():
        print("No docs/clinical/ folder yet — nothing to check.")
        return 0

    for w in rep.warnings:
        print(f"WARNING  {w}")
    for e in rep.errors:
        print(f"ERROR    {e}")

    if args.expiring_within is not None:
        if rep.due:
            print(f"\n{len(rep.due)} clinical value(s) need re-checking:")
            for d in rep.due:
                print(f"  - {d}")
            return 1
        print(
            f"No clinical values past, or within {args.expiring_within} days of, a re-check or effective-until date."
        )
        return 1 if rep.errors else 0

    if rep.errors:
        print(f"\nClinical data check failed: {len(rep.errors)} problem(s) to fix.")
        return 1
    print(f"Clinical data check passed ({len(rows)} data dictionary entries).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
