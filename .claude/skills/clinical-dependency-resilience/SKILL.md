---
name: clinical-dependency-resilience
description: Use when calling any external service the system doesn't control, such as a payer API, an EHR, Surescripts, or a pharmacy switch, or when designing what happens if such a call fails, times out, or degrades.
---

# External Dependency Resilience

Clinical systems routinely depend on external services (payer APIs,
EHRs, Surescripts, pharmacy switches) that are outside this system's
control and will fail, time out, or degrade. Design for that explicitly
rather than treating it as an exceptional case.

- **Every external call needs an explicit timeout.** Don't let a single
  slow dependency hang a request indefinitely.
- **Repeated failures to the same dependency should trip a circuit
  breaker** — stop sending it requests for a cooldown window rather than
  retrying every single call against a service that's already down.
- **Every external dependency needs a defined fallback behavior** for
  when it's unavailable — cached/stale data with a clear "may be
  outdated" indication, a degraded-but-functional mode, or a clear,
  specific error — not a generic crash or a blank screen. The system
  should fail in a controlled, limited way (graceful degradation);
  timeouts, circuit breakers, and fallbacks are the specific mechanisms
  that achieve it, not synonyms for it.
- **State explicitly, per external dependency, what "degraded" looks
  like** as part of the spec, not as an implementation afterthought —
  this is a product/clinical-safety decision as much as a technical one,
  and belongs in front of the Human in Charge if the degraded behavior
  could affect a clinical decision.
