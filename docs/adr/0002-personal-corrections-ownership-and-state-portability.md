# ADR-0002: Personal Corrections ownership and state portability

- **Status:** Accepted
- **Date:** 2026-10-01
- **Scope:** Local Personal Corrections ownership, authorization, development-state portability, deletion, and sequencing
- **Product authority:** [`PRODUCT.md`](../../PRODUCT.md)
- **Implementation specification:** [Personal Corrections implementation specification](../personal-corrections-implementation-spec.md)

## Sequencing amendment — 2026-11-02

Personal Corrections is preserved and deferred while ongoing suggestions,
prospective automatic activity history and accessible review are the selected
next delivery under the [product implementation plan](../product-implementation-plan.md).
The four phases below retain the dependency order within Personal Corrections;
they no longer mean that it is the next overall product delivery.

Ownership, explicit reviewed saving, state isolation and inheritance, and the
existing unresolved Personal Corrections backup-deletion policy are unchanged.
[ADR-0003](0003-prospective-activity-history-and-reuse-boundary.md) governs the
separate new activity-history policy; it grants no automatic correction reuse
or private-record import. This amendment establishes no delivery or acceptance.

## Inspection-first amendment — 2026-11-10

The owner-selected delivery now requires useful contextual influence from
explicitly reviewed/saved mappings in inspection-first assistance as well as the
retained Smart path, under [PRODUCT.md](../../PRODUCT.md#personal-corrections-and-research-boundary).
This supersedes the November 2 blanket next-delivery deferral and previous
Smart-only surface limitation. Findings may have no replacement; a trigger match
alone authorizes neither a replacement nor a mapping-derived warning.

Selected direction is not implementation activation. Technical contribution and
inspection-first acceptance adaptation remain unresolved. Saving consent,
independent states, portability, live-database deletion, backup policy and
Personal-Corrections-before-inheritance order remain unchanged.

## Prepared editing clarification — 2026-12-02

The owner-approved [Prepared workflow](../personal-corrections-implementation-spec.md#approved-prepared-editing-workflow)
replaces separate confirmation and Original-footer review with direct whole-passage
Prepared editing and optional integrated saving. Eligible manual corrections and
explicitly accepted suggestions default checked, but only **Save selected
corrections** persists them. Unresolved findings supply no confirmed Intended
wording; editing, accepting, leaving checked, copying and delivery save nothing.
The finalized owner walkthrough also approves whole frozen Original retention
with successful explicit saving, initially at most 100,000 Unicode code points,
whole or nothing. Observed/source provenance remains separate; inspection,
export and shared-evidence deletion cover Original, but automatic/provider reuse,
full Prepared retention and draft recovery are not authorized. Drafts stay volatile.

Whole selected Original replacement is intentionally unprompted; other discard
warnings default on and are switchable off without weakening passage/save
isolation. Preceding-first anchors with valid following fallback and adjustable
alternatives are provisional reusable-phrase representation, not edit location
or a proven permanent contextual-reuse requirement.

These decisions refine authorization timing and backup policy as stated below;
ownership, independent states and history/reuse boundaries remain intact. API,
comparison/lineage, cutover and backup mechanisms remain engineering gates in the
specification. No implementation or activation acceptance is established.

## Context

Sayloom needs live, user-controlled personalization for one local user before
there is a justified account, device-sync, or hosting boundary. The current
application also contains Evidence Collection runtime and participant-package
machinery built for a research direction that is no longer active. Those
surfaces are current implementation facts, not the target product direction.

Local development uses independently activated development states. Parallel
states must remain useful for debugging, so they cannot all point at one live
Personal Corrections database. At the same time, a newly created state should
not unexpectedly lose the user's approved Personal Corrections when an
eligible source state has been explicitly activated.

Development-state data currently lives under macOS Application Support. The
target neutral, cross-platform root is
`${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/`. Moving existing data
is a controlled administration operation; normal application startup must not
migrate schema or files.

## Decision

### Use Personal Corrections for live personalization

Personal Corrections serve live contextual personalization in inspection-first
assistance and Smart correction, never core Cleanup. Formal evaluation is
deferred. Renewed research or evaluation requires a new, explicitly approved
purpose and contract; ordinary Personal Corrections use does not authorize it.

The application uses the constant durable owner ID `local`. It has no account,
login, owner selector, or owner-management interface. Accounts remain deferred
until multi-user, device-sync, or hosting boundaries create a real need.

Sayloom saves a Personal Correction only after the user explicitly reviews and
approves an **Original → Intended** mapping. Saving authorizes that correction
for live use across later sessions. The authorization remains in force until
the correction is edited, disabled, or deleted. Ordinary editing, processing,
copying, delivery, dismissal, or inaction saves nothing.
Genuine management editing ends the prior mapping's authorization. The edited
Original → Intended mapping requires review and explicit save before reuse.
Passage-origin editing/replacement review does not suspend an active saved
correction: it remains active until its specifically confirmed replacement
successfully saves, atomically ending old authorization and establishing the
reviewed revision. Cancellation/failure leaves it unchanged. Preserve existing
disablement and concurrent management state; never infer the target from wording
or silently replace distinct meanings/restrictions.

**Complete-loop clarification, owner-confirmed 2026-10-11:** Original → Intended
names the reviewed before/intended relationship, not a requirement to edit the
Original field. Successful Smart repairs, Prepared edits, and valid bound
Original edits can enter separate save review. The confirmed design in
`PRODUCT.md` includes contextual replacement and anchored addition/removal
reuse. None of those entry paths saves implicitly. Beginning a management edit
suspends reuse; cancellation retains the old wording disabled. Explicitly
re-enabling an unchanged mapping restores its existing authorization; an edited
mapping requires reviewed save. This clarification changes no ownership,
state-portability, deletion/backup scope, or implementation sequence, and
establishes no runtime acceptance.

Product language says **save a Personal Correction**. It does not describe
this action as data collection.

API keys remain in protected shared configuration. They never enter a Personal
Corrections database or export. Keychain storage is deferred.

### Give each development state an independent snapshot

A future development state inherits a verified transactional snapshot of
Personal Corrections from the eligible source that was explicitly activated
for creation. Initialization verifies the inherited snapshot before activating
the new state.

If an eligible source exists and inheritance or verification fails,
initialization fails before activation. It must not silently create an empty
profile. If no eligible source exists, initialization succeeds with an empty
profile and reports that outcome explicitly.

Inheritance happens only at creation. There is no automatic post-creation
sync, and parallel states may diverge. Existing states are not backfilled.

Development-state data moves to
`${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/` through an explicit
migration command. Normal startup never performs this migration.

Deleting a Personal Correction in the UI affects only the current state. A
separate administration command may purge Personal Corrections across
registered states, but it must preview the affected registered states and
require confirmation before deletion. It does not search or mutate
unregistered state directories.

**Backup policy amendment, owner-confirmed 2026-12-02:** retain protected managed
backups with a 30-day default and configuration-file override, including retained
Original. This supersedes the omit/purge/retain decision left open earlier. Live
deletion removes in-scope live records; older backups may retain deleted wording
until expiry. Neither deletion flow removes user-created exports. Protection,
configuration scope, legacy deadlines, expiry enforcement while stopped and
deletion-safe restore remain design/verification prerequisites before activation.
Restore must not silently reactivate deleted corrections. No immediate erasure
from every copy or physical SQLite erasure is promised. Any further durable
deletion bookkeeping needs an explicit retention contract; no hidden text audit
copies. ADR-0003's separate history policy is not silently imported or weakened.

### Retire Evidence Collection before adding Personal Corrections

Evidence Collection is superseded product direction. A later implementation
phase was required to remove it from the Workspace and runtime APIs, including
arming and lease logic, participant-package tooling, and dedicated tests. That
retirement is complete. Historical documents and Git history remain intact and
grant no authority to resume collection or evaluation.

When this deferred capability is separately resumed, its internal dependencies
remain in this order:

1. migrate the development-state root explicitly;
2. retire Evidence Collection runtime and tooling;
3. implement Personal Corrections; and
4. add verified new-state inheritance.

## Consequences

- The local product gets useful personalization without premature identity
  infrastructure or a research-evidence dependency.
- Explicit review and approval provide a clear durable authorization boundary.
- Development states remain isolated and can diverge intentionally after
  creation.
- State creation becomes fail-closed when promised inheritance cannot be
  verified.
- Current states receive no automatic correction backfill.
- UI deletion cannot imply deletion from other states; the cross-state purge
  boundary is explicit and administrative.
- Live-database deletion does not establish deletion from managed backups or
  user-created exports; complete durable deletion remains an unresolved claim.
- Evidence Collection code and operational paths are retired; historical
  records remain for provenance only.

## Alternatives considered

### One shared live Personal Corrections database

Rejected because parallel debugging states must remain independently mutable.
A shared database would couple tests and experiments across states and make
state-local deletion or rollback misleading.

### Automatically synchronize states

Rejected because post-creation synchronization would erase the isolation and
intentional divergence needed for debugging.

### Create an empty profile when inheritance fails

Rejected because silent loss of approved Personal Corrections would make a
newly activated state appear valid while changing personalized behavior.

### Add accounts now

Rejected because one local owner is sufficient and no current multi-user,
device-sync, or hosting boundary justifies account and login complexity.

## Implementation status

This ADR defines the accepted target contract and sequence. It does not claim
that the state-root migration, Evidence Collection retirement, Personal
Corrections, cross-state purge, or new-state inheritance is implemented. It
does not authorize migration, deletion, runtime operation, issue mutation, or
external changes.
