---
name: agent-context-audit
description: Review what coding agents load or consult (global and project instructions such as AGENTS.md, CLAUDE.md, GEMINI.md and rules; skills; long-term memory; the docs those point to) for false or stale claims, dead references, host-limit overruns, duplication, contradictions and memory rot across Claude Code, Codex, OpenCode, Antigravity and omp. Use when asked to audit, check or clean up agent instructions, rules, skills or memories, for example whether AGENTS.md or memory is out of date, or for a periodic checkup. Read-only unless asked to fix or clean up. Not for code diffs (code-review), runtime installation drift (your skill installer's own check), or closing out one session.
---

# Agent Context Audit

Keep each agent's loaded context true, small and consistent. A bundled scanner collects
evidence; you decide what it means. Its findings are leads, not verdicts, and this skill
gives questions to answer rather than a list to complete.

## Set the scope

Default to the user-level context of every agent installed on this machine plus the
current project. Add projects the user names. Audit deeply what agents load (instruction
files, rules, skills, memory) and the documents those files tell the agent to read; for
other project docs, check only links and review dates unless asked. Asked for all
instruction files, include every `AGENTS.md` and `CLAUDE.md` the user maintains, nested
ones too; skip upstream-authored files in forks and vendored copies, test fixtures and
duplicate checkouts, and say which you skipped. Find them from each repository's tracked
files or a depth-limited listing, not a recursive walk of a data drive.

When the context has a canonical source elsewhere (for example skills and global
instructions installed from a source repository), audit and propose changes against that
source, and treat runtime copies only as evidence of what is deployed.

## Collect evidence

```text
python scripts/context_scan.py --project <root> [--project <root> ...] [--source-root <repo>] --out <dir>
```

It needs only Python 3.10+, reads nothing outside the agent homes, the given projects and
the source root, and writes only `<dir>/scan.json`. Agent locations and documented limits
live in [scripts/adapters.json](scripts/adapters.json); `--help` lists the options.

Read the inventory before the findings: does it match what each agent actually loads? Host
versions change discovery rules. When something looks off, confirm with the host's own
view (Claude `/memory` or `/context`, Codex `/status`, Gemini `/memory show`) and fix the
adapter entry rather than reasoning around it. If an agent the user relies on is missing,
say so.

A host's own audit, such as Claude Code's `/doctor prompt-audit <path>`, is a useful second
opinion; point it at the canonical source path. The audit does not depend on it.

## Judge

A lead matters only if acting on it would change what an agent does. These questions
usually settle one; use the ones that bear on it, not all of them for every lead:

- Is it true now? Compare the claim with the code, config or system it describes. When
  they disagree, find out which side is intended before calling either stale. Named
  sections, headings and commands are references too and go stale like paths.
- Does the agent need to be told? Content derivable from the repository, general
  knowledge a capable model already has, or a rule a hook, test or linter enforces can
  shrink to a pointer or go.
- Is it in the right owner and scope? One meaning has one owner: global or project
  instructions, path-scoped rules, a skill, its Lessons, memory, or project docs. Content
  needed only in part of a repository or for one task does not belong in an always-loaded
  file.
- Does it still apply, or has its subject been retired, superseded or finished?
- Does it duplicate or contradict something else? Name both places and the owner. A
  duplicate needs the other copy in what the agent actually loads; a canonical file whose
  other sections are never deployed is not that copy. When a deployed copy differs from
  its source, compare the two: the deployed one may be the better text to adopt.
- Does it constrain more than it helps? Fixed step sequences, mandatory formats and
  ceremony that do not change outcomes make agents brittle; the goal and the decisive
  check are usually enough. The same goes for asking the user before a reversible
  action the agent can judge, or for a check or report that is repeated or whose result
  would not change the next step. Keep confirmation for outward-facing or irreversible
  actions, other people's work and real product choices; elsewhere the agent decides and
  the instruction names the conditions that stop it.
- Can a reader follow it in one pass? Coined labels, internal code names and unexplained
  abbreviations make agents guess, and agents copy them into replies. Prefer plain
  standard terms; a term that must stay is defined once where it is first used.

For memory, also ask whether the entry still earns a place at session start and whether
it should become an instruction, a skill Lesson or a knowledge note. A memory replaced by
a newer fact is marked superseded with a pointer to the newer source, not silently deleted.

Use-count reports (for example Claude's `/skill-doctor`) only count explicit invocations;
a skill applied through always-on instructions shows zero uses without being unused.

Spend effort where the context is loaded most often or is most likely wrong. Skip checks
that do not apply and say so; do not pad the report.

## Report

Lead with what changes a decision: hard limit overruns (content an agent silently drops),
false claims, and contradictions. For each finding give the location, the evidence, why
it matters to an agent, and a proposed disposition at its owner: edit, move, merge, mark
superseded, delete, or keep with a reason. One finding might read:

> `AGENTS.md:42` tells agents to run `tools/test.sh`, which the repository renamed to
> `tools/check.sh`, so every agent's first test run fails. Proposed: update the line
> (project repository).

Then the rest, grouped as worth fixing or optional, and finally what was not checked and
why. Leave out categories with nothing to report. Write short, plain sentences in the
user's language with standard terms; name a thing by what it is, never by a label coined
during the audit.

A request only to audit writes nothing beyond the scan output.

## Apply changes

When the user asks to fix or clean up, apply the findings whose fix is clear and
reversible yourself, then report them. Leave to the user deletions of unique content,
other writers' uncommitted work, and choices between valid alternatives.

Before rewriting an instruction file, search the tests for assertions on its wording.
Pinned phrases limit the rewrite; report the pin as a finding instead of keeping jargon
silently.

Leave an instruction file shorter than you found it. Replace wording in place instead of
adding beside it, move history, dates, incident stories and procedures into docs behind
a link, and cut what an agent does not need on most tasks. A fix that only appends is how
these files grow unreadable.

Change the owner, never a runtime copy: personal skills and global instructions in their source
repository, project files in their repository,
memory in its memory file. Physical deletion of unique content waits for the user. Re-run the scanner on the
touched scope and report what changed.

## Lessons

- A memory note about another machine named `~/.ssh` files that were missing locally but
  present on that machine. Before calling a path stale, check the machine the note is about.
- Claude auto memory is keyed by the session's path, so a moved project or a non-ASCII
  path strands notes in a directory no session reads; move them to the current path's
  memory rather than deleting them.
