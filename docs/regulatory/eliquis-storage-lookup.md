# Regulatory note: Eliquis storage lookup (tracer bullet)
- SaMD: Proposed: not a device function. The app displays general, non-patient-specific storage statements copied from public FDA labeling (ELIQUIS Section 16), with the source shown, and takes no patient data. Checked against FDA's *Clinical Decision Support Software* final guidance (docket FDA-2017-D-6569; issued January 6, 2026, re-issued January 29, 2026; FDA page "content current as of 01/29/2026"). No newer version was found on 2026-12-20 (FDA guidance page plus web search; search coverage can miss very recent changes). Awaiting the Founder's answer.
- PHI / BAA: Proposed: not applicable. No patient data is collected, stored, or processed, and the search term is not logged or stored. Awaiting the Founder's answer.
- Information blocking: Proposed: not applicable. The app holds no electronic health information. Stale values are shown with a warning, not withheld. Unapproved public reference data is not served, which is not withholding patient information. Awaiting the Founder's answer.
- Compliance answer:

## Notes
- Proposed risk level: 1. At level 1 the Founder's answers are enough. The
  organization's compliance team is needed only if the SaMD answer becomes
  "yes" or "unsure," or if the risk level is raised to 3 or 4.
- The `- Compliance answer:` line is left blank on purpose. The guard checks
  treat any text on that line as a recorded compliance answer when the risk
  level is 3 or 4. Writing "not required" there would falsely pass the guard
  if the level were ever raised.
- Founder's answers (to be recorded here by the Architect once given):
  - SaMD:
  - PHI / BAA:
  - Information blocking:
