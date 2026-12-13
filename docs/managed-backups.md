# Managed backup safety

Development and Stable controllers retain private database/configuration snapshots for
30 days by default. Live correction deletion excludes evidence from future exports;
older managed snapshots can still contain it until expiry. Supported restore applies
later committed deletions before publishing a database.

This contract covers controller-created managed copies. It does not authorize an
installation, activation, migration, restore, expiry run or inspection of private
holdings. #135 owns the deletion/export interface and management UI; #212 owns later
combined acceptance. Neither is complete merely because these mechanisms are present.

## Private storage and frozen deadlines

For a database basename, safety storage is its private sibling directory
`.managed-backups-<key>`, where `key` is the first 16 hexadecimal characters of the
SHA-256 of that basename. This is a path identifier, never a hash of wording.
Supported paths must have no symlink component and must belong to the OS user.
Safety directories are 0700 and safety files are 0600 from their first write.
Foreign ownership, broad safety-storage permissions and unexpected member paths
cause refusal. The database parent must be private when creating safety storage.

Each state has one `operation.lock` and one atomic, fsynced `safety.json`. The catalog
contains opaque snapshot/lineage IDs, original creation and frozen expiry UTC,
effective retention days, schema revision, journal checkpoint and relative member
paths with device/inode/size/digest identity. A member is `<snapshot UUID>.<index>`.
Catalog/journal metadata contains no correction wording, wording hashes or credential
values. Content belongs only in explicitly classified database/configuration members.

`LOCAL_TEXT_MANAGED_BACKUP_RETENTION_DAYS` accepts a positive base-10 integer string.
Absent means `30`; empty, zero, negative, fractional, nonnumeric or UTC-overflow values
refuse before service stop or recovery capture. Development reads its shared private
environment file, then the selected state's `environment` override. Stable reads its
persisted private JSON or literal-compatible configuration, keeping string values.
Inherited environment variables cannot override these private files. This is controller
configuration, with no settings UI or unlimited-retention sentinel.

Expiry is original creation plus the chosen UTC days. Changing configuration affects
new captures only. A renamed/copied unregistered file is not a new usable snapshot;
restore/rehearsal staging inherits the source deadline. Restore does not refresh the
source snapshot. A genuinely new before-restore capture receives its own deadline.
The clock must not precede the catalog's last observed UTC; rollback blocks mutations
until reviewed reconciliation, rather than extending validity.

Database capture uses SQLite backup, integrity/schema verification and durable catalog
publication. A durable `creating` intent precedes content. Rehearsals hold the same state
lock, use private catalogued staging and never become restorable snapshots. Success and
ordinary failure remove them and SQLite sidecars. A killed controller leaves exact
catalogued members for maintenance to remove at its next opportunity, even before the
source deadline. Removal failure remains a failure, never successful expiry.

## Activation enrolls one development state

The per-user maintenance root is
`~/.local/share/local-text/managed-backup-maintenance/`. It contains private
`registry.json`, `registry.lock` and pinned `maintenance.py`, `managed_backups.py` and
`correction_deletion.py`. Registration records only explicitly selected absolute
database/safety paths and lineage IDs. Maintenance never scans other directories,
starts Sayloom, migrates, seeds, calls providers or removes worktrees.

The agent is `local.local-text.managed-backup-maintenance`; its private plist lives in
`~/Library/LaunchAgents/`. It uses `RunAtLoad` and `StartInterval=3600`, so it runs hourly
while the user is logged in and the Mac is awake, with next-opportunity catch-up after
sleep/logout. A powered-off Mac cannot remove files. Restores refuse at the deadline
regardless of scheduler downtime. The removal target is one interval plus the current
lock holder, not an always-on system-service or physical-erasure guarantee.

After separate operational approval, run these from the reviewed checkout using the
supported host Python/environment. Substitute the one explicitly approved database:

```sh
uv run python scripts/managed-backup-maintenance.py register --database "/absolute/selected.sqlite3"
uv run python scripts/managed-backup-maintenance.py install-agent
```

Registration creates the private safety journal/registry; it does not establish a
successful maintenance status. Installing bootstraps the agent and can immediately
run maintenance. It refuses an existing plist; replacement of a pinned installation
requires separate reviewed operational handling, not overwriting it from another
checkout. Registration outside the development activation workflow still requires
approval for the selected state.

For development, `scripts/dev.py activate` creates or reuses this checkout's state,
enrolls exactly its database and runs selected-state maintenance immediately before
database preparation and the Raycast handover. No manual registration command or
hourly wait is needed. New managed backups use the existing 30-day default or
configured override; enrollment does not reset existing snapshot deadlines or adopt
unknown legacy copies. Plain `init`/`initialize` only prepares the database.

Confirmed development-state removal also retires that state's exact maintenance
registration after deleting its data, under the shared registry lock. A busy registry
refuses removal before service or data changes. Other registrations and the shared
hourly task remain installed; a later `activate` enrolls the recreated state afresh.

First-time installation requires an interactive confirmation explaining the hourly
task and backup expiry. Installation can immediately run maintenance for all already
registered states. Declining or running noninteractively leaves activation unchanged.
Existing installations must pass the loaded-agent checks and advertise selected-state
maintenance support through the pinned controller's read-only `capabilities` command.
Older, partial or unhealthy installations require explicit repair or upgrade; activation
never overwrites them. Preparation failure preserves a different active instance's
service, port and aliases, but may leave selected-state preparation for retry.

The installed controller can then run maintenance explicitly, using the host Python
recorded in the agent's `ProgramArguments`:

```sh
/absolute/host/python "$HOME/.local/share/local-text/managed-backup-maintenance/maintenance.py" run
```

