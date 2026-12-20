---
name: clinical-access-control
description: Use when building or modifying any feature that exposes patient-level or organization-level data, including new endpoints, database queries, roles, tokens, sessions, or anything involving multi-tenant data scoping.
---

# Access Control & Data Segregation

Any feature exposing patient-level or organization-level data must have
an explicit, tested answer to three separate questions before it ships —
conflating them, or answering only one, is not sufficient.

- **Role (RBAC):** what can a user of this role do at all, regardless of
  which specific rows they'd be looking at? This governs which
  screens/actions/endpoints exist for a role — it does not by itself
  restrict which rows a permitted action can see.
- **Row-level security:** among the rows a user's role permits them to
  act on at all, which *specific* rows can this particular user see?
  Two users with the identical role can legitimately have different
  answers here (e.g. restricted to their own site's records). Do not
  assume RBAC alone answers this — a role check passing is not proof
  that row-level scoping was ever applied.
- **Multi-tenancy:** if this system serves more than one organization,
  is every query and every cached/derived value scoped to the requesting
  organization, with no code path capable of returning another tenant's
  data regardless of role or row permissions? Multi-tenancy failures are
  categorically worse than role or row failures because they cross
  organizational trust boundaries, not just internal ones — treat any
  multi-tenant query without an explicit, enforced tenant filter as a
  non-negotiable escalation, not a follow-up task.
- **Tokens and sessions are scoped, not just valid.** A token/session
  being currently active and unexpired does not mean it is authorized
  for every request it's attached to. Any request handler receiving a
  scoped token (e.g. a SMART on FHIR launch token scoped to one patient)
  must verify the request's target matches the token's actual scope, not
  just that the token itself checks out.
- **When in doubt about grain, default to the more restrictive answer**
  and escalate rather than guessing broad access is fine "for now."
  Loosening access later is easy; discovering a broad-access defect after
  real patient data has been exposed is not reversible.
