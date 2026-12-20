---
name: clinical-state-machines
description: Use when a data model includes any status or lifecycle field (case status, order status, approval status), or when adding, removing, or changing what states a record can be in or transition between.
---

# State Machines & Lifecycle Integrity

- **Any field representing a record's lifecycle/status must have its
  legal states defined as a real enumerable type**, not a bare string
  with the legal values only described in a comment.
- **Every status field needs an explicit, enforced transition map** —
  which states may move to which other states — checked at the point of
  transition, not assumed from the value being individually legal. A
  value can be perfectly legal in isolation (`"approved"` is a real
  status) while the *move* into it from the current state is not (e.g.
  from a terminal state like `denied` or `dispensed`).
- **A guard condition checks the current state at the moment of
  transition, not the record's history or how it got there.** Don't
  build transition logic that reasons about *why* a record is in its
  current state — check what it *is* right now, and consult the map.
- **Identify and explicitly encode terminal states** — states nothing
  should be able to transition out of — as part of the transition map,
  not as an implicit assumption left unenforced in code.
- **When adding a new status value to an existing lifecycle, update the
  transition map deliberately** — a new status with no entry in the map
  defaults to "nothing can transition into or out of it," which should
  be a conscious choice, not an oversight discovered later.
