---
name: clinical-schema-integrity
description: Use when defining or editing a data schema/model in a clinical or healthcare tool; when a field's comment or docstring claims a rule (required, format, allowed values, range); when storing or validating coded clinical data such as NDC, RxNorm, ICD-10, or SNOMED codes; when deciding whether an identifier field should be numeric or text; or when a constraint is enforced only by the frontend rather than at the API boundary itself.
---

# Schema, Validation & Coding-System Integrity

This is the single highest-frequency defect class in clinical data models:
a comment or docstring claims a rule, and nothing in the actual schema
enforces it. Treat every instance of this pattern as a real bug, not a
style nitpick.

- **A comment is documentation, not enforcement.** If a field's docstring
  says "required," "must be one of X/Y/Z," or "must match format N," the
  schema itself — not the comment — must make violation impossible or
  explicitly rejected. Before marking a schema complete, walk every field
  and ask: does the type/constraint actually back up every claim the
  comment makes? A field typed `Optional[...]` cannot simultaneously be
  documented as required; a bare `str` cannot enforce a fixed set of
  legal values or a specific format.
- **The API endpoint is the actual trust boundary, not the frontend.** A
  constraint enforced only in a UI form (won't let you submit a negative
  dosage) is a convenience for honest callers, not a security boundary —
  anyone can call the endpoint directly and bypass it. Any constraint
  claimed for a field — required, format, range, allowed values — must
  be enforced at the API layer itself, independent of whatever the
  frontend does or doesn't check. Treat "the frontend already validates
  this" as no answer at all to "is this field validated."
- **Fixed, enumerable sets of legal values get a real enum/`Literal`
  type**, not a bare `str`/`int` with the options only listed in a
  comment.
- **Bounded numeric ranges get an enforced validator**, not just a
  comment describing the bound.
- **Format constraints (exact length, digit-only, specific pattern) get
  an enforced validator or regex**, not a bare `str`/`int`.
- **Never store a business identifier as a numeric type solely because it
  looks numeric.** The test is not "is it made of digits" — it's (a)
  would this value ever be used in arithmetic, and (b) could a numeric
  representation silently alter it (dropped leading zero, scientific
  notation on export, loss of an embedded checksum digit's exact
  position). Drug codes, prescriber/facility identifiers, member IDs, and
  similar values default to a string type unless there's a specific,
  stated reason otherwise.
- **A foreign-key-shaped field (`patient_id`, `drug_ndc`, etc.) claiming a
  relationship to another table must have that relationship's existence
  validated somewhere in the system**, even if not enforced at the
  database level — don't let "links to X" sit in a comment with nothing
  actually checking that the reference resolves to a real row.
- **Coding-system values must be validated against the shape of the
  system they claim to belong to**, not just checked for being
  well-typed. An RxNorm code, an NDC, an ICD-10 code, and a SNOMED
  concept ID all have distinct, checkable shapes; a value that is
  individually well-formed but shaped like the wrong coding system (e.g.
  an ICD-10-shaped value sitting in an `rxnorm_code` field) is a real
  defect that plain type-checking will never catch. When building
  anything that stores or transmits coded clinical data, include an
  explicit shape/format check per coding system in use, not just a
  generic string check.
- **Grain matters — model values at the level they actually vary at, not
  the level that's convenient.** If a value (tier, dose, severity, copay)
  genuinely depends on a combination of two or more entities rather than
  one alone, it belongs on a join/junction record at that combined grain,
  not bolted onto either entity's own row. Collapsing grain silently
  discards real, legitimate distinctions rather than raising an error —
  which makes it a dangerous class of bug in clinical data specifically,
  since the loss is invisible until someone notices the wrong value
  being served.
