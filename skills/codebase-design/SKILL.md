---
name: codebase-design
description: Use when designing or refactoring module boundaries, such as deciding whether to split, merge, or wrap a module, where state lives, or where a test seam belongs, or when the user asks to inspect a codebase (improve its architecture) for concrete opportunities to deepen modules, reduce leaky interfaces, and improve testability, returning prioritized candidates without changing code. Also supplies boundary criteria to architecture work and to reviews that need them. It does not review a diff (code-review), an unimplemented proposal (proposal-review), or a subsystem as its long-term maintainer (maintainer-review), and it does not write a target architecture or route (system-blueprint) or an execution plan.
---

# Codebase Design

Prefer modules that hide meaningful behavior behind a small, stable interface. This
skill has two jobs that share the criteria below:

- **Design a boundary:** decide a split, merge, wrap, state owner, or test seam, or
  supply those criteria to architecture work or a review that asks for them. The calling
  workflow keeps its own output and process.
- **Inspect for deepening:** when the user asks, find active architectural friction and
  return prioritized candidates. This job is read-only; see
  [Inspect for deepening](#inspect-for-deepening).

## Working vocabulary

Use these terms when they clarify the design; repository and domain vocabulary still wins.

- **Module** — something with an interface and an implementation, at any scale.
- **Interface** — everything callers must know: operations, inputs, invariants, failure
  modes, ordering, configuration, and relevant performance constraints.
- **Implementation** — behavior hidden behind the interface.
- **Depth** — useful behavior delivered per unit of interface a caller must understand.
- **Seam** — a place where behavior can vary without editing its consumer.
- **Adapter** — an implementation selected at a seam.
- **Leverage** — one interface serving multiple callers or use cases.
- **Locality** — related behavior, change, and verification concentrated in one place.

These words are a shared lens, not a ban on ordinary terms such as API, service,
component, or boundary when those are the repository's natural language. Do not use
them as a compulsory terminology filter on findings.

## Decision tests

- **Deletion test:** if deleting a module makes its complexity reappear across callers,
  it was hiding useful behavior; if the complexity disappears, it was likely shallow.
- **Interface test:** callers and most tests should succeed through the same public
  surface. Reaching through it repeatedly suggests the seam is misplaced.
- **Variation test:** introduce an adapter seam for real variants, not a speculative
  future need. A production implementation plus a meaningful test substitute may count
  as real variation.
- **Dependency test:** accept dependencies or otherwise expose a controllable seam when
  construction would make behavior hard to test.
- **Outcome test:** prefer returning observable results over forcing callers to inspect
  internal state.

Depth is not a line-count ratio. A large implementation is useful only when it reduces
what callers must coordinate and learn.

For dependency-specific guidance, read [DEEPENING.md](DEEPENING.md) only when the chosen
candidate crosses an in-process, local-substitutable, owned-remote, or external seam.
Explore multiple interface designs when the decision is consequential; parallel agents
are optional, not the method itself.

## Inspect for deepening

Find architectural friction that is active in the codebase, then propose the smallest
useful deepening opportunities.

### Scope

Start this only when the user's request is itself an inspection for deepening
opportunities. A design or refactor task, or a workflow borrowing these criteria, never
starts it.

Honor a subsystem or pain point named by the user. Otherwise use recent changes,
frequently touched paths, failing tests, or repeated caller friction to choose a bounded
area. Read applicable repository guidance and relevant decisions before proposing a
change.

Inspect directly. Delegate only when an independent or parallel repository sweep has
clear value under the active delegation policy.

### Look for evidence

- callers repeating orchestration or domain rules;
- interfaces nearly as complex as their implementations;
- pass-through modules whose removal would not reveal hidden complexity;
- coupling that makes one behavior require scattered edits;
- tests forced to reach past the public interface;
- a seam justified by real variation rather than a hypothetical future adapter.

Judge each signal with the decision tests above.

### Return candidates

For each candidate report the affected files, concrete friction, proposed interface or
ownership shift, expected locality/test benefit, risks, and confidence. Rank the
candidates and identify the best first move.

Use concise prose by default. Create diagrams, HTML, or another visual only when it
materially improves understanding or the user asks for it. Do not edit domain glossaries,
ADRs, or production code during this inspection. After the user selects a candidate, use
the repository's normal decision and planning workflow.
