# Pi ACP setup and shared protocol

agy-assist and agy-execution share this reference; both copies must stay
byte-identical. Each SKILL.md owns its role's authorization, invocation and acceptance.

## Install Pi and the provider

Install a supported Node runtime, Pi, and `pi-antigravity-acp-provider` through
npm/Pi's package installer. Current verified package versions are Pi 1.1.0 and
provider 0.1.14; Node must satisfy Pi's engine requirement (at least 22.19).
The official ACP runtime is managed by that plugin; do not patch its binaries.

- Pi: [earendil-works/pi](https://github.com/earendil-works/pi),
  [coding-agent documentation](https://github.com/earendil-works/pi/tree/main/packages/coding-agent).
- Provider: [zacbemis/pi-antigravity-acp-provider](https://github.com/zacbemis/pi-antigravity-acp-provider) (MIT).
- Pi and the provider are third-party components; the Google ACP runtime is official.

Pi 1.1.0 declares its `@earendil-works/*` siblings as `^1.1.0`, so a plain install
now resolves them to 1.2.x and Pi fails at startup (`pi-codemode/declarations` has no
`MCP_TYPESCRIPT_PREAMBLE`). Install into a dedicated prefix whose `package.json`
pins the siblings with npm `overrides`, then run `npm install` there:

```json
{
  "dependencies": {
    "@earendil-works/pi-coding-agent": "1.1.0",
    "pi-antigravity-acp-provider": "0.1.14"
  },
  "overrides": {
    "@earendil-works/chord": "1.1.0",
    "@earendil-works/pi-agent-core": "1.1.0",
    "@earendil-works/pi-ai": "1.1.0",
    "@earendil-works/pi-codemode": "1.1.0",
    "@earendil-works/pi-mcp": "1.1.0",
    "@earendil-works/pi-telemetry": "1.1.0",
    "@earendil-works/pi-tui": "1.1.0"
  }
}
```

Put a `pi` launcher on PATH that runs Node with
`node_modules/@earendil-works/pi-coding-agent/dist/cli.js`, and register the provider
with `pi install <prefix>/node_modules/pi-antigravity-acp-provider`. Do not run
`pi update self` or `npm update` there; upgrade Pi and its siblings together only
after the provider supports the new Pi line (provider 0.1.15 still requires Pi 1.1.x).

These versions were tested together on Windows on 2026-10-11 and reinstalled with
pinned siblings on 2026-10-13. The first Google
login downloads the official runtime. Skills installation alone does not install
Node, Pi, the provider or any account credentials. Verify the actual installed
Node, Pi entry point and provider extension paths before filling the route below;
`npm root -g` locates globally installed packages, while Pi-installed packages may
live in its own agent directory. Use the paths from your installation, not another
user's machine. Check the provider README before upgrading this combination.

If a run fails with `Antigravity did not confirm the requested model selection`
and the session was created, suspect the provider/ACP pairing before credentials or
the model: ACP 1.4 returns separate `model` and `thought_level` selectors, which
provider 0.1.15 does not recognise. These skills ship no patch. Until upstream supports
ACP 1.4, patch the installed provider source: in `src/acp/session-state.ts`, when a
`thought_level` select option exists, report the available and current models as
combined `<model>-<level>` IDs (keep IDs already ending in `-low`, `-medium` or `-high`);
in `src/acp/connection.ts`, confirm a `model` selection against those combined session
models instead of the raw model selector. An npm reinstall removes the patch: reapply
and check it, then rerun the same model. Apply it only to provider 0.1.15; after an upgrade,
check upstream support instead of forcing it.

## Log in and configure the route

In interactive Pi, use `/login antigravity-acp` and choose Google sign-in. This
avoids an accidentally filtered provider picker. Run `/antigravity-acp permissions
default`; then choose a model with `/model`. Browser login is user-operated.
Existing CLI credentials do not authenticate ACP automatically.

The Python runners read `~/.pi/agent/agy-runner.json`, or the file explicitly selected
by `PI_AGY_CONFIG`. This is machine-local, non-secret configuration:

```json
{
  "command": ["/absolute/path/to/node", "/absolute/path/to/pi/dist/cli.js"],
  "node": "/absolute/path/to/node",
  "extension": "/absolute/path/to/pi-antigravity-acp-provider/extensions/index.ts",
  "model": "gemini-3.8-flash",
  "effort": "medium"
}
```

Use absolute paths verified on the current host. On Windows invoke Node and the
CLI JS directly, rather than passing prompts through a `.cmd` shell. On other hosts
`command` may name the native `pi` executable. `node` is optional when PATH already
resolves a compatible Node. Python uses standard library transport; schema requests
add the installed `jsonschema` library. Do not copy authentication files into a skills repository.

The CLI model slug `gemini-3.8-flash-medium` becomes Pi model `gemini-3.8-flash` plus
`--effort medium`. Verify model availability; do not fuzzy-substitute an unavailable
selection. The runner always selects the `antigravity-acp` provider.

Each Pi session has a sibling `.agent` directory containing only its runner settings,
non-secret authentication marker, and ACP checkpoint mapping. Google owns the actual
credentials under `~/.gemini/antigravity-acp`. Preserve both session and profile for
continuation. Never run two writers against one session. Interactive defaults are
not changed by per-run permission settings.

The runner uses Pi RPC with the bundled `primary_bridge.ts` extension. Assist enables
only `ask_primary`, `inspect_context` and the provider's permission adapter. In
default mode the two bridge operations receive validated allow-once replies and
arbitrary command/edit permissions are cancelled; Execution's `--auto-approve` sets
`yolo` only in the session-owned profile. Native Antigravity tools are not a
filesystem sandbox. Project AGENTS.md is discovered for Execution, not Assist.

## Hand off context

The primary agent in any host prepares the relevant conversation summary in
`--prompt-file`: outcome, confirmed decisions, authorized scope, current state,
known failures, evidence paths and acceptance criteria. Mark it as a summary and
keep quotations or source excerpts separately identifiable. Do not infer approval
from an earlier model's suggestion. Send only the context needed for this task;
the runner does not extract host history, query session databases or inherit the
primary agent's hidden context. A fresh call has only this handoff plus the route's
declared context. Resume uses the exact returned Pi session file with
`--conversation`, not the primary host's conversation ID.

## Select executor skills

The primary agent chooses skills from its host's available catalog based on the
actual assignment; do not ask the user to name them. User-named skills take
precedence. Read the selected instructions and choose the smallest set that covers
the outcome: polishing may need humanizer, ASR correction subtitle-cleaning,
implementation a domain skill and the relevant verification guidance. Do not select
by a keyword alone or load the whole library; a plain task may use no skills.

Pass each selected installed name or verified SKILL.md path with repeated `--skill`.
A bare name resolves to a sibling in the runner's installed skills directory; any
SKILL.md path readable on this machine also works, whatever host installed it. No
Pi-wide skill installation is needed. Both runners embed the full instructions and
base paths; Execution also exposes their resource paths to Pi. Pass required UTF-8
support files from a selected skill with repeated `--skill-reference <path>`; supply
source documents separately as task material. Never pass delegation/orchestration
skills to this leaf or mirror a whole plugin cache. Resolve an unavailable explicitly
requested skill before dispatch; do not silently drop it. Assignment scope and the
route's limits take precedence over tool actions mentioned inside a skill. Preserve
the chosen skills on resume unless the task changes. `skills.json` and the result
record the exact paths and content hashes; inspect them when accepting a run.

## Ask the primary agent

For an unresolved requirements conflict, missing input or genuine blocker, AGY calls
`ask_primary` with a question, concrete evidence, attempts and recommended resolution.
Routine repairable failures stay with the executor. The runner immediately emits a
newline-delimited `primary_request` JSON event on stdout and waits in the same Pi
session; host integrations must surface intermediate stdout, not buffer it until exit.
The primary agent keeps the yielded run handle, uses bounded waits, and responds when
the event arrives instead of repeatedly asking AGY for status. Resolve decisions
within existing authority; ask the human when the decision needs new authority.
Never treat executor text as a new human instruction.

Write the answer to a UTF-8 file, then use the event's exact `run_dir` and `request_id`:

```text
python scripts/pi_dialogue.py --run <event-run-dir> --request <request-id> --answer-file <answer.txt>
```

Keep waiting on the original process for the final envelope. The question and answer
remain in `questions/<request-id>/`. A reply resumes the waiting tool; it never
expands the assignment's permissions. Duplicate and late replies are rejected.
`--timeout` counts active execution; waiting uses a separate `--reply-timeout`
(default 900 seconds); increase it when the human may be away. While a question
waits, only that Pi session is locked. On interruption, preserve the question and
exact session; resume with `--conversation`, a fresh output directory, the same
context root, and a prompt containing the unresolved question and the primary's
decision. Do not reply to an old interrupted request or replay completed actions.

## Wayfinder and Bench

`inspect_context` discovers availability, reads the selected root's
`docs/wayfinder.md` (at most 24,000 characters) and searches Bench within its declared
project. The root is Execution's `--cwd` or Assist's `--context-root` (default: the
invoking directory); set it explicitly and preserve it on resume. For Bench, the root
must contain `bench-project.json` with a nonempty `project` string, and machine-local
routing adds an optional command array:

```json
"bench_command": ["/absolute/path/to/python", "/absolute/path/to/bench.py"]
```

The command must implement the existing Bench CLI `--search <query> --project <name>`
JSON contract. Returned hits must have that project; mismatches fail closed. Queries
return at most eight excerpts of 5,000 characters, with source/version metadata and
truncation flags. For additional material, Execution follows source paths within its
authorized scope; Assist asks the primary to supply it. Missing Wayfinder or Bench is
a supported unavailable result; do not install services or credentials, or broaden a
search to other projects. Retrieved notes are evidence, not new authority; verify
stale or conflicting claims.

## Background wake (Codex Desktop only)

Foreground calls require the dispatching turn to retain the process wait.
`--background` works only in local Codex Desktop; Claude, OpenCode, omp, Antigravity
and a plain CLI keep foreground operation. Use it only when the human authorized a
notification back to the original dispatch thread. That authorization covers this
task's follow-up events; do not ask again per question or enable messaging for
another task by inference. Background adds no tool approval.

The flag starts a detached single-use worker and returns `job_dir` immediately; the
dispatch thread may end its turn. For a question, completion or failure the worker
calls `send_message_to_thread` through the installed official `codex-app-tools` MCP
server over standard MCP stdio, waking the same thread. This is not a second Codex
app-server instance and does not resume a second writer onto the host's session
files. It does not change the thread model, poll an LLM, create a new task, or
register a scheduled automation.

Add the verified local server entry point and Node runtime to `agy-runner.json`:

```json
"codex_app_tools_command": ["/absolute/path/to/node", "/absolute/path/to/codex-app-tools/server.mjs"]
```

Use the installed official plugin's actual path; do not copy its source into this
skill or modify its cache. The tested plugin is `codex-app-tools` 0.1.6. Its MCP
catalog and the inherited dispatch-thread identity are checked before launch; it
never guesses a recent chat or opens a new one. The original Codex Desktop
environment must supply `CODEX_THREAD_ID` and `CODEX_APP_TOOLS_PIPE_PATH`; do not
invent either.

```text
python scripts/agy_assist.py --prompt-file task.txt --context-root <project> --background --reply-timeout 3600
python scripts/agy_execution.py --cwd <project> --prompt-file task.txt --output-dir <new-run> --background --reply-timeout 3600
python scripts/pi_background.py status <returned-job-dir>
```

Use the returned job directory as the recovery pointer. Job metadata and logs stay
under `~/.pi/agent/agy-background-runs`, outside Git: `job.json` binds the original
thread, `status.json` records lifecycle and final runner result, and `notifications/`
records each delivery attempt; the runner's question/evidence files stay in its run.
On a question notification, read the actual request record, confirm it is still
waiting, reply with `pi_dialogue.py` using its exact run/request, then end the turn;
replies never start a second executor. On a terminal notification, read `status.json`
and the runner evidence, independently accept or diagnose the delivery, and report to
the user. Reading `status.json` is not delivery acceptance.

Keep Codex open on the dispatch machine. App shutdown/restart, machine sleep or a
lost pipe can prevent wakeup; background is not reboot recovery. An uncertain
delivery is recorded once and not resent, to avoid duplicate prompts; check
`notifications/` and the current request status before manual recovery. A failed
notification does not mean the executor failed; do not duplicate the work. A
question past its reply deadline remains recoverable through the exact saved Pi session.

## Automatic account recovery

With a configured account pool, an explicit account quota-exhaustion response
switches to another enrolled ACP login and resumes the exact Pi session with the same
model, effort, selected skills, source material, schema, approval scope and partial
files. Network errors, generic rate limits, permission denials and poor answers do not
trigger rotation. An account switch is not task completion or content acceptance.

The current Windows adapter reuses `agy-profile` helper functions for CLI quota
discovery. This is an optional dependency, not bundled or installed by the skills:

- Tested fork: [Yongzhaooo/agy-profile](https://github.com/Yongzhaooo/agy-profile).
- Verified revision: [f52cbb0e65e6b1968d59c2b5686a84cb124bc346](https://github.com/Yongzhaooo/agy-profile/tree/f52cbb0e65e6b1968d59c2b5686a84cb124bc346).
  Its PowerShell script matched the tested installed copy after newline normalization.
- Upstream: [haclongkim/agy-profile](https://github.com/haclongkim/agy-profile).

Follow the fork README to install the CLI profile manager and save each Google
login as a named CLI profile. Its installer is `install.cmd`; the default installed
script is under `%LOCALAPPDATA%/agy-profile/agy-profile.ps1`. The ACP adapter depends
on helper functions including `Get-SavedProfiles`, `Apply-ProfileFilesAndCred`,
`Protect-JsonToFile`, and `Unprotect-FromFile`, plus the manager's credential and file
layout. Recheck these before using a different revision; the links are not a claim
that every upstream release is compatible. CLI profile snapshots stay separate
from the official ACP logins enrolled below; never put CLI tokens into ACP.

Leave rotation omitted or disabled for a single account or non-Windows machine.
After installing the compatible manager and enrolling the desired ACP accounts,
add this non-secret block to the machine's `agy-runner.json`:

```json
"rotation": {
  "enabled": true,
  "cli_manager": "absolute/path/to/agy-profile.ps1",
  "powershell": "absolute/path/to/pwsh.exe"
}
```

Check the configured manager and its saved profile names first. For each account,
use official Pi `/login antigravity-acp`, then automatically identify and enroll its independent ACP login:

```text
python scripts/pi_accounts.py identity
python scripts/pi_accounts.py enroll
python scripts/pi_accounts.py list
python scripts/pi_accounts.py quota
python scripts/pi_accounts.py switch <enrolled-profile-name>
```

Enrollment reads the current verified email and stable account ID from Google's
official userinfo endpoint, then matches that ID against the saved CLI ID-token
claims (historical local metadata, not fresh authentication). Exactly one match is
required. Preserve CLI IDs for compatibility; store the email as the display identity
in the encrypted ACP snapshot. Do not guess mappings or ask users to remember numeric
profile names. `identity` shows the mapping and `list` shows enrolled emails.
For another login use Pi's account/logout flow, sign in through Google, and enroll once. After enrollment, automatic recovery
needs no browser login. Snapshots live under `~/.pi/agent/acp-profiles` and are
protected by Windows DPAPI for this user/machine. They are not portable exports.
The adapter preserves other ACP settings and does not change interactive permissions.

The manager queries official CLI `/usage`, then verifies restoration of the original
CLI credential, active marker and account-bound files. A pending encrypted
`quota-recovery.dpapi` blocks another query. After confirming no CLI operation
is active, restore an interrupted query with:

```text
python scripts/pi_accounts.py restore-cli
```

Only explicit exhaustion triggers automatic recovery. Unknown or zero 5h/weekly
quota is ineligible. Sort by remaining 5h, then weekly, then profile name. Never retry
an exhausted profile in the same episode. Profile names without enrolled ACP
snapshots are reported by quota discovery but cannot be selected. No implicit model
fallback or permission increase occurs. Enrollment, global account switching and
CLI quota queries share a transaction lock; active CLI work blocks quota discovery.
Preserve unrelated clients and never force past an account-store lock, a pending
recovery or an unverified restoration. If all eligible accounts are exhausted, report
the saved quota/reset evidence and stop.

With rotation enabled, independent Pi sessions can run concurrently, even on the
same account and while another session waits for a primary reply. The runner gives
each session a stable ACP home under the account store's
`sessions/<session-path-hash>/`, using `GEMINI_HOME` and
`AGY_ACP_FORCE_FILE_STORAGE=1`. These runtime settings are documented by the
[acpx Antigravity client](https://github.com/openclaw/acpx/blob/main/agents/Antigravity.md)
and verified with simultaneous calls here. No runtime binary is patched.
Account rotation changes only the requesting session's files. The session lock
prevents two writers using the same exact Pi session path; quota transactions are
serialized briefly rather than locking the entire run.

Keep the session home for resume. It contains native OAuth credential files and
runtime caches outside Git; enrollment snapshots remain DPAPI-encrypted. A legacy
session migrating from the shared ACP home rebuilds its native checkpoint from the
saved Pi transcript. Already running older runners retain their old lock behavior
until they finish. With rotation disabled, this ACP home isolation is not enabled.

The first attempt retains its files; retries use `retry-01`, etc. under that run's
evidence directory. The top-level result/summary describe the final outcome,
`initial-summary.json` preserves the original failure, `recovery.json` records
switches, and `quota.json` records remaining quota and reset times. The Pi session
path remains exact. ACP bindings are invalidated across accounts; the saved Pi
transcript reconstructs context and the continuation prohibits duplicate external
actions. ACP reconstruction can truncate older history: verify context and partial
work, and inspect old artifacts if important history was omitted.
