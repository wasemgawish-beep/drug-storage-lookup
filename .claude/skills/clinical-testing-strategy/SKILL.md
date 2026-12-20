---
name: clinical-testing-strategy
description: Use when adding or modifying core logic, an endpoint, or fixing a bug in a clinical or healthcare tool — covers unit vs. integration test coverage, what makes a test meaningful rather than vacuous, risk-weighted coverage priorities, CI enforcement, and rollback/deploy-gate requirements.
---

# Testing Strategy, CI Enforcement & Rollback

A test suite that runs is not the same claim as a test suite that
actually protects anything. Treat every instance of the gap between
those two as a real defect in the change, not a nitpick on top of it.

- **Distinguish unit tests from integration tests, and write both where
  they apply.** A unit test checks one function in isolation from the
  database, network, or UI. An integration test exercises a real request
  through multiple layers together (endpoint → logic → database). A
  passing unit test on a function says nothing about whether that
  function is correctly wired into the endpoint that calls it — that's
  what the integration test is for.
- **A test that can never fail is not a test.** Before counting a test as
  coverage, confirm it actually asserts something specific enough to
  catch a real regression — not a hollow assertion, not a mock so
  permissive it always returns success, and not a hardcoded expected
  value copied from whatever the code currently outputs.
- **For any new core logic, especially the highest-stakes function in the
  change** (the one where a wrong answer would matter clinically), write
  tests that include at least one edge case that should legitimately
  fail — not just the happy path.
- **For bug fixes specifically, write a failing test that reproduces the
  bug before writing the fix**, confirm it fails for the right reason,
  then confirm the fix makes it pass, and leave the test in the suite as
  a permanent regression check. This applies even to fixes that look
  trivial — those are exactly the cases most likely to get "fixed"
  without real verification.
- **Coverage percentage is not evidence of safety by itself.** A high
  coverage number on a low-stakes utility and a low coverage number on
  the actual dosing/tier/eligibility logic is a worse position than a
  lower overall number that's deliberately concentrated on the
  highest-risk code. When coverage is uneven, say which gap is
  acceptable and why, rather than treating the aggregate number as the
  answer.
- **A change is not done until it passes in CI, not just locally.**
  Running tests manually once before pushing is not the same protection
  as an automated pipeline that runs them on every push before a change
  can merge or deploy — manual verification depends on remembering to do
  it every time, forever; CI removes that dependency.
- **Any operation this skill's tests cover that also has a real-world
  side effect** (submission, dispense, enrollment, notification send)
  should have its idempotency behavior verified by an actual test, not
  just asserted as a property in code — see the `clinical-concurrency`
  skill for what that behavior needs to be.
- **A deploy needs a real rollback path, not just a passing CI gate.**
  Before considering a deployment-affecting change complete, confirm
  what "revert to last known-good" actually looks like for this specific
  system — a documented step-by-step, not an assumption that it would be
  obvious in the moment.
