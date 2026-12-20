# Security: [App name]

Starter version. The Architect replaces every bracketed part at the new app's
foundation spec, and the Owner approves it. Until then, the sensitive folders
below are a cautious default.

## Data classification
[Public / no PHI | Internal confidential | PHI — and why]

## Threat model
| Data | Who can access it | How it could leak or be misused | Safeguard |
|---|---|---|---|

## Access rules
[Roles, row-level scoping, multi-tenancy — see clinical-access-control]

## Sensitive zones
Every app folder holding clinical logic, login or permissions, PHI handling, or
database structure. One per line, in exactly this form; the guard checks read
this list from main. Never list a `docs/` folder.
- `backend/clinical/` — clinical logic
- `backend/auth/` — login and permissions
- `backend/db/` — database access
- `backend/models/` — data models
- `migrations/` — database structure changes

## Items needing human sign-off
[IT, compliance, privacy officer, BAA — each with status]
