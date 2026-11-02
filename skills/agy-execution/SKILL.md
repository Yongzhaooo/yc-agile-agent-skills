---
name: agy-execution
description: Delegate implementation and testing to Pi and the official Antigravity ACP provider while the primary agent owns scope and independently accepts the delivery. Use when the user asks AGY or Antigravity to implement, fix, build, or test autonomously, or to review a repository it must read itself. For reading, prose, or a second opinion on supplied text, use agy-assist. Editing or discussing this skill does not itself authorize an AGY task.
---

# AGY Execution

Delegate a complete outcome through Pi and the official Antigravity ACP provider.
The primary agent owns scope, authorization, acceptance, integration, and recovery;
Antigravity owns investigation, implementation, and the test/fix loop. Only the
primary agent dispatches. The executor is a leaf and must not delegate again.

## Prepare once

Use [scripts/agy_execution.py](scripts/agy_execution.py). Installation, the
machine-local route and the protocol shared with agy-assist are in
[references/pi-setup.md](references/pi-setup.md).
Do not silently fall back to the old CLI or change the selected model after failure.
The runner uses the configured Pi model and effort unless the assignment overrides
them. Confirm the actual provider/model in the returned evidence.

A direct human request to use AGY/Antigravity to implement, fix, build or test
authorizes the necessary tool calls within that task. Pass `--auto-approve` without
asking for a separate automatic-approval confirmation. Preserve all stated scope,
read-only, local-only and resource limits; retries inherit the same authorization.
A requested AGY review that must read the repository also runs here with
`--auto-approve`, because default mode denies even file reads (`ACP permission
denied`); write the read-only restriction into the assignment, since the permission
mode does not enforce it. A review request does not authorize implementation.
Mentioning AGY or installing/editing this skill alone does not authorize a task.
When the primary agent chooses delegation on its own, use the existing task
authorization; clarify only a genuinely missing authority. The flag sets
`yolo` in the owned session profile, never the user's interactive Pi configuration.
Without it the runner uses `default`; command/edit permission requests are denied
and reported as blockers. Only the two scoped bridge tools receive allow-once replies.
Neither a prompt nor the permission mode is a filesystem sandbox.

Inspect repository instructions and current changes. Give a UTF-8 assignment with
the outcome, boundaries, cwd, useful evidence entry points, changes to preserve,
material test/time limits, and observable acceptance. Leave implementation choices
to Antigravity. Require a final report of changed files, actual test commands and
exits, evidence paths, failures, and unverified behavior. Do not prescribe every
read or add progress artifacts without a task need. Prepare the context summary and
select executor skills as described in the shared reference's "Hand off context"
and "Select executor skills" sections.

## Split the task and dispatch in parallel

Before dispatch, the primary agent splits the outcome into independently verifiable
work packages. Define each package's deliverable, file/module ownership, dependencies,
shared interface assumptions, selected skills and acceptance check. Keep this brief
in the assignments; do not create a separate planning system for a small task.

Dispatch ready, independent packages in parallel by default. Start each runner and
retain its yielded process or background handle, then launch the next ready package
without waiting for the first to finish. Each package gets its own prompt, output
directory and Pi session. This uses multiple AGY runner calls, not nested delegation
inside AGY. Size concurrency to the user's resource limits and available capacity.

Give each writable file one owner. Tell every executor that others are working in
the repository, to preserve their edits and to stay within its ownership. Settle
shared interfaces before parallel work; serialize dependent or overlapping edits,
or use isolated worktrees when they materially avoid conflicts. Do not force a
tightly coupled or small indivisible task into artificial parallel pieces; briefly
state the dependency or ownership reason for using one executor.

When a package finishes, independently check its result and release dependent work
with the accepted interface/artifacts. A question or failure in one package must not
stall unrelated ready work. The primary agent integrates the results, resolves
cross-package conflicts and runs the relevant combined checks before accepting the
whole task. Individual executor completion is not combined delivery acceptance.

## Invoke and supervise

```text
python scripts/agy_execution.py --cwd <project> --prompt-file <assignment.txt> --output-dir <new-run-directory>
```

Use a new ignored output directory each time. Optional `--model`, `--effort`, and
`--timeout` carry explicit routing or limits. Omit the timeout for authorized long
work and use the host's yielded process handle. Windows uses explicit UTF-8.

Pi loads project context files. The runner disables automatic skill discovery,
unrelated extensions, prompt templates, and external Pi MCP configuration; selected
skill resources remain available at their original paths. Pi tools are bridged
through MCP; Antigravity also retains native tools and policy.

Retain the run handle, output directory, and returned `conversation_id`, which is
an exact **Pi session file path**, not an old AGY CLI conversation ID. Resume with
`--conversation <that-path>`, the same cwd, and a fresh output directory. The owned
profile beside the session preserves ACP bindings. Never use latest, run concurrent
writers on one session, delete its profile, or pass a CLI ID as a Pi session.

Confirm startup, then let the executor work. Prefer completion notifications or
bounded waits over constant log polling. Intervene for a deliverable, explicit
blocker, consequential decision, harmful action, or demonstrated repeated inputs
and outputs without new evidence. Many reads or slow progress alone are not a loop.
Do independent work outside its ownership; do not duplicate implementation.

## Work autonomously and ask the primary agent

Execution reads applicable repository instructions, existing test/CI definitions and
available Wayfinder before choosing checks. It runs the established checks, diagnoses
failures and repairs within scope; report actual commands and exits. Existing CI/CD
does not authorize deployment, publishing, secret changes or bypassing checks.
Do not weaken tests merely to make them pass.

Answer `ask_primary` questions with `pi_dialogue.py`, and use `--background`
(Codex Desktop only), as described in the shared reference. Completion always
requires the primary agent's independent acceptance.

## Recover and accept

Check both process exit and the settled final response. The runner rejects missing,
empty, aborted/error results, permission denials, and the observed quota-as-success
payload. Tool failures are retained for review; a repaired intermediate test failure
is not automatically a failed delivery. `invocation_complete` is not acceptance.
Read the diff and independently run the smallest meaningful acceptance check.
For a failed delivery, send one bounded correction to the exact Pi session.

On explicit account quota exhaustion, the configured account pool switches accounts
and resumes the exact Pi session; eligibility, enrollment and recovery evidence are in
the shared reference. After a switch, verify context and partial work.

Schema/transport success does not prove the task. Accept only evidence-supported
requirements and report material gaps. Keep partial changes and logs on failure;
never reset others' work. Integrate or publish only within existing authorization.

## Lessons

- Concurrency support must be used in dispatch: split by dependencies and ownership,
  launch independent packages before waiting, then integrate and verify together.
