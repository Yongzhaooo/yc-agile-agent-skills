---
name: run-pilot
description: Run a bounded, reversible experiment when the user wants feasibility evidence before committing to a design or rollout. Keep a pilot.md only when the work needs durable recovery.
---

# Run Pilot

Turn an agreed hypothesis into the smallest isolated implementation that can produce
useful evidence. Implement it, verify it, then stop at the evidence. Do not let the pilot
grow into a specification or a ticket program.

## Is this a pilot?

Proceed when all of these hold: one main hypothesis or feasibility question is
identifiable; inputs and observable outcomes can be frozen; the work can be isolated,
reverted, or discarded without a production migration; success and failure can be
distinguished by a bounded test; and the user wants evidence before committing.

Stop and recommend something else when the work needs unresolved product decisions,
destructive data changes, a public API migration, or a production rollout. An existing
spec is not a reason to refuse a pilot — consume only the slice you need.

## Record the plan

For a single-turn check with no tracked writes, keep a short experiment record in the
conversation. When the work needs durable recovery, locate an existing `pilot.md` or
create one from `assets/pilot-template.md` under `reports/experiments/<pilot-id>/`, or
the repository's existing convention. Choose the record before running the experiment.

`pilot.md` is the durable resume document: a new session should continue from it without
replaying finished work or rereading the conversation. Keep it concise — it is not a
second spec or an evidence store. Keep raw outputs and receipts beside it and link them.

Recover the hypothesis, control, treatment, frozen inputs, allowed writes and non-goals,
budget, PASS/WEAK/FAIL/INVALID criteria, hard stop, and resume point. If they are already
explicit, state them briefly and proceed — do not make the user reconfirm settled
decisions. Status and result are separate fields: lifecycle (`ready`, `running`,
`evaluated`, `stopped`) says where the pilot is; result (`pending`, `PASS`, `WEAK`,
`FAIL`, `INVALID`) says what it found. When a source spec exists, record its path,
the exact sections the pilot consumes, and its source state. Use a commit when the
consumed version is committed. For uncommitted content, record the working-tree status;
when the record must support later recovery, save the consumed version or patch beside it.
Do not require a commit to run the pilot. An approved spec does not by itself authorize
paid calls, production changes, or anything else separately gated.

## Pre-register the evaluation

Before observing any treatment result:

1. Freeze the inputs and note their identities.
2. Bind control and treatment so only the intended variable differs.
3. Record leakage exclusions and denied inputs.
4. Define the minimum output needed to evaluate the hypothesis.
5. Define what counts as an execution-invalid run, and the retry rule for it.
6. Record the cost, call, time, or file budget. Before fixing sample sizes, run a short
   cost probe on the frozen task definition and discard its rows. Sizes may still change
   before any treatment outcome exists; note the change in the record.

Record this in the conversation record or `pilot.md` before running the experiment.
A commit made before any outcome files exist is enough registration proof. A criterion
chosen after seeing the result is not a criterion.

## Implement and run

Choose the smallest vertical slice that can distinguish the hypothesis from a plausible
alternative. Keep candidate behavior experiment-local; avoid live-skill,
production-config, or canonical-data changes, and preserve unrelated user changes in a
dirty worktree. Preserve raw evidence before summarizing it. Do not weaken tests,
hard-code the expected verdict, or use the treatment output as its own answer key.

Retry only infrastructure, transport, or schema-invalid executions, under the rule you
pre-registered. A format or trivial protocol failure (control characters, field naming,
line endings) is execution-invalid: fix the template or request and retry the same run
under the same pilot ID, noting it in the existing record without a new evidence receipt
or a trial count. A new trial starts only when the hypothesis, model, or substantive
protocol changes.

- **Do not rerun a structurally valid result because it is disappointing.**
- **Do not tune thresholds after revealing treatment results.**

Stop when the budget or a hard-stop condition is reached. Update the record after each
meaningful state transition and at the final handoff.

## Classify the result

Exactly one primary result:

- `PASS` — the pre-registered evidence supports a broader validation or design step;
- `WEAK` — useful evidence, but it supports only one bounded revision or retest;
- `FAIL` — the treatment did not justify expansion under the agreed criteria;
- `INVALID` — protocol, leakage, or execution failure prevents any semantic reading.

Separate confirmed facts from inference. Report control/treatment differences,
regressions, resource use, and what remains unverified.

## Stop instead of promoting

A pilot result never by itself authorizes rollout, promotion, migration, a larger
experiment, a spec, tickets, or a commit. Do not edit the source spec to make it agree
with the pilot — record the contradiction and propose a spec review instead.

Exception: when the user has already authorized the next stage within a budget and the
pilot's runs are valid data for it, the pilot is that stage's first segment. Continue
under the early-stop rule registered before it, without a separate cycle of freeze,
report and redesign. A stop rule the agent wrote into its own registration limits
re-judging within that registration; it is not an approval gate over the user. Further
attempts within the authorized scope only need criteria written before their results;
count each in the attempt record. Settle statistical and process questions (whether a
read counts as leakage, whether an earlier stop rule still binds) with the recorded
evidence instead of asking the user. Ask the user only for spending beyond the authorized
scope, separately gated actions not already authorized, outward-facing actions, or
product decisions.

Otherwise the pilot ends at the evidence. Choosing the next step is a route decision for
the user or, when the project keeps a map, for its route reassessment. State only what
the result implies for the hypothesis and which assumption it confirms or breaks.

The final report states: hypothesis and result, what was implemented and where, the
validation commands actually run and their outcomes, budget consumed, the exact stop
point, and known limitations.

```text
Use $run-pilot to prototype the parser behind a feature flag on frozen fixtures, run
focused tests, and do not change the production entrypoint.
```

## Lessons

- The record must scale with recovery risk. A uniform full template for a single-turn
  check is burden without benefit; a resumable multi-session pilot needs every field.
- Format-only canary failures were being recorded as trial evidence and inflating
  iteration counts. They are execution-invalid runs, not results.
- Treating a pilot inside an authorized budget as its own stage, with pre-registration and
  bounds on every internal choice, kept a project in process for a day while the learning
  loop never started.
