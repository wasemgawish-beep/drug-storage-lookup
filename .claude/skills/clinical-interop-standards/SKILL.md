---
name: clinical-interop-standards
description: Use when a feature produces or consumes FHIR resources, NCPDP SCRIPT e-prescription messages, or X12 EDI transactions (including X12 278 prior authorization).
---

# Interoperability Standards Compliance

- **A message format standard (FHIR, NCPDP SCRIPT) and the network/
  transport carrying it (Surescripts, a REST/HTTPS endpoint) are separate
  concerns — validate both, not just one.** A well-formed message that
  never reaches its destination is as broken as a malformed message that
  does.
- **A general standard (EDI) and a specific transaction type within it
  (X12 278 for prior authorization) are not interchangeable — identify
  the exact transaction type in the spec**, not just "we use EDI."
- **Validate outbound and inbound messages against the actual standard's
  schema**, not just against this system's own internal Pydantic/ORM
  model. Internal validation passing does not guarantee the message is
  valid per the external standard — these are two different rulebooks.
- **FHIR resource types, RxNorm, NDC, ICD-10, and SNOMED each have
  distinct shapes and distinct purposes — do not treat any of them as
  interchangeable "codes."** See the `clinical-schema-integrity` skill
  for the field-level version of this same principle.
- **Format standards are language-agnostic by design.** Don't assume a
  message format constrains implementation language choice, and don't
  build format-parsing logic that only works against this codebase's own
  language/library assumptions if the message may originate from or be
  consumed by a system built in something else.
