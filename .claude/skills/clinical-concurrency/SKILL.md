---
name: clinical-concurrency
description: Use when implementing any operation with a real-world side effect (claim submission, PA submission, dispense recording, enrollment, notification/fax send), or anything involving network retries or simultaneous access to a limited resource.
---

# Concurrency & Idempotency

- **Distinguish "the same operation submitted more than once" from "two
  different operations happening at the same instant."** These require
  different fixes and are not interchangeable:
  - The same request arriving twice (network retry, double-click, a
    webhook redelivery) needs an **idempotency key** — a way for the
    system to recognize a repeat and return the original result instead
    of re-executing the side effect.
  - Two genuinely different, simultaneous requests competing for the
    same limited resource (the last unit of a limited-distribution drug,
    the last slot in an enrollment) need a **lock or equivalent
    serialization mechanism** ensuring only one succeeds.
- **Any operation with a real-world side effect must be idempotent by
  design** — claim submissions, PA submissions, dispense recording,
  enrollment actions, fax/notification sends. Before shipping such an
  operation, state explicitly what happens if it's invoked twice with
  identical input, and verify that behavior with a test, not just an
  assumption.
- **Don't rely on "this is unlikely to happen twice" as a substitute for
  an idempotency key.** Retries from flaky networks, duplicate webhook
  deliveries, and double-submitted forms are routine in production, not
  edge cases.
