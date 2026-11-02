---
name: test-verification
description: Use when verifying code changes before claiming completion, reviewing regression risk, assessing test coverage, triaging CI failures, or planning verification.
---

# Test Verification

Before reporting code work as complete, verify behavior with evidence.

Non-trivial logic needs at least one runnable check that would fail if the relevant
behavior broke. Existing tests can satisfy this requirement; it does not mean adding
a new test for every change. Reuse the repository's test framework and fixtures. If
there is no suitable coverage, add the smallest meaningful test or self-check without
introducing a new framework solely for a small change. Trivial edits do not need a new test.

Start from the behavior promised to the caller and the final state its consumers
observe. Locate the real path and the closest existing tests before choosing a check.
For an error-handling change, follow state already committed, the returned error, and
the caller's rollback or retry through the whole operation. One invocation's return
value is insufficient when the caller can invoke it again or dispatch to several targets.

Before writing or trusting a test that replaces part of that path, establish the
substitute's fidelity using the method in
[Evidence at review boundaries](../maintainer-review/references/review-evidence.md).
Read its model-fidelity guidance for mocks, stubs and extracted models; it applies to
verification outside code review too. Fix an invalid boundary before adding more cases
inside it. Real function extraction alone does not establish a faithful test.

For a bug fix, use the old implementation or a targeted fault where practical to show
that the check rejects the relevant failure and accepts the correction. This establishes
the check's sensitivity within the exercised model; passing assertions, mutation counts
and sanitizers cannot establish that the model represents production behavior.

Run the narrowest useful commands first. After a revision introduces persistent state,
changes a commit point or adds recovery work, reassess the affected operation and the
fixtures that model it before adding a regression for the latest review comment. Keep
earlier checks whose assumptions still hold; replace invalid simplifications. Broaden
only for changed shared behavior, contracts, build configuration or a material evidence
gap. Do not require full-system tests when a smaller faithful check answers the question.

Reuse evidence from the implementer or another agent when its source, configuration,
path and model assumptions still apply. A metadata-only rewrite need not trigger a
rebuild when source equivalence is established. Once required checks pass, stop; existing
coverage can be sufficient without adding a test.

Report commands and outcomes alongside the behavior they establish. Distinguish object
builds, modeled behavior and hardware results. Name material unverified paths and the
smallest next check if they block the conclusion; do not turn a passing harness into
approval of the whole subsystem.

## Lessons

- A qca8k harness masked register values and invoked the MTU callback only once, while
  the real adapter passed raw values and DSA visited every CPU port. Real function
  extraction and passing negative controls did not expose those incorrect substitutes.
