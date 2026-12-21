# Regulatory note: Eliquis storage lookup (tracer bullet)
- SaMD: Not a device function. Founder's answer (Wasem Gawish, PharmD, 2026-12-20), accepting the Architect's proposal. The app displays general, non-patient-specific storage statements copied from public FDA labeling (ELIQUIS Section 16), with the source shown, and takes no patient data. Checked against FDA's *Clinical Decision Support Software* final guidance (docket FDA-2017-D-6569; issued January 6, 2026, re-issued January 29, 2026; FDA page "content current as of 01/29/2026"). No newer version was found on 2026-12-20.
- PHI / BAA: Not applicable. Founder's answer (Wasem Gawish, PharmD, 2026-12-20). No patient data is collected, stored, or processed. The search term is not logged or stored.
- Information blocking: Not applicable. Founder's answer (Wasem Gawish, PharmD, 2026-12-20). The app holds no electronic health information. Stale values are shown with a warning, not withheld. Unapproved public reference data is not served, which is not withholding patient information.
- Compliance answer: Not required (risk level 1) (Wasem Gawish, PharmD, 2026-12-20)

The guard checks and the test command accept any non-empty answer on the line
above. If the risk level is ever raised to 3 or 4, this line must be replaced
with the compliance team's real answer before any tests or code are written.

## Notes
- Risk level 1, confirmed by the Founder on 2026-12-20. At level 1 the
  Founder's answers are enough. The organization's compliance team is needed
  only if the SaMD answer becomes "yes" or "unsure," or if the risk level is
  raised to 3 or 4.
