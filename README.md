# Sayloom Development

This repository contains the current local Sayloom implementation. It accepts
Voiceitt-generated, typed, or pasted text; provides an editable Original and a
directly editable Prepared result; fails open to Original; and publishes exact
current Prepared as Outgoing for explicit copying or local Raycast delivery.

The current implementation is one stage of the product described in
[`PRODUCT.md`](PRODUCT.md), the sole authority for Sayloom's purpose, audience,
positioning, roadmap direction, and feature scope. In particular, the intended
product repairs likely Voiceitt word-recognition errors and calls its generated
result **Prepared**. This checkout uses one automatic, versioned preparation
policy for least-change spelling and passage-supported recognition repair.
Relevant enabled, explicitly saved Personal Corrections may inform that request;
they never command replacement. Offline verification does not establish model
effectiveness or installed-runtime acceptance. Hosted operation remains deferred.

The [product implementation plan](docs/product-implementation-plan.md) records
the current delivery sequence. The [documentation map](docs/README.md) identifies
current authorities and deferred research references, including the
[evaluation map](docs/evaluation-mvp-map.md).

The Python package and machine-level identifiers are deliberately neutral and
independent of the display brand.

![Sayloom Development workspace](docs/images/sayloom-development.png)

## Development states

Requirements: macOS, Python 3.12+, and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked
scripts/dev.py activate
scripts/dev.py
```

Every checkout has one named external state. Commands infer it from the current
checkout, so routine use requires no name, path, port or `--state` argument.
`activate` creates a missing state, names it from the sanitized Git branch, reuses
shared development configuration with optional state overrides, and prepares its
isolated database before making it the Raycast development instance. Existing
databases receive a managed backup before migration/seeding. No command falls back
to shared operating data. `init` remains available for database preparation without
activation or backup enrollment; `create [NAME]` supports an uninitialized state,
custom name or `--port`.

Activation automatically enrolls only this state in managed-backup expiry, using
the existing 30-day default or configured override, and runs selected-state
maintenance immediately. First-time installation of the hourly background task
requires one interactive confirmation. An incompatible, partial or unhealthy
installation requires explicit repair; activation never silently replaces it.
Normal application startup still never migrates, seeds or installs maintenance.

Development states now live under
`${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/`. The explicit
`migrate-state-root` command moves every registration from the former
`~/Library/Application Support/local-text/dev-states/` root; activation does not
move legacy states. Migration never invokes pruning. After validating all source
and destination registrations, migration stops only the registered development
services it will move and verifies that they are stopped. It copies all states
into a hidden staging directory, verifies each manifest and every filesystem entry, then
switches registration as one guarded operation and removes their stale
LaunchAgent plists. Migrated services remain stopped; run `scripts/dev.py
restart` from each checkout you want to start. An interrupted switch blocks
ordinary state commands until the same migration command completes it.
Rerunning after success reports that the destination is already in use;
rerunning after an interruption resumes from verified matching data. A
same-named destination with different registration or data is rejected and is
never overwritten. This command does not run database-schema migrations; those
belong to explicit initialization, restart, activation or `db` operations.

Running `scripts/dev.py` without a command reports the current checkout's state,
configuration, schema, service, and port. `restart` verifies the repository,
backs up and initializes the database, then restarts only this checkout's
state-scoped service. Multiple checkout states may run concurrently on their
persisted ports. Missing, changed, cross-checkout, duplicate, and path-escaping
manifests are rejected before use.

Use `scripts/dev.py logs` to show the last 100 lines from both `service.log` and
`service-error.log` for this checkout's registered state. `-n LINES` and
`--lines LINES` change the positive line count; equivalent `-f` and `--follow`
options continue showing appended output until interrupted. The streams receive
neutral labels, valid JSON entries are indented for readability, and private
filesystem paths are never printed. The command never falls back to another
checkout's state and fails without displaying log content
when the selected files are unavailable. It only presents content already in
those external logs and does not change log format, retention, redaction, or
destination.

For provider troubleshooting, run `scripts/dev.py logs --provider-traffic`.
This creates a temporary, state-scoped diagnostic session and follows both log
streams until interrupted. **While active, the logs contain the exact Gemini or
OpenAI request JSON—including the actual dictated/transcribed text and cleanup
prompt—and the exact response body, including error bodies.** They do not contain
request headers, authorization values, API keys, or credential-bearing URLs.
Press Ctrl-C as soon as diagnosis is complete; the opt-in is removed when the
viewer exits. Runtime enables diagnostics only while the viewer holds an
exclusive lock, so an unlocked marker left by a killed viewer—or marker content
that happens to match a reused process ID—cannot reactivate logging. The next
session safely reclaims an unlocked marker. The diagnostic switch cannot be
persisted in a development environment file and is unavailable in the release
profile. After the development service has been restarted once onto code
containing this feature, starting or stopping a diagnostic session requires no
further restart.

Raycast continues to use `127.0.0.1:7523`. After preparation, `scripts/dev.py activate`
moves the current checkout to that port and atomically repoints each installed managed
Raycast alias to that checkout; the previous owner moves to the current
state's old port. Preparation failures leave a different active state's service,
port and aliases unchanged. A newly created state or recovery capture may remain
for retry; the final service handover is not a transactional rollback mechanism.
Alias conflicts are rejected before state changes. Production
remains separate on reserved port 7532. Use
`scripts/dev.py list` to inspect every registration and its Prune eligibility,
including the reason for each no. `remove` deletes the current checkout's
external state after confirmation.

**`scripts/dev.py list --prune` permanently deletes entries marked yes without
a confirmation prompt, including their associated state databases and
environments.** Listed Supacode worktrees in this Git repository qualify only
when they have no uncommitted changes (including untracked files), no unpushed
commits, and their HEAD is fully merged into local `main`. Pin and archive
status do not affect eligibility. "Pushed" means every HEAD commit is reachable
from a cached remote-tracking ref; this command does not fetch. Missing Git
evidence blocks pruning. The current and primary checkouts, foreign-repository
worktrees, and worktrees without Supacode registration are protected.

Cleanup stops checkout-bound Amp runners, rechecks eligibility, archives the
worktree through Supacode if necessary, then checks Git safety again before
deleting the worktree and associated states. Failures preserve the affected
resources; a worktree already archived during pruning may remain archived.
Orphaned states (missing checkout and no Supacode registration) remain eligible
for state-only cleanup. Plain `list` remains read-only.

The tracked `supacode.json` runs `init` after Supacode creates a worktree, maps
its repeatable run command to the controlled `restart`, and runs
`remove --all --yes` only before deletion. Reversible archive leaves state
intact, and a cleanup failure blocks deletion. Existing worktrees can run
`scripts/dev.py init` once after receiving this revision; they also need the
revision before their services can use ports other than 7523 because each plist
executes that worktree's own runtime scripts.

The local default is the `development` profile and displays **Sayloom Development**. A release process can explicitly select release branding with `LOCAL_TEXT_PROFILE=release`. Application startup performs no database migrations or seed writes. If the database is absent or at the wrong schema revision, `/health` reports `setup_required` with HTTP 503 rather than changing it.

Evidence Collection is fully retired. The Workspace, normal runtime, administration
commands, development configuration, and participant-package tooling contain no live collection
surface. Historical research documents remain for provenance and grant no authority to resume
collection or evaluation.

The formal Smart-evaluation toolchains are retired: the fixed eight-arm benchmark,
automatic-strategy evaluation harness, and evaluation-only adapters have been removed.
Their [harness](docs/archive/automatic-strategy-evaluation-harness.md) and
[benchmark](docs/archive/correction-benchmark-pipeline.md) documentation remains historical
provenance, not operating instructions or evidence that Smart works. The owner will use
Sayloom normally and see how it goes; no separate effectiveness assessment is required.
Live correction safety checks and engineering, privacy, and operational verification remain.

## Cleanup providers

Cleanup is enabled by default for every Original update, regardless of whether it came from typing, ordinary paste, or compatible dictation. Replacing a fully selected Original clears the previous Prepared result for the new session; incremental input keeps the last result visible while cleanup is waiting or running. During either kind of reprocessing, outgoing state immediately fails open to the current Original text. Reloading the page clears both editors and the process-local outgoing state without changing durable prompt or cleanup settings. Dictation tools that signal a write with an untrusted synthetic paste followed by a trusted input event receive compatible caret and focus handling, but that event sequence is not a required input API.

The fixed cleanup contract permits capitalization, punctuation, apostrophe, and
whitespace normalization while preserving every lexical word in source order,
including fillers such as `erm`, `hmm`, `uh`, and `um`. Instruction-following,
added wording, substitutions, duplication, reordering, and word removal are
rejected locally and fail open to Original. Configured prompt
versions provide guidance only within this fixed boundary; broader grammar,
tone, or wording rewriting is not a current cleanup mode.

Development configuration uses one shared file and an optional state-specific
file inside the external state directory:

```text
~/.config/local-text/development/environment
${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/STATE_NAME/environment
```

The shared file is loaded first. The state-specific file is loaded second and
may override shared values. Existing state-specific files under the former
`~/.config/local-text/development/states/` layout remain readable and move into
the state directory on the next `init` or `restart`. Status prints the exact
paths and a sanitized effective result without displaying credential values.
Each file uses unquoted `KEY=value` entries:

```sh
LOCAL_TEXT_GEMINI_API_KEY=replace-with-your-key
# Optional legacy Gemini-only settings:
# LOCAL_TEXT_GEMINI_MODEL=gemini-3.5-flash
# LOCAL_TEXT_CLEANUP_TIMEOUT_SECONDS=30
```

With no explicit route order, this remains the compatible Gemini-only route:
the selected Gemini model followed by `gemini-2.5-flash` within the existing
30-second total deadline. Existing `GEMINI_API_KEY` and `GOOGLE_API_KEY` values
remain compatible with that legacy route.

Gemini, direct OpenAI, and OpenRouter settings may coexist in the same file.
Credentials and model settings do not select new routes or issue requests at startup.
Unselected provider settings do not change the active route. Each selected route
requires `LOCAL_TEXT_CLEANUP_ROUTE_ATTEMPT_SECONDS`, with one positive allocation per
attempt, totaling no more than the cleanup timeout (for example, `18,12` within 30 seconds).

Cross-provider fallback is activated only by this complete, exact contract:

```sh
LOCAL_TEXT_CLEANUP_ROUTE_ORDER=gemini,openai
LOCAL_TEXT_GEMINI_API_KEY=replace-with-paid-gemini-key
LOCAL_TEXT_GEMINI_MODEL=gemini-3.7-flash
LOCAL_TEXT_GEMINI_QUOTA_GROUP_ID=gemini-paid-project
LOCAL_TEXT_OPENAI_API_KEY=replace-with-paid-openai-key
LOCAL_TEXT_OPENAI_MODEL=gpt-5.6-luna
LOCAL_TEXT_OPENAI_QUOTA_GROUP_ID=openai-paid-project
LOCAL_TEXT_CLEANUP_PAID_DATA_ACKNOWLEDGEMENT=paid-external-cleanup-v1
LOCAL_TEXT_CLEANUP_ROUTE_ATTEMPT_SECONDS=18,12
# Optional:
# LOCAL_TEXT_CLEANUP_TIMEOUT_SECONDS=30
```

The quota-group identifiers must be valid technical identifiers and must differ.
To use direct OpenAI first with Gemini as fallback, set
`LOCAL_TEXT_CLEANUP_ROUTE_ORDER=openai,gemini`; all other cross-provider requirements
remain the same. Attempt allocations follow route order (`18,12` gives OpenAI
18 seconds and Gemini 12 seconds). A state-specific override can change just this
route-order key without changing the shared provider configuration.

Once cross-provider fallback is selected, any missing, invalid, or unacknowledged
setting disables every provider client and preserves Original fail-open. Generic `OPENAI_API_KEY` is
never used. Arbitrary provider endpoints, route orders, and production model IDs
are not supported.

OpenRouter is also available for normal application cleanup, independently of
benchmarks or evaluation tools. Select it explicitly:

```sh
LOCAL_TEXT_CLEANUP_ROUTE_ORDER=openrouter
LOCAL_TEXT_OPENROUTER_API_KEY=replace-with-openrouter-key
LOCAL_TEXT_OPENROUTER_MODEL=qwen/qwen3-30b-a3b-instruct-2507
LOCAL_TEXT_CLEANUP_PAID_DATA_ACKNOWLEDGEMENT=paid-external-cleanup-v1
LOCAL_TEXT_CLEANUP_ROUTE_ATTEMPT_SECONDS=30
```

`LOCAL_TEXT_OPENROUTER_MODELS` accepts an ordered comma-separated list of one or
two distinct models. It supports the Qwen model above, `openai/gpt-4.1`, and
`openai/gpt-4.1-mini`. The singular `MODEL` remains compatible; if both forms are
set, they must describe the same single model when OpenRouter is selected.
Conflicts fail closed rather than silently choosing one form. State overrides
replace the same key; to switch forms, remove or empty the inherited plural key
and ensure the singular value agrees, or remove the singular key from shared settings.

GPT models require `LOCAL_TEXT_OPENROUTER_ENDPOINTS`, one serving endpoint per
model in matching order: `azure` or `azure/swedencentral`. For example, use
`MODELS=openai/gpt-4.1,openai/gpt-4.1-mini`, `ENDPOINTS=azure,azure/swedencentral`
(both with the `LOCAL_TEXT_OPENROUTER_` prefix), and allocations `18,12`.
These are serving-provider identifiers, not arbitrary URLs. Pinned routes prohibit
OpenRouter endpoint fallback and reject responses whose serving provider is not Azure.
All OpenRouter requests require ZDR, deny data collection, and require parameter support.
The existing shared deadline, qualifying-failure fallback, and Original fail-open
rules apply. Generic `OPENROUTER_API_KEY` is not used.

The Workspace's expandable **Cleanup route** disclosure and the sanitized
`cleanup_configuration` object in `/health` and `/api/config` report the active
status and provider/model order without credentials. Cross-provider cleanup sends
the current text and cleanup instruction to paid Gemini. Only after a qualifying
Gemini failure may it send the same current text and instruction to paid OpenAI.
Routine cleanup does not retain Original, Prepared, or provider payloads.

Create the shared file with an editor so the credential does not enter shell
history or command arguments:

```sh
install -d -m 700 "$HOME/.config/local-text/development"
"${EDITOR:?Set EDITOR first}" "$HOME/.config/local-text/development/environment"
chmod 600 "$HOME/.config/local-text/development/environment"
scripts/dev.py restart
```

The files and keys must never enter Git. Only the cleanup keys shown above are
accepted; files must be regular, non-symlink files with mode `0600`, are parsed
as data, and are never sourced as shell code. Database path, state directory,
profile, service label, and port overrides are rejected: those runtime values
remain exclusively bound by the selected state manifest.

## Durable prompt configuration

SQLite in the external profile state directory is authoritative for the seeded prompt, immutable custom prompt versions, exact durable prompt selection, target definitions and target-operation errors, seed state, and one-time import status. Workspace cleanup requests omit a page-session prompt override, so the server resolves the durable active prompt and returns its exact ID and content hash. Every active prompt is wrapped in the fixed `preparation-v1` contract before it is sent to a provider. Legacy Off/Conservative/Smart settings and request fields cannot disable or change the effective automatic policy; the retired preference-write route returns 410. No preference migration runs at startup. Expanded prompt management is intentionally outside the Workspace surface.

The **Settings** destination manages Personal Corrections and target definitions for Amp, iTerm, Supacode, and VS Code plus bounded user-authored targets. There is no preparation-mode selector or on/off control. **Save definition** never installs. **Install/Regenerate command** explicitly writes one generated command to the configured Raycast Script Commands directory, and Disable/Remove state their command-removal consequences. Generated commands consume only the current outgoing-state API, never press Return, and leave hotkey assignment to Raycast and the user. Application and macOS permission state remains **Not verified** until it is exercised on the Mac that runs Raycast. The fixed **Dev: Open Sayloom** command and four fixed Gate 1 send commands remain available during managed-command verification.

Original and Prepared default to resizable stacked panes and can switch to a resizable side-by-side layout on wide viewports. Layout, divider positions, and the collapsible navigation rail are local browser preferences; pane maximization is temporary. Both dividers support pointer and keyboard adjustment, and the editors scroll independently. Prepared starts from generated wording or whole Original and is directly editable, including deliberately empty wording. Owner edits are protected from generation and late responses. Generated recognition repairs remain distinguishable and unchecked for saving; only explicit **Save selected corrections** persists new corrections. Outgoing is current Prepared exactly. Cleanup and publication failures provide persistent, expandable, copyable safe details without including operating text, provider payloads, credentials, stack traces, or private paths.

Each preparation request reads current enabled mappings without writing retrieval events or
history. Retrieval uses exact normalized lexical boundaries and supplies only reusable
before/intended phrases, operations and full restrictions, with at most 50 unique matches.
A 51st match or retrieval failure omits the entire contribution and shows a content-free
diagnostic while ordinary preparation continues. Retained Original, historical sentences,
approval history, identifiers and unrelated aliases never enter provider requests.

Cleanup details distinguish provider authentication/access rejection, quota or rate limits, provider service errors, other HTTP rejection, transport failure, timeout, malformed provider responses, and output rejected by provider or local safety checks. The attempted model and provider HTTP status are included when available. Cleanup uses `gemini-3.5-flash` by default and makes one bounded `gemini-2.5-flash` fallback attempt after HTTP 429 or 503; a five-minute per-model cooldown prevents automatic cleanup from repeatedly hitting a transiently failing model. The cleanup timeout remains the total deadline, and every exhausted path still fails open to Original. Normal server logs record only structured provider/model, category/status, duration, and input-length metadata; they never record operating text, prompts, credentials, headers, or provider payloads. The temporary development-only provider traffic session documented above is the explicit exception for request payloads and response bodies; it still never records credentials or headers.

Normal startup only checks schema state. Development-state administration is explicit:

```sh
scripts/dev.py db
scripts/dev.py db migrate
scripts/dev.py db seed
scripts/dev.py init
```

Use `scripts/dev.py restart` for a development update rather than running
migration steps individually. Restart and activation run `scripts/check --quick`
(locked dependency readiness, Ruff, JavaScript syntax, diff and shell checks),
validate selected configuration and read-only schema compatibility, then make an
online SQLite backup before controlled migration/seeding and restart. Health
verification follows startup. A supported pending migration preserves existing
records; unknown, incompatible or unversioned populated schemas are refused before
service/port changes. Quick-check failure leaves state and services unchanged.

Development does not require a Stable installation. Ordinary restart/activation
does not run pytest: an unrelated failing test does not block it. Run
`scripts/check --full` explicitly for the complete suite, including isolated Stable
lifecycle tests on disposable ports, not the installed Stable port.
A loaded development service must match the selected
checkout, state root, name, label, and port before it can be stopped. Existing
plists from another state root are not replaced or removed, even when unloaded.

Restart preserves development records; it never resets data. To deliberately
replace a disposable state, select it with `scripts/dev.py remove --state NAME`
and confirm removal, then run `scripts/dev.py activate` to create and activate a
fresh inferred state. Use `scripts/dev.py create NAME` to retain a custom name.
Removal deletes that selected state's database, backups, logs, development and
backup-maintenance registrations, and state-local configuration; recreation follows
the normal creation/inheritance rules, not a guaranteed empty Personal Corrections
profile. Other states, shared configuration and the shared hourly maintenance task
are not cleared. There is no data-only reset command; retaining
state-local configuration while clearing data would require a separate design.

### One-time configuration import

The importer reads an explicitly supplied directory and never discovers, modifies, or deletes a source. Only these optional files are allowlisted:

- `cleanup-prompt.txt`: UTF-8 cleanup instruction, imported as a new active immutable version.
- `preferences.json`: a JSON object whose only supported key is the boolean `cleanup_enabled_by_default`.

Other files—including databases, history, text content, diagnostics, logs, and recordings—are ignored. Preview prints the exact imported values and a confirmation digest:

```sh
scripts/dev.py db import-preview /path/to/configuration-directory
scripts/dev.py db import-confirm /path/to/configuration-directory \
  --digest COPY_THE_PREVIEW_DIGEST_HERE
```

Confirmation rereads the allowlisted source and rejects a stale digest. The write is one transaction, records completion, and rejects every later import attempt.

## Development

For publication and Stable approval, follow the
[verification policy](docs/verification.md): full Linux CI, manually selected
application/Mac checks, separate browser coverage and candidate-bound evidence.
Local checks do not establish hosted CI or real-service acceptance.

```sh
scripts/check
scripts/check --full
scripts/check --quick
```

Bare `scripts/check` and `--full` run locked dependency sync, Ruff, the complete
pytest suite, JavaScript syntax, diff and shell checks. `--quick` skips only pytest;
selected configuration/schema readiness is checked by the development controller,
not by this state-independent repository command. Each phase reports its duration and total
elapsed seconds, followed by the final exit status. Pytest reports failures as
they happen without stopping the remaining tests. Immediate notices include the
test name (without parameter values), phase, duration, known exception type, and
test definition location; messages and assertion values remain in pytest's normal
end-of-run diagnostics rather than being repeated in these notices.

Stable lifecycle tests share a disposable, session-scoped `XDG_CACHE_HOME` for uv
downloads and build dependencies. Before controller installations, one explicit
locked sync prepares that cache in a disposable seed environment, then removes
the seed environment. Preparation reports its own duration and a progress-log
path; failure stops the session once with a nonzero status instead of repeating
failed installs. Preparation can still fail on slow/unavailable downloads; it
does not fix network performance or extend the existing 300-second sync limit.
Each installation still has its own home, environment, configuration, database,
port, and service identity. The cache is not an installed runtime and does not
change production environment filtering.

Do not use hot reload for validated coding tasks. Use the controlled
`scripts/dev.py restart` workflow described above.

## State-scoped launchd service

Render a selected state's plist for review without changing machine state:

```sh
uv run python scripts/render-launchd-plist.py \
  --state feature-workflow > /tmp/local-text-development.plist
plutil -lint /tmp/local-text-development.plist
```

`restart` installs or reloads only the current checkout state's user agent. Runtime logs
and all future operating data belong in that external state directory, never in
this repository.

End-user Preferences and Keychain-backed credential management are deferred;
this developer-safety gate intentionally provides no Preferences or Keychain UI.

## Stable workflow

Stable is an independently prepared checkout of `main`, served with the release
profile on **7532** by default. Development's Raycast port remains **7523**,
selected by `dev.py`. Neither installation requires the other, and they need
not run on the same machine. Both controllers discard ambient application,
Python import, pytest-option, and uv environment-path overrides before executing selected
application commands; `UV_OFFLINE` remains available for offline preparation.
Stable never follows an active worktree or copies uncommitted implementation.
Do not pull or edit its checkout manually: the default launch command selects
and verifies published canonical `main`.

### Launch, stop, or uninstall Stable

Host prerequisites are macOS, Python 3.12 or newer, Git, `uv`, `launchctl` and
`lsof` on PATH. The launcher reports missing tools; it does not install system
tooling. From a reviewed checkout containing the Stable tooling, first run:

```sh
python3 scripts/stable.py
```

With no subcommand, this clones published `main` into
`~/.local/share/local-text/stable-checkout` when absent, previews the exact
candidate and required local-evidence review, and asks before preparing the
installation and starting it. A missing fresh database is explicitly initialized
and seeded within that approval; existing data is never implicitly reset.
Existing installations retain their selected paths, configuration and port.

After installation, use the generated entry point from any directory:

```sh
stable="$HOME/.local/share/local-text/stable-runtime/stable"
"$stable"
"$stable" stop
"$stable" uninstall
```

The default command checks the latest published version, updates and prepares
the database when approved, then ensures the owned service is healthy. It leaves
an already-current healthy service running. `stop` is offline and idempotent.
`uninstall` asks for confirmation, removes owned service and application
artifacts without requiring working application dependencies or network, and
retains configuration, databases and recovery material. Changed/unowned commands
and checkouts are retained and reported rather than deleted. Older retained
sources/environments remain recovery material; there is no automatic pruning.

The entry point uses the resolved host Python, not the application environment;
keep that supported Python installation available. No global PATH is modified.
An existing protocol-1 installation needs the reviewed external adoption below,
not this first-install command or a manually pulled checkout.

### Advanced preparation and configuration

The compatibility `install` operation prepares without starting:

```sh
python3 scripts/stable.py install
```

Defaults are the Stable database at
`~/.local/share/local-text/stable/local-text.sqlite3`, provider
configuration at `~/.config/local-text/stable/environment.json`, and Raycast
commands at `~/.config/raycast/scripts`. Existing data is offered for reuse,
not initialized or replaced. Override any path independently:

```sh
.venv/bin/python scripts/stable.py --checkout /path/to/stable-checkout install \
  --database /path/to/private/stable.sqlite3 \
  --configuration /path/to/private/stable-environment.json \
  --raycast-directory /path/to/raycast/scripts
```

`--checkout` takes a directory path, not a branch name. For `install`, it can
appear before or after the subcommand.

For an isolated installation, `install --port PORT` persists a different loopback
port (1024–65535, excluding development's reserved 7523). Listener ownership,
startup, health checks, and generated Stable Raycast commands all use that port.
The port cannot be changed by reusing an existing installation. Use separate
runtime, database, configuration, and command paths for disposable installations.
Existing manifests without a port retain 7532 without being rewritten.

The bundled, port-aware controller uses launcher protocol 3 and can read protocol-1
installations for reviewed adoption. Protocol-2 installations are refused.
An older installed controller intentionally refuses automatic
updates across launcher protocols; adopting this revision requires a separately
reviewed controller upgrade, not a manual pull or an application restart.
New installations also require a clean `main` checkout with the matching launcher
protocol and port-aware application APIs. The installer rejects an older source
protocol before creating configuration or preparing an environment.

Existing files require an explicit reuse confirmation; `--yes` alone does not
consent to reuse. For reviewed noninteractive reuse, add `--reuse-existing`.
An existing managed installation is offered unchanged, never reinstalled;
conflicting path overrides are refused. If the default JSON file is absent, an
existing Stable `environment` file is offered for reuse without conversion or
replacement. Its private (0600) literal `KEY=value` or `export KEY=value`
assignments are read as data, never sourced or executed. Shell substitutions,
commands, duplicate keys, and unsupported settings are refused. An existing
JSON file takes precedence; `--configuration` overrides discovery.

On a fresh setup, add `--initialize` to create the database. After confirmation,
a missing default configuration is created privately as `{}` (no external
provider); an explicitly selected configuration must already exist.

New configuration uses a regular **0600 JSON object** of provider/model settings,
using the `LOCAL_TEXT_GEMINI_*`, `LOCAL_TEXT_OPENAI_*`, `LOCAL_TEXT_OPENROUTER_*`,
`LOCAL_TEXT_CLEANUP_ROUTE_ORDER`, `LOCAL_TEXT_CLEANUP_ROUTE_ATTEMPT_SECONDS`,
`LOCAL_TEXT_CLEANUP_TIMEOUT_SECONDS`, and
`LOCAL_TEXT_CLEANUP_PAID_DATA_ACKNOWLEDGEMENT` names supported by `Settings`.
Values are strings. An empty object enables no external provider. Keys selecting
the profile, database, diagnostics, or development state are not accepted;
Stable sets its own runtime boundary and does not inherit shell API keys.

Installation prepares locked dependencies at a permanent external path, copies
the control script outside the checkout, writes a user LaunchAgent, and installs
Stable-prefixed Raycast commands. It **does not start the service** or migrate an
existing database. Only a new database can be initialized with the additional
`--initialize` option, which explicitly migrates and seeds after confirmation.
Existing command collisions are refused, not overwritten.

The default private runtime is `~/.local/share/local-text/stable-runtime`,
separate from configuration files, for which use `~/.config/local-text/stable/`.
This avoids introducing spaces into the default runtime path. Select another
runtime directory with the global `--root` option. All runtime, data,
configuration, and generated command paths must be outside the checkout.
Installation must not be used to
blindly replace an older Stable service: inspect its registration, launcher,
environment, data paths, and health first. It never restores a stash or removes
untracked files.

### Diagnostics and compatibility operations

`status` remains diagnostic. Separate start/restart/update operations remain
compatibility commands, not steps required for everyday launch:

```sh
stable="$HOME/.local/share/local-text/stable-runtime/stable"
"$stable" status
"$stable" start
"$stable" restart
"$stable" update --dry-run
"$stable" update
```

`status` reports local service ownership, HTTP health, schema readiness, installed
commit, and updates from a fresh GitHub `main` fetch. This fetch changes only Git
objects and a dedicated reference, never the checkout. The explicit upstream
defaults to `https://github.com/dmclark/sayloom.git`, independently of `origin`;
`--upstream` at installation can still select another source for installation and
status. **Updates now deliberately refuse noncanonical upstreams.** Only the
canonical `github.com/dmclark/sayloom` HTTPS URLs (with or without `.git`),
`git@github.com:dmclark/sayloom.git` and
`ssh://git@github.com/dmclark/sayloom.git` qualify. This narrows the previous
custom-source update contract; there is no CI bypass or alternate trust policy.
Offline checks report availability as `unknown`. Ahead/divergent history is not
treated as a safe update.

`start` and `restart` use only the installed revision and environment. They never
fetch, sync dependencies, migrate, initialize, or seed. LaunchAgent runs Stable
at login; failed startup is reported rather than retried indefinitely. A stopped
or crashed service can be started explicitly after inspecting status/logs.

`update` previews the exact candidate commit, changed files, migration identifiers,
requested seed action and Linux CI eligibility/blockers before confirmation.
`--dry-run` does not prepare dependencies or rehearse migrations; an ineligible
candidate returns a nonzero status. The credential-free public GitHub API lookup
requires the exact candidate's successful `main` push workflow
`.github/workflows/ci.yml` and its `Linux full checks` job, including the latest
run/attempt. Missing, pending, failed, cancelled, skipped, neutral, malformed,
unverifiable or rate-limited results refuse the update. No `gh` login or hosted
Mac check is needed.

Before the existing update confirmation, the operator must review applicable
candidate-bound local evidence under [the verification policy](docs/verification.md)
for the **complete installed-to-candidate delta**, including selected Mac/browser
and separately authorized real-service evidence. Resolve missing required evidence
before approval. The controller verifies Linux CI only, not local evidence;
`--yes` does not waive this responsibility or create a second approval stage.
A different candidate requires renewed impact and evidence review.

After confirmation, update prepares a separate locked environment and validates
synthetic commands without provider credentials. It no longer reruns the
candidate-wide pytest, Ruff or JavaScript syntax checks. It revalidates the
installation/schema basis and Linux eligibility before stopping Stable, then
rechecks CI before replacing code. CI metadata is not part of structural plan
equality. The previewed SHA remains pinned even if upstream moves. Dependency or
CI preparation failure leaves the running service untouched.

Schema migration uses a verified SQLite backup and is rehearsed on a copy before
touching the original. **Stable is stopped before backup and rehearsal**; both
occur within the maintenance window, not uninterrupted service. Pre-mutation
failure attempts to recover the previous revision/service. Existing data is
retained by the migrations, subject to
review of the particular transformation; the script cannot prove a migration is
non-destructive. Historical migration edits, unknown revisions, non-linear graphs,
launcher protocol incompatibility, dirty tracked files, and untracked collisions
are rejected. `--seed` explicitly requests deterministic seeding as part of the
approved update; it is not a normal startup action. `--yes` accepts the displayed
operation without an interactive prompt and should be used only after review.

### Adopt the new copied controller

The installed controller is a copy outside the checkout. The pinned multi-file
controller bundle declares launcher protocol 3. Pre-bundle protocol-2 controllers
copy only `stable.py`, leaving its required backup/deletion modules absent.
The protocol boundary makes those controllers refuse the candidate during
install, update and clean-install before replacing the runtime or database.
Fetching source or cloning a disposable candidate can still occur before refusal.
Do not reset the installed checkout, edit its manifest, overwrite the copied
controller or reinstall over it.

Protocol-2 installations currently have no supported transition to protocol 3,
including through this bootstrap. They fail closed and require a separately
reviewed handover implementation. This boundary does not reconcile old backup
safety catalogs, register databases for maintenance, or authorize populated
correction-data migrations.

Use standalone `scripts/stable-bootstrap.py` from the exact reviewed, published
revision. Obtain that file independently of the managed checkout, verify its
SHA-256 against the review record, and use supported host Python with the host
prerequisites listed above. From its download directory, its one-command
interface is `python3 ./stable-bootstrap.py --revision FULL_REVIEWED_SHA`;
`--root` selects a nondefault installation. This interface is not a pinned live
adoption recommendation: the release approval must supply the actual full SHA,
bootstrap digest, download location and copyable invocation after publication.
Unpublished implementation and synthetic source SHAs cannot be used for live
adoption. Live installation changes require separate owner approval.

The bootstrap independently acquires canonical source, checks the exact pin and
its own file bytes, inventories the selected installation and previews backup
and rollback locations before confirmation. It supports a protocol-1 manifest,
newer protocol-1 copied controller, legacy literal configuration and mismatched
checkout without inventing a historical recovery record. Unsupported
protocols fail closed. The original checkout is retained; adoption uses new
source and dependencies. GitHub authentication and checkout-local dependencies
are not required. The ordinary protocol guard remains in place.

After success, use the ordinary generated `stable` command. The synthetic
acceptance test executes the actual bootstrap outside the managed checkout,
then ordinary launch and another release update. This is not owner-installed
acceptance. If `main` moves before adoption, review a new pin; recovery can use
the original reviewed bootstrap pin without selecting a new release.

### Recover without silently restoring older data

Every replacement, including a code-only update, retains consistent SQLite
backup, source archive and Git bundle, copied controller/manifest/command and
service metadata, configuration, and environment under private runtime backups.
Integrity checks and schema/source identity are recorded before activation.
SQLite backup includes committed WAL content; it is not a live main-file copy.
Backups do not authorize bypassing release verification or populated-store
migration refusal.

An interrupted or failed data-changing update leaves a persistent maintenance
record and blocks normal startup. Status and the private `operation-error.log`
and service logs explain the failure. Before database mutation, an ordinary
failure attempts to recover the previous compatible code/environment. Once
mutation begins, there is **no automatic database restore or schema downgrade**.

```sh
"$stable" --recovery candidate
"$stable" --recovery previous --restore-backup
```

Retry acquisition/preparation failures, or choose `--repair` to rebuild managed
artifacts while preserving configuration and database. Repair cannot fix failed
verification, unknown protocols, unmanaged listeners or unsupported migrations.
Interactive failures offer retry, repair, or clean installation in that invocation;
noninteractive failures report choices and exit nonzero without guessing.

`--clean-install` previews a fresh sibling database with reset application
settings, retained provider configuration and archived original runtime/data.
It requires a separate confirmation; ordinary `--yes` is insufficient.
`--confirm-clean-install` is an explicit noninteractive acceptance of that reset.
Cancellation leaves the original database/runtime/configuration unchanged.
An earlier interrupted transaction and its backup locations are also retained.
Populated correction data remains in the original database: clean installation
does not claim to migrate or silently clear it.
The fresh database must be explicitly registered for healthy managed-backup
maintenance before the original service or installation is replaced. A readiness
refusal retains the preparation; retry uses that same fresh database after setup.

Recovery requires confirmation. Previous-runtime recovery after database mutation
requires explicit backup restoration; this can discard newer writes. The current
database is backed up before restoration as an additional recovery point. If its
schema or SQLite integrity is damaged, the stopped database and its journal files
are preserved instead, so damaged schema metadata does not prevent recovery.
Interrupted first-time initialization can be resumed explicitly with
`recover --use candidate`; this completes migration/seeding without replacing the
new database. It is not a normal startup action.
Managed database/configuration copies expire after 30 days by default, with a
validated private-configuration override and explicit per-user maintenance setup.
Source archives/environments and original retained databases are separate holdings;
expiry does not remove an entire mixed recovery directory. Expired or unknown
backups are not eligible for restore. See [managed backup safety](docs/managed-backups.md)
for registration, deadlines, deletion-safe restore and reviewed legacy reconciliation.
Code rollback alone cannot undo a migration.

Stable's installed opener and target commands use its persisted port (7532 by
default), require healthy release-profile responses, and never update, migrate,
or fall back to development.
Targets generated by the release app have distinct `stable-` filenames, so
development installation/removal cannot overwrite them. Updates and repairs
refresh managed commands from the selected database and refuse changed or unowned
command collisions. Generate target changes immediately from the Targets page
rather than waiting for a lifecycle operation.

## Raycast commands

Install development-prefixed aliases in Raycast's default Script Commands directory:

```sh
scripts/install-raycast.py
```

Pass `--directory PATH` to select another directory. The installer links the five
Raycast commands rather than copying them, prefixes their filenames with `dev-`,
is safe to run again, recovers its broken managed aliases after a disposable
checkout is removed, and refuses to replace an existing file or unrelated link.
The aliases target whichever development state currently owns port 7523; use
`scripts/dev.py activate` from a checkout to change that state and repoint the
installed aliases to its scripts. They provide
exactly five user-facing commands:

- **Dev: Open Sayloom**
- **Dev: Send to Amp**
- **Dev: Send to iTerm**
- **Dev: Send to Supacode**
- **Dev: Send to VS Code**

Raycast owns global hotkeys; no hotkey values are committed. Assign the familiar hotkeys to these development-branded commands in Raycast settings. Send commands refuse empty, malformed, or unavailable outgoing state and never press Return. Amp, Supacode, and VS Code use a Sticky-Keys-safe synthetic paste and restore the prior text clipboard. iTerm inserts multiline text directly without using the clipboard.

The five Gate 1 command surfaces remain intact through the durable prompt core. Real-device Gate 2 verification adds prompt-history rendering, new-version activation, exact rollback to an earlier version, cleanup with the selected version, durable cleanup-toggle state, controlled backup/migrate/restart health, and one-time importer preview/confirm behavior.

## Privacy

Never commit credentials, API keys, dictated or prepared text, databases, logs, local `.env` files, or machine-specific paths. Use synthetic text in tests and documentation.