An explicit run without `--database` covers **every registered state**, not just the
most recently added one. `run --database "/absolute/selected.sqlite3"` requires an
exact registration and maintains only that state; activation uses this form. Review
the selected scope before authorizing manual runs. Maintenance can remove expired snapshots,
interrupted staging and sidecars, and compact text-free journal metadata. Do not use
`run` as a harmless status command. These examples are procedures, not permission to
execute them against operating data.

Each safety root gets a text-free `maintenance-status.json` with lineage, observation
UTC and success/failure. Successful output reports state/removal counts and failed
state IDs; failures return nonzero without private text. Readiness requires exact
registration/lineage, resolved intents, no overdue or incomplete managed content,
success observed within 3,600 seconds, private pinned files, the hourly plist and a
matching loaded-agent argument probe. An absent directory can report `managed safety
storage unavailable`; registration alone cannot clear all readiness gates. A busy
lock or failed unlink remains a failed gate until a later successful run.

## Restore never restores the deletion journal

Capture, deletion, rehearsal, restore and maintenance use the same state lock before
any SQLite writer reservation. Deletion first fsyncs a text-free intent. #135's real
owner-scoped cascade deletes the evidence graph and records the operation marker in
the same SQLite transaction; external finalization follows. Finalization failure is
an uncertain result, not proof of rollback. Pending intents require reconciliation
against authoritative live commit markers and block unsupported restore.

The journal retains removed UUIDs until every relevant older managed snapshot is
successfully removed. Failed expiry delays compaction. It retains a content-free
lineage/generation floor for the state's lifetime and an oldest supported checkpoint;
pruned history cannot masquerade as complete coverage. State retirement and transfer
require separate approval.

Development's explicit `scripts/dev.py restore --backup PATH --yes` and Stable's
confirmed `--recovery previous --restore-backup` use the guarded restore path. They
can discard newer data. The controller stops its owned service and preserves current
content first; damaged database/sidecar preservation is catalogued but is not advertised
as a usable SQLite backup. Missing/corrupt/foreign-lineage/unresolved/pruned safety data,
unregistered or expired snapshots, failed identity/integrity checks and incompatible
schemas refuse. Older schemas require separately implemented supported staging migration;
the current guarded restore does not silently migrate them.

Staging applies #135's real deletion cascade, preserves unrelated entries, advances the
authorization generation above both restored generation and the external floor, and
checks schema, integrity and foreign keys before atomic replacement. The external journal
is never taken from the snapshot. The next application instance is fresh. A durable
`restore-intent.json` guards interrupted publication; only stopped-app controller
reconciliation may resolve it. Maintenance does not mutate a possibly running database.
Older controllers without managed-backup protocol support are ineligible rollback targets.
Normal startup still never migrates or seeds.

## Expiry does not remove entire recovery bundles or original states

Stable stores source archives/bundles, copied runtime/controller/manifest/command/service
metadata and `recovery.json` in its private runtime `backups/` directories. Database and
configuration copies are catalogued members in the selected state's safety root; the
recovery record points to them. Expiry removes those classified content members, not
the mixed directory or historical source. Recovery verifies referenced members first:
expired or missing content makes the older recovery plan incomplete and refuses it.
Retained source/environment artifacts have no automatic pruning policy.

Clean installation prepares a fresh sibling database and persists
`clean-install-preparation.json`. If readiness fails, the original installation and
any interrupted transaction remain unchanged. Explicitly register that exact fresh
database, establish successful maintenance, then resume with the same reviewed
launcher/bootstrap and `--clean-install --confirm-clean-install`. Retry reuses the
prepared database; original-installation/transaction or candidate-checkout drift refuses.

The original database is a **separate retained state**, not an expiring backup. Its
identity is enumerated by the clean-install preview, preparation's `previous` record
and, after completion, `last-update.json`'s `previous` installation and retained
recovery metadata. Preserve those references. Register an original state separately
if its managed copies need maintenance; registering the fresh state does not purge,
retire, migrate or grant access to the original. User exports, unregistered directories,
cleanup holdings, filesystem snapshots and external copies remain separate scopes.

## Unknown legacy holdings stay preserved and unrestorable

The new controllers do not adopt existing backups by filename discovery or mtime.
They refuse unknown/unmanifested paths, unknown lineage and incompatible schema.
Under separate read-only inventory authorization, record only selected holding paths,
ownership/type/permissions, trustworthy original creation evidence and affected recovery
references. Preserve source archives and separate cleanup holdings. Do not scan arbitrary
directories or inspect content merely to complete this inventory.

Where original creation is trustworthy, reconciliation must freeze its original-based
deadline. Unknown-date holdings remain preserved and unrestorable pending explicit
reviewed adoption with a stated deadline or retirement. Never silently assign another
30 days, clear a missing journal, edit catalog identity/deadlines or register a copied
old database as a fresh state to bypass refusal. Automated legacy adoption/retirement
and clock/lineage repair are not exposed by the current maintenance CLI; use a separately
reviewed reconciliation plan rather than inventing a command.

## Verification and limits

`tests/test_managed_backups.py` exercises deadlines, failures, real interrupted-process
staging/sidecar cleanup, maintenance and real API deletion followed by readable/damaged
database restore. Controller coverage lives in `tests/test_admin.py` and
`tests/test_stable.py`, including copied-controller packaging and clean-install resume.
Use synthetic roots, injected time and fake service boundaries. See
[publication verification](verification.md) for affected-check and real-service evidence
boundaries. Source tests do not establish installed acceptance, ordinary-use permission,
secure physical erasure or correction effectiveness.
