# Personal Corrections execution guide

- **Status:** Bounded Prepared delivery and #134/#135/#234/#212 engineering closeouts are recorded; selected UI reconciliation precedes #235 browser Copy-to-History; broader #188 and applicable installed/activation residuals remain
- **Active phase:** No broader phase activated by this guide; bounded deliveries do not complete phase 3
- **Initial user:** One implicit private local user
- **Last reconciled:** 2026-12-15, through bounded engineering closeouts and the confirmed backlog sequence; no ticket-publication, implementation or activation authority
- **Product authority:** [`PRODUCT.md`](../PRODUCT.md)
- **Architecture decision:** [ADR-0002](adr/0002-personal-corrections-ownership-and-state-portability.md)
- **Domain vocabulary:** [`GLOSSARY.md`](../GLOSSARY.md)

## Purpose

For the selected Personal Corrections contribution and retained broader capability,
this guide answers:

1. What correction work is active now?
2. What must be delivered next?
3. What proves that delivery is complete?
4. Which prompt should start the next focused piece of work?

The selected next delivery is inspection-first assistance with useful contextual
influence from explicitly saved Personal Corrections, alongside prospective
private activity history and accessible review under the
[product implementation plan](product-implementation-plan.md). The bounded
[technical contract](personal-corrections-implementation-spec.md#approved-bounded-inspection-first-contract)
and the [provider-free Original review/save technical design](personal-corrections-implementation-spec.md#approved-provider-free-original-reviewsave-technical-design)
record the earlier owner-approved design checkpoint. The Prepared amendment below
supersedes its entry path and records bounded merged delivery. The earlier design
settles the first increment's representation, source-specific APIs, capture events and migration
direction, not broader reuse or management/export design. Personal Corrections
backup policy and saved-correction/history activation sequencing remain separate
work. Ordinary use requires no effectiveness assessment.
The historical umbrella and child graph are not automatically
resumed. Audit residual continuity WIP only for necessary protections, not
wholesale integration.

If Personal Corrections is separately resumed, its dependency order remains
state-root migration, Evidence Collection retirement, Personal Corrections,
then new-state inheritance. Hosted work, research and broad efficacy claims
remain deferred. Existing explicit save, ownership and backup boundaries do not
change when the separate application history policy changes.

`PRODUCT.md` remains product authority. This guide controls dependency order
within its retained capability; it activates no phase. Formal evaluation is deferred. Renewing it
requires a new approved evaluation purpose and contract; an older research
document or open issue does not authorize resumption.

### Selected backlog sequence — 2026-12-15

The owner selected preserved cleanup-feedback/Personal Corrections navigation
reconciliation first, followed by the complete browser Copy-to-History vertical
slice under [#235](https://github.com/dmclark/sayloom/issues/235); the third slot is
empty. These reuse existing proposed tickets 1 and 2, still unpublished and
unapproved. The first ticket's expanded scope includes the compact stable flag
area, empty-template removal, failure disclosure, existing protected Retry and
the approved navigation split. Preserve the WIP; exact transfer/reconciliation
and affected verification are future work, not delivered main behavior.

The history follow-on includes explicit separate-store preparation, visible
History inspection, pause/private controls, truthful immutable action records,
bounded in-memory retries and honest recording failures. It is not storage
plumbing. Ordinary recording activation remains disabled pending #235's separate
safety/lifecycle/operational gates. This bounded outgoing-history contract does
not complete broader [#188](https://github.com/dmclark/sayloom/issues/188) and
ADR-0003 activity history or authorize historical import/reuse.

Reassess #97/#156 after UI reconciliation for demonstrated residual gaps only;
#128 needs provenance-placement triage and #147 a startup-input gap audit.
#188 retains residual management/reuse/history obligations, API-cost uncertainty,
exact installed Stable parity and applicable operational/activation readiness.
#172 remains closed under the accepted OpenAI Direct/30-second request-cap
decision; no provider/timing reconciliation or efficacy assessment is revived.

The obsolete programmes in #9/#46/#131 and their retired child contracts are
historical, not deferred execution plans. Retirement does not pass their
checklists. Compatible safeguards remain in PRODUCT and current specifications.
#137/#141/#157/#166/#191/#230/#231 remain deferred capabilities; reconcile
#157/#191 overlap before either resumes. Administrative closeouts do not block
the selected engineering sequence. Project Focus owns selection, Roadmap groups
by Product area, and each issue's current summary owns its residual scope.
Selection grants no ticket-publication, implementation, operations or delivery
authority.

## Live implementation surface

Use this map to enter the running product without treating product history as
runtime ownership. It is a navigation aid, not a second specification; follow
the linked current contract for behavior and acceptance criteria.

| Boundary | Live owner paths | Current responsibility |
| --- | --- | --- |
| Schema and migrations | [`migrations/env.py`](../migrations/env.py), [`migrations/versions/`](../migrations/versions/), [`src/local_text/models.py`](../src/local_text/models.py), [`src/local_text/database.py`](../src/local_text/database.py) | Alembic revision chain and SQLAlchemy table definitions; `ApplicationDatabase` reports schema readiness and never migrates during normal startup. Revisions 0004–0005 introduce the foundation/approval tables; [`0006_confirmed_correction_batches.py`](../migrations/versions/0006_confirmed_correction_batches.py) adds confirmed batches, [`0007_personal_corrections_v2.py`](../migrations/versions/0007_personal_corrections_v2.py) adds independent mappings/v2 approvals with pre-0007 content refusal, and [`0008_personal_corrections_v3.py`](../migrations/versions/0008_personal_corrections_v3.py) adds whole Original and bounded v3 history without converting populated v2. |
| Persistence and domain logic | [`src/local_text/personal_corrections.py`](../src/local_text/personal_corrections.py), [`src/local_text/prompt_store.py`](../src/local_text/prompt_store.py), [`src/local_text/cleanup.py`](../src/local_text/cleanup.py), [`src/local_text/prompts.py`](../src/local_text/prompts.py), [`src/local_text/state.py`](../src/local_text/state.py), [`src/local_text/target_store.py`](../src/local_text/target_store.py), and [`src/local_text/target_adapter.py`](../src/local_text/target_adapter.py) | Transactional stores and typed domain contracts for the local Personal Corrections profile and approval episode, prompt/default state, cleanup and Smart processing, outgoing state, and target lifecycle. |
| Prepared evidence and approvals | [`src/local_text/correction_evidence.py`](../src/local_text/correction_evidence.py), [`src/local_text/correction_alignment.py`](../src/local_text/correction_alignment.py), [`src/local_text/prepared_corrections.py`](../src/local_text/prepared_corrections.py), and [`src/local_text/personal_corrections.py`](../src/local_text/personal_corrections.py) | Bounded comparison/location validation, v3 atomic approvals with whole Original and named replacements, historical receipts and read-only recent/detail approval recovery. Evidence validates mechanical consistency, not speech or intent; exact committed v2 retries reconcile read-only without new v2 writes. |
| API and application composition | [`src/local_text/app.py`](../src/local_text/app.py) | FastAPI application, lifespan and provider wiring, privacy-safe API errors, static-file mount, and HTTP routes. Personal Corrections routes select the implicit `local` owner in the application/store boundary; callers do not submit profile rows or an owner. |
| Browser UI | [`src/local_text/static/index.html`](../src/local_text/static/index.html), [`src/local_text/static/app.js`](../src/local_text/static/app.js), [`src/local_text/static/prepared-editor.js`](../src/local_text/static/prepared-editor.js), and [`src/local_text/static/app.css`](../src/local_text/static/app.css) | Workspace and Settings markup, directly editable Prepared as Outgoing, integrated optional saving and uncertain-save recovery. `prepared-editor.js` owns volatile edit/occurrence evidence and undo/redo; `app.js` owns interaction, invalidation and API calls. Drafts and pending payloads remain memory-only. |
| Configuration and operations | [`src/local_text/config.py`](../src/local_text/config.py), [`src/local_text/admin.py`](../src/local_text/admin.py), [`scripts/dev.py`](../scripts/dev.py), [`scripts/development_state.py`](../scripts/development_state.py), [`scripts/run-development.py`](../scripts/run-development.py), [`launchd/local.local-text.development.plist.template`](../launchd/local.local-text.development.plist.template), and [`raycast/`](../raycast/) | Profile and environment validation, explicit schema/seed administration, checkout-scoped development-state lifecycle and controlled restart, launchd service template, and generated local Raycast delivery commands. Normal application startup does not migrate or seed. |
| Focused tests | [`tests/test_personal_corrections.py`](../tests/test_personal_corrections.py), [`tests/test_personal_correction_approval.py`](../tests/test_personal_correction_approval.py), [`tests/test_personal_corrections_v2_approval.py`](../tests/test_personal_corrections_v2_approval.py), [`tests/test_correction_evidence.py`](../tests/test_correction_evidence.py), [`tests/test_prepared_corrections.py`](../tests/test_prepared_corrections.py), [`tests/test_prepared_editor.py`](../tests/test_prepared_editor.py), [`tests/test_app.py`](../tests/test_app.py), [`tests/test_preparation_default_migration.py`](../tests/test_preparation_default_migration.py), and [`tests/conftest.py`](../tests/conftest.py) | Synthetic schema, store, API, approval/cutover, evidence and volatile-editor coverage, plus migration regression coverage and isolated fixtures. These tests do not by themselves establish #212 acceptance or operational readiness. |

### Historical and provenance boundary

The paths above are live runtime or focused-test surfaces. They are distinct
from [`docs/archive/`](archive/), which preserves superseded plans, benchmark
protocols, and research records, and from the retained
[Evidence Collection contract](intended-meaning-evidence-collection-contract.md).
Those documents—and relevant Git history—must be preserved when a task needs
provenance, but must not be read as active functionality or authority to restore
Evidence Collection, participant packages, collection, or evaluation. Consult
the [documentation map](README.md) for each document's lifecycle; retain
historical references rather than deleting or implementing them unless a new
approved current contract explicitly changes that boundary.

**Scope notice — 2026-11-10:** The following Smart flywheel describes retained
capability requirements and partial implementation, not an inspection-first
technical design. The selected contribution must support contextual findings
with optional alternatives; it need not first generate repaired Prepared.

## Current position

Sayloom can generate and directly edit Prepared, inspect findings, explicitly save
selected corrections with whole Original, and inspect committed approvals for
uncertain-save recovery. These bounded deliveries do not yet
complete the confirmed Personal Corrections flywheel or state-portability
contract.

The diagram below retains the earlier Smart/confirmation sequence as provenance;
the Prepared amendment governs the delivered interaction.

```text
Smart repairs wording / user corrects a missed repair
        │
        ▼
Separate review from Smart repair, Prepared edit, or bound Original edit
        │
        ▼
Review selected before → intended mappings and applicability restrictions
        │
        ▼
Explicitly save selected Personal Corrections atomically
        │
        ▼
Exact trigger match supplies candidates for contextual Smart reuse / abstention
        │
        ▼
Manage corrections, inspect minimized history, and download private export
```

The state-root migration and Evidence Collection retirement are complete.
Collection UI, APIs, arming, leases, receipts, delivery gates,
participant-package implementation, administration, configuration, and
dedicated tests are absent. Historical documents remain for provenance only.
The partial Personal Corrections foundation does not make the newly confirmed
sequence complete.

The local profile foundation and bound missed-repair review are recorded
delivered. The [merged Prepared-confirmation delivery](https://github.com/dmclark/sayloom/pull/167)
adds exact confirmation and optional atomic selected-replacement saving. It
does not complete [ordered mixed mappings](https://github.com/dmclark/sayloom/issues/150)
or contextual reuse. The [complete-loop design](https://github.com/dmclark/sayloom/issues/163)
is owner-agreed in [this design session](https://ampcode.com/threads/T-01a12c59-2533-768a-810a-3458f41436b1).
Its resolution record owns document-delivery links and closure status. Neither design
agreement nor bounded delivery establishes runtime or complete-loop acceptance.

The dependable-preparation evidence gate is agreed, but actual acceptance
remains unverified. Do not advance implementation from this guide's older issue
table or prompts. Live issues own actionable state. This reconciliation selects
no build tickets, authorizes no operations, and retains Personal Corrections
before new-state inheritance. Evidence Collection must not be reintroduced.

## Prepared workflow amendment — 2026-12-02

The owner-approved [Prepared workflow](personal-corrections-implementation-spec.md#approved-prepared-editing-workflow)
supersedes this guide's earlier selection-first entry, separate confirmation,
outgoing selector and unchecked defaults, including retained build prompts and
acceptance references. Editing Prepared for immediate use is primary; optional
saving is integrated into Inspection. Start with current Prepared or the whole
Original, never a selected fragment. Eligible manual corrections and explicitly
accepted suggestions default checked; only **Save selected corrections** saves.
Unresolved findings cannot be saved as confirmed Intended wording. Unchecking
does not undo Prepared; copying and delivery remain explicit.

The bounded replacement implementation is merged through
[#209 / PR #225](https://github.com/dmclark/sayloom/pull/225),
[#224 / PR #226](https://github.com/dmclark/sayloom/pull/226),
[#211 / PR #227](https://github.com/dmclark/sayloom/pull/227), and
[#210 / PR #229](https://github.com/dmclark/sayloom/pull/229).
Later [#212 completion](https://github.com/dmclark/sayloom/issues/212#issuecomment-7708986258) and merged PR #237 record bounded combined engineering acceptance with stated limitations. This establishes neither installed acceptance nor #188 history/activation completion and authorizes no activation.
#209 retains backend validation, #210 owns browser reconciliation,
#211 retains read-only approval recovery and #212 verifies affected behavior.
#224 owns the new backend Original/provenance/named-replacement contract and
API/receipt/migration cutover gates. #210/#211 depend on that shared contract;
#212 combined engineering acceptance followed those deliveries. Closed #135/PR #233 records bounded inspection/deletion/privacy delivery; browser Download remains deferred as permitted. Closed #134/PR #232 records backup protection/expiry/restore mechanisms. Applicable installed configuration and operational evidence remain separate; #188 retains broader saved-correction/history activation sequencing and #235 its distinct history safety contract.

The finalized owner policies supersede conflicting older clauses and prompts in
this guide: manually designate ambiguous recognition repairs in optional details;
unknown/style-only changes are not save candidates. Generated repairs are distinct
and initially unchecked. Whole selected Original replacement is unprompted and
creates a fresh passage even for identical wording; other edit-discard warnings
default on and are switchable off in the delivered #210 interaction. No warning setting weakens
immutable pending saves or stale-result isolation. Outgoing includes deliberately
empty Prepared. Drafts/pending payloads remain in memory; persistent draft recovery
is deferred and crash/completed reload can lose unsaved work.

Passage-origin replacement leaves an active saved correction active until its
specifically confirmed replacement successfully saves; genuine management editing
still suspends immediately and cancellation leaves old wording disabled. Exact
whole Original, initially at most 100,000 code points, commits atomically with the
selected mappings or nothing does; no automatic/provider reuse permission follows.
Provisional preceding-first anchors have valid following fallback and adjustable
alternatives; they serve nonempty reusable phrase representation, not edit location.
Protected managed backups use a configurable 30-day default; live deletion can
leave wording in backups until expiry and never removes user exports. Mechanisms
and deletion-safe restore remain gated, not runtime configuration delivered here.

The selected [Prepared engineering contracts](personal-corrections-implementation-spec.md#prepared-engineering-contracts)
define bounded comparison/evidence and lineage (#209/#210/#224), v3 API/
database/receipts and pending-v2 cutover (#224). The linked deliveries implement
these bounded contracts; #212 later records bounded combined engineering acceptance with its stated limitations.
Merged implementation is not performance acceptance or operational authorization.
Use per-episode Original, exact historical retry, no new v2 writes after cutover
and read-only reconciliation of exact committed v2 retries. Preserve populated v2;
the older pre-0007 content refusal does not permit clearing it. Warning mechanism
and production desktop accessibility belong to #210 and the bounded #212 repair. #134/#135 engineering closure is recorded; before activation establish applicable installed configuration/operational evidence and obtain separate operational authority. Any new product/privacy policy needs owner approval.
Preserve explicit-save, binding, ownership, history and operational boundaries.
Historical deliveries remain evidence for their original scope only.

## Current contract

Apply the Prepared amendment above to entry, editing and selection defaults.
The Original-first interaction described next is retained earlier design;
its bounded saving/reuse and management safeguards remain current.

The saving, ownership and management controls below also govern inspection-first
reuse. The owner-approved entry starts from selected current Original wording,
freezes that Observed snapshot and opens separate Personal Correction review,
even without a finding or current Prepared. The owner supplies Intended wording,
or explicitly adopts and may edit an offered alternative. Review identifies the
source and shows the individual operation, reusable phrase pair, applicability
restriction and optional bounded sentences; selections start unchecked. Only a
separate Save selected authorizes reuse. Saving need not apply wording; ordinary
editing, inspection, application and dismissal save nothing. A finding alone
supplies no Intended wording. The
[approved bounded contract](personal-corrections-implementation-spec.md#approved-bounded-inspection-first-contract)
settles Original/selection binding, manual provenance, atomic/idempotent saving,
distinct restriction identity, in-flight commit reconciliation and invalidation
of outstanding mapping-bearing results after management changes. The
[approved first-increment technical design](personal-corrections-implementation-spec.md#approved-provider-free-original-reviewsave-technical-design)
now specifies manual review/save representation, v2 Original/Prepared bindings,
immutable approvals, capture events and the forward-migration boundary. Broader
technical design remains separate; no replacement build work is authorized here.
The December 2 amendment replaces Prepared-confirmation review, not its
save-authorization or source-validity safeguards.

The retained broader minimum integrates server-selected saved evidence in the
existing Smart request, never Conservative/Cleanup, with no extra request stream or model pass.
It includes anchored additions/removals, contextual abstention and the complete
management/privacy lifecycle. The earlier provider-free Original-selected
review/save design is superseded in entry/interaction by the Prepared amendment;
delivered read-only reconciliation remains a bounded
engineering increment, not complete contextual or management/privacy delivery
or authority for real-data activation. The Prepared amendment's v3/cutover rules
govern delivered approvals over earlier v2/manual design and generated-result
capture references below. Those references and historical execution prompts do not activate a phase.
The historical umbrella and child graph remain inactive. Backup mechanisms under
the selected configurable 30-day protected-retention policy remain gated; the
applicability of any warned interim history route remains an explicit owner choice.

### Ownership and activation

- The constant durable owner ID `local` owns all Personal Corrections data.
- There is no account, login, owner selector, or owner-management UI.
- Accounts are deferred until multi-user, device-sync, or hosting boundaries
  create a real isolation requirement.
- A newly reviewed and saved entry is enabled by default.
- Saving authorizes that correction across later sessions until it is edited,
  disabled, or deleted.
- Genuine management editing ends the prior mapping's authorization. Passage-origin
  edits leave it active until successful specifically confirmed replacement save;
  failure/cancellation does not suspend it or re-enable disabled state.
- Beginning a management edit suspends reuse; cancellation retains the old
  wording disabled. Explicit re-enable of an unchanged correction restores its
  existing authorization. Management does not silently rewrite Prepared.
- Every entry remains inspectable, editable, disableable, and deletable.
- Deleting an entry also deletes its linked occurrence history from durable
  local storage and future exports.

### Capture and approval

- Ordinary editing, Copy, target delivery, and inaction save nothing and imply
  no approval.
- After Cleanup or Smart misses wording, the user edits Original and may choose
  **This is what I meant** for the exact pre-edit and post-edit revisions.
- A successful Smart repair can open a separate Personal Correction review
  without retyping. Judging it correct saves nothing.
- Correct Prepared starts only from current Prepared. Its optional save review
  compares frozen starting Prepared with confirmed wording, not unrelated
  generated changes. Original-seeded Prepared confirmation is deferred.
- Sayloom derives candidate additions, removals, and replacements. The user
  selects and may edit initially unchecked mappings to save. Additions/removals
  require explicitly reviewed short, nonempty anchored before → intended
  phrase pairs; without an anchor they remain unsaveable for reuse.
- The user explicitly reviews and approves Original → Intended before Sayloom
  can **save a Personal Correction**. The interface does not call this data
  collection.
- All three paths identify their before/after source and converge on one
  separate review. One Save selected atomically saves 1–20 selected mappings;
  saving, dismissal, and failure do not change confirmed Prepared or Outgoing.
- The save interaction visibly previews all durable private text and allows the
  user to edit or remove bounded context before approval.

### Active personal corrections

One user-visible **Personal corrections** area owns:

- approved before → intended phrase pairs for all three repair operations;
- individual changes and their reusable triggers;
- optional, approved applicability context;
- enabled state; and
- linked occurrence history.

Internally, curated entries form the Private correction profile. Explicit save
and linked occurrence history implement Correction memory. The product need not
expose those two internal names as separate management areas.

### Correction episodes

Each explicitly saved episode may retain:

- the bounded pre-edit observed sentence;
- the bounded post-edit intended sentence;
- the user-selected derived mappings;
- source and correction-version metadata, with no invented processing prompt
  for user-confirmed wording;
- timestamps; and
- content-minimized occurrence and runtime-use events.

The observed and intended sentences are first-class private discovery data.
They never include the surrounding document. Sayloom must pre-fill only the
containing sentence, display both versions before saving, and allow either to be
edited or removed.

The specification bounds each optional sentence to 500 Unicode code points.
Review permits independent editing/removal; storage enforces the limit.

### Runtime reuse

- Enabled, explicitly reviewed/saved Personal Corrections may inform
  inspection-first findings and optional suggestions as well as Smart correction.
  Useful influence across sessions is required; Cleanup remains independent.
- Request-time retrieval uses exact normalized trigger matching against
  Original, including approved anchored addition/removal phrases. Fuzzy and
  semantic matching remain deferred.
- Assistance receives only selected mappings and approved applicability context,
  never historical observed/intended sentences or occurrence history.
- A mapping is user-owned evidence, not an unconditional replacement command.
  Assistance judges applicability using the current draft, selected Writing domain,
  and approved restriction. Literal, contradictory, inappropriate, or unresolved
  ambiguous uses require abstention; correctly recognized intended wording
  remains unchanged. The red-cat/Raycast example is discussion evidence only.
- A trigger match alone justifies neither a replacement nor a mapping-derived
  warning. Context may support a finding without a replacement; independent
  qualified checker findings remain possible.
- Different meanings or restrictions remain separate. Equivalent mappings may
  be deduplicated; another mapping is never overwritten or broadened silently.
- Every resulting lexical change remains reviewable through the existing Smart
  repair contract.

Exact alias normalization beyond the initial bounded match is **Deferred**.
Broaden retrieval only in response to observed misses.

### State portability and deletion

- Development states use independent Personal Corrections snapshots rather
  than one shared live database.
- A future new state inherits one verified transactional snapshot from the
  eligible source explicitly activated for creation.
- If that source exists and inheritance fails, initialization fails before
  activation. If no source exists, initialization reports an empty profile.
- Creation does not backfill existing states or start automatic synchronization;
  parallel states may diverge.
- UI deletion affects only the current state. A separate administration command
  may purge registered states only after preview and confirmation.
- Both deletion paths cover live databases only. Protected managed backups have
  a configuration-file-overridable 30-day default and can retain deleted Original
  until expiry; user exports are not removed. Protection, expiry and deletion-safe
  restore must be designed/verified before activation, not described as immediate
  deletion from every copy.
- API keys remain in protected shared configuration and never enter a Personal
  Corrections database, snapshot, or export. Keychain is deferred.

### Occurrence history and claims

Equivalent repeated corrections update recurrence information rather than
creating duplicate profile entries. Content-minimized history distinguishes:

1. an approved trigger was observed;
2. its profile entry was supplied to Smart; and
3. Prepared produced the intended repair, including anchored addition/removal.

These events do not prove that the entry caused the result or that the result
was correct. Copy and delivery never count as approval. Optional **helped** or
**wrong** feedback is a later measurement deliverable.

### Export

The first useful release includes a documented, machine-readable private export
of Personal Corrections and their content-minimized occurrence history. The
management area offers Download private export without a retained server copy.
The export supports user control and private portability; it does not authorize
research or evaluation. Its exact format is defined in the implementation
specification; adapting its replacement-oriented representation to anchored
operations and distinct restrictions remains technical design work.

Saved corrections and episodes are live product state. They must never be
presented as evaluation evidence unless a new approved purpose and contract
explicitly qualifies them.

## Delivery map

No Personal Corrections phase is currently active. The table preserves internal
dependencies, not an instruction to resume implementation. If separately
resumed, advance a marker only after its exit gate and recorded evidence.

| Phase | Status | Deliverable | Exit gate |
| ---: | --- | --- | --- |
| 1 | Complete | Development-state root migration | An explicit, verified migration moves registered state data to `${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/`; normal startup never migrates. |
| 2a | Complete | Evidence Collection Workspace/runtime retirement | UI, APIs, session behavior, arming, leases, receipts, delivery gates, runtime exposure, and dedicated runtime tests are removed while ordinary preparation, Copy, and delivery remain. |
| 2b | Complete | Participant-package retirement | Issue #143 removed package creation, validation, administration, configuration, and dedicated package tests while preserving historical docs and Git. |
| 3 | Bounded #209/#224/#211/#210/#134/#135/#234/#212 deliveries recorded; broader residuals in #188 and applicable installed/history activation remain | Personal Corrections | The Prepared amendment and later #134/#135/#234/#212 closeouts record bounded saving, privacy/backup, contextual retrieval and combined acceptance, with their stated limits. #188 retains broader management/export/reuse/history and applicable installed/activation obligations; #235 owns its outgoing-history slice. The earlier Cleanup/Smart programme is historical, not a reason to restore modes. Preserve anchored mappings, durable `local` ownership, explicit persistence, Prepared/CART and late-result protections. Further work and operational activation need separate authorization. |
| 4 | Blocked by phase 3 | New-state inheritance | A new state inherits and verifies a transactional snapshot from the explicitly activated eligible source; failures prevent activation, no-source creation reports empty, and existing states remain untouched. |

### Existing partial implementation evidence

- Reconciled issue: [#12](https://github.com/dmclark/sayloom/issues/12).
- Alembic revision `0004_personal_corrections_foundation` creates the empty
  owner-scoped profile, entry, and alias foundation without a profile row or
  seed write; synthetic tests cover predecessor preservation, storage checks,
  foreign-key ownership, downgrade, and re-upgrade.
- Store and API tests cover explicit first enablement, local-owner filtering,
  normalized uniqueness, ambiguous alias disclosure, create/read/edit,
  global and per-entry disablement, and stale revision conflicts.
- Isolated synthetic browser checks cover disabled/empty and populated states,
  ambiguity, edit and disable behavior, and representative desktop and narrow
  layouts. Normal startup against the predecessor schema remains non-mutating
  and reports `setup_required`.
- [#109](https://github.com/dmclark/sayloom/issues/109) binds one frozen
  pre-edit Original to its latest settled post-edit revision, derives ordered
  lexical candidates and bounded editable sentence evidence, invalidates stale
  reviews, and writes nothing. Focused API and browser checks cover asymmetric
  additions, removals, replacements, prompt-version changes, desktop and narrow
  layouts, and the 500-code-point review boundary.

This evidence describes current partial implementation only. It does not
satisfy phase 3 or justify skipping phases 1 and 2.

## Earlier ticket dispositions — not live status

This table preserves the earlier planning checkpoint, not current issue status
or authority to choose the next build. In particular, its “Next” marker and
deferred model-proposed-repair path predate bounded Prepared delivery and the
agreed complete-loop design. Successful Smart-repair saving is now a target
requirement; separate outcome feedback remains deferred. Recheck live issues
before any separately authorized implementation or tracker reconciliation.

| Issue | Earlier recorded disposition |
| --- | --- |
| [#131](https://github.com/dmclark/sayloom/issues/131) | **In progress:** phase 3 umbrella; close only after the first usefulness demonstration. |
| [#109](https://github.com/dmclark/sayloom/issues/109) | **Complete:** bound missed-repair review and bounded observed/intended sentence evidence are delivered without approval writes. |
| [#12](https://github.com/dmclark/sayloom/issues/12) | **Complete:** durable owner `local`, Personal Corrections management, and the runtime profile boundary are delivered. |
| [#13](https://github.com/dmclark/sayloom/issues/13) | **Next:** explicitly approve and atomically save selected user-supplied mappings as one bounded Personal Correction episode. |
| [#45](https://github.com/dmclark/sayloom/issues/45) | Retain as later positive confirmation of model-proposed repairs. It does not block the personal flywheel. |
| [#9](https://github.com/dmclark/sayloom/issues/9) | Keep as broader Smart and personalization history; do not use its superseded fixed-arm sequence as the current path. |
| [#46](https://github.com/dmclark/sayloom/issues/46) | Keep open but defer the automatic-strategy evaluation path until a later explicit decision. |
| [#60](https://github.com/dmclark/sayloom/issues/60), [#112](https://github.com/dmclark/sayloom/issues/112), [#116](https://github.com/dmclark/sayloom/issues/116), [#117](https://github.com/dmclark/sayloom/issues/117) and their downstream evaluation work | Preserve but defer. Participant-package preparation, Cleanup qualification, and broad evaluation do not block single-user usefulness. |

## First usefulness gate

### Ordinary-use boundary

**Owner decision, 2026-11-12:** The owner approved the save-entry direction above
and will use inspection-first assistance normally and see how it goes. A separate
effectiveness assessment is not required or planned. There is no required
manual/assisted or mappings-off/on comparison, frozen effectiveness scenario set,
repetition count, two-later-draft exercise, effort report, usefulness evidence
package or effectiveness sign-off. Do not recreate that assessment under another
name. Useful contextual reuse, fewer repeated repairs and less total effort
remain goals; the owner has no mandatory measurement or reporting task.

Decision source: [the owner approval and ordinary-use amendment](https://ampcode.com/threads/T-01a1c76b-f66b-7621-98d1-015918efde77),
continuing [#192](https://github.com/dmclark/sayloom/issues/192).

Correctness, safety, privacy and operational checks remain required. Verify
explicit saving and authorization, contextual preservation/abstention, all anchored
repair types, management, cross-session persistence, Cleanup isolation,
Prepared/CART, stale/late-result and uninterrupted editing/copying protections,
and the selected prospective-history backup/restore/deletion contract. These are
engineering checks, not evidence of quantified effectiveness. Ordinary use grants
no new private-data access, research reuse or capture expansion.

The owner accepts OpenAI Direct as the provider route for ordinary use and is not
pursuing OpenRouter now; that [provider decision](product-implementation-plan.md#providerapplication-reconciliation-and-independent-gates)
closes [#172](https://github.com/dmclark/sayloom/issues/172). No old gate is
claimed passed and no replacement deadline is selected here. Do not reintroduce
the separate effectiveness assessment the owner declined. Implementation,
private-data use, spending and activation require their separate authorization.

### Retained Smart capability checklist

The following nine-step checklist and assessment retain their original Smart
scope as provenance; they are not prerequisites for ordinary inspection-first
use. #163 and #164 remain closed decisions, not completed runtime acceptance.
Their historical outputs, scenarios, measures, repetitions, prerequisites and
five-second ceiling remain recorded below, without execution authority.

1. Smart puts an inferred repair directly into Prepared, or the user supplies
   intended wording for a missed repair.
2. The appropriate bound entry path opens the separate correction review.
3. The user reviews Original → Intended, selects or edits the derived mapping,
   and explicitly saves a Personal Correction.
4. The mapping appears in Personal Corrections and can be edited, disabled, or
   deleted.
5. A later Original contains the approved trigger, including an anchored
   addition/removal phrase where applicable.
6. Retrieval supplies the enabled mapping to Smart.
7. Smart applies an appropriate repair directly in Prepared as a reviewable
   change, and abstains in contrasting inappropriate or ambiguous contexts.
8. The occurrence history distinguishes what was observed, supplied, and
   produced without claiming correctness or causation.
9. The private export contains the approved entry and linked content-minimized
   history, and no unrelated document text.

Formal accuracy statistics are not part of this gate.
All three repair types and management authorization boundaries are requirements;
one replacement-only demonstration does not establish complete-loop acceptance.

### Agreed single-user usefulness assessment

**Historical Smart assessment — not required for the selected inspection-first
delivery:** This is the single home of the original agreed assessment design,
retained unchanged in scope for provenance under the
[closed #164 resolution](https://github.com/dmclark/sayloom/issues/164#issuecomment-6113842273).
It is not an instruction to run an assessment. The owner's later
[ordinary-use decision](#ordinary-use-boundary) supersedes carrying it into
inspection-first delivery. The original requirements below are preserved, not
passed, waived retrospectively or authorized for execution.

**Execution prerequisites — not established:** both a working complete loop and
an owner-accepted [dependable-preparation evidence gate](https://github.com/dmclark/sayloom/issues/162#issuecomment-6112233798)
are required. Gate agreement, passing repository checks, and the bounded
Prepared-confirmation/replacement-saving delivery establish neither prerequisite
and do not complete ordered mixed mappings. The
[complete-loop resolution](https://github.com/dmclark/sayloom/issues/163#issuecomment-6113213278)
remains binding. Execution requires separate authorization.

#### Paired comparisons

Compare manual preparation without automatic correction with automatic help.
Also compare Smart without saved Personal Corrections with the same candidate
using explicitly saved corrections. Keep Original, Writing domain, settings,
and candidate version equivalent within each paired comparison. Allow direct
Prepared editing wherever available. Report whole-workflow savings separately
from incremental personalization benefit; do not attribute all Smart improvement
to saved mappings.

#### Frozen scenarios and repetitions

Before later authorized execution, freeze ten owner-approved synthetic scenario
groups:

1. Replacement repair/save/reuse chain.
2. Anchored addition repair/save/reuse chain.
3. Anchored removal repair/save/reuse chain.
4. Literal-use control.
5. Contradictory-context control.
6. Unresolved ambiguity/conflicting-mappings control.
7. Already-correct wording control.
8. Longer mixed passage.
9. Rejected-repair and recovery interaction.
10. Management sequence: disable, edit/cancel, reviewed revision, explicit
    re-enable.

The three chains collectively cover successful Smart repair, Prepared edit,
and valid bound Original-edit save-review entry paths. Each includes initial
repair/save and two later drafts with different surrounding wording and the
exact normalized trigger, including cross-session reuse. Distribute short
communication with people, application/assistant instructions, and Writing
domains across the groups.

Run three paired repetitions reset to equivalent starting conditions. Retain
all attempts, including failures, rather than selecting successful runs. These
repetitions are a small engineering repeatability check, not statistical proof.

#### Observations and acceptance requirements

Record:

- purposeful repair operations, not individual keystrokes, and amount of
  wording changed in Original and Prepared separately and combined;
- regeneration rounds after initial preparation;
- time to owner-acceptable wording ready for explicit copying/delivery;
- review, saving, management, and recovery effort;
- expected versus observed repairs and abstentions; and
- owner judgments of intended meaning and whether savings are worthwhile.

Require fewer Original corrections and fewer regeneration rounds across the
correction-required set, allowing equality where the applicable baseline is
already zero. A nonzero measure must improve; neither measure may worsen to buy
improvement in the other. Combined editing burden must not increase. Moving
work into direct Prepared edits cannot manufacture improvement.

Keep setup costs visible and separately reported. Judge their payoff against
only the two later drafts actually assessed, not hypothetical future savings.
The owner must judge savings worthwhile after review/setup/recovery effort.
No percentage-savings threshold was agreed.

Every required repair/reuse and control expectation must pass independently.
Meaning violations and inappropriate reuse cannot be averaged away. Retain the
five-second preparation ceiling and additionally require owner judgment that
the whole interaction is responsive enough for people and applications.

Missing prerequisites or incomplete evidence mean **not assessable**. An unmet
requirement means **fail**. Changing a requirement needs an explicit new
decision, not an exception made during assessment. Final acceptance requires
owner review and explicit approval of the complete evidence package for the
exact candidate revision and relevant working state. Confidence in a positive
effect is an expectation, not evidence; report unexpected failures.

Use synthetic scenario identities and content-minimized observations. Trigger
observed, mapping supplied, and intended repair produced events prove neither
correctness nor causation. Keep private text, exports, and raw provider payloads
out of repository and tracker evidence. Ordinary use and saved corrections do
not authorize research reuse; discussion examples are not replacement rules.

ADR-0002's local ownership, independent states, live-database deletion scope,
and Personal-Corrections-before-inheritance sequence remain unchanged.
Managed-backup policy stays deferred, not a new prerequisite for this assessment
design; this assessment cannot establish complete durable deletion.

## Deferred tracks

The old lexical discovery/qualification, Smart comparison, participant/evaluation and pilot programmes are retired, with evidence preserved; they are not deferred execution plans. Renewal requires a new purpose/contract and applicable permissions. Optional helped/wrong feedback (#137), inheritance (#141), failure history/diagnostics (#157/#191), manual-edit assistance (#166), one-editor exploration (#230) and additive checking (#231) remain deferred. Hosted identity, cross-user isolation/persistence and multi-user learning remain unselected. The older #45 confirmation interaction is superseded, distinct from optional feedback.

Resume one of these tracks only through a new explicit decision that updates
the active phase in this guide. Do not infer resumption from an existing open
issue.

## Risks and controls

| Risk | Required control |
| --- | --- |
| An exact alias is ambiguous | Treat mappings as evidence, allow Smart to abstain, and keep changes reviewable. |
| Exact retrieval misses variants | Record the miss; broaden normalization only from observed need. |
| Durable context contains sensitive text | Preview it, bound it, permit editing/removal, keep it local, and cascade deletion. |
| Usage events are mistaken for efficacy | Name only the observed event; never infer correctness or causation. |
| Saved corrections are repurposed for evaluation | Require a new approved evaluation purpose and contract; ordinary product authorization is insufficient. |
| Older sequence instructions distract from the selected delivery | Follow the approved bounded specification and product implementation plan; require separate build selection and retain broader dependencies without activating the historical graph. |
| Implementation silently widens scope | Stop at the current phase's exit gate; open a focused decision for any new behavior. |

## Copy-ready prompts

### Earlier approval-only prompt — do not use as the next deliverable

This prompt predates bounded Prepared delivery and the complete-loop design.
It is retained for provenance, not implementation authority or current issue
selection. Review the agreed contract and live issues before separately
authorizing any implementation; do not execute or decompose work in this design
session.

```text
Use docs/personal-corrections-execution-guide.md and ADR-0002 as the confirmed
execution authority. Implement only #13: explicit approval and atomic durable
save of selected mappings from the bound #109 review as one Personal Correction
episode. Preserve #109's stale-state and no-write boundaries, the completed
development-state migration, and Evidence Collection retirement. Do not add
Smart retrieval, deletion/export, new-state inheritance, or evaluation behavior
in the same change. Follow the confirmed implementation specification and #13's
acceptance criteria.
```

### Earlier ticket-reconciliation prompt — separately authorized work only

```text
Using the confirmed Personal corrections implementation specification and
docs/personal-corrections-execution-guide.md, reconcile the GitHub work for the
active flywheel. Propose one focused umbrella and tracer-bullet children with
blocking edges. Preserve useful history in #12, #13, #45, and #109; remove #45
as a blocker for missed-repair capture; keep #45 as later positive-feedback
work; and mark #46 plus Cleanup/evaluation work as deferred rather than closed.
Show the exact proposed issue mutations and ask for approval before changing
GitHub.
```

### After each phase is authorized: implement the next phase

```text
Implement only the first ready phase in
docs/personal-corrections-execution-guide.md from its confirmed specification
and reconciled GitHub ticket. Work test-first on the risky persistence,
ownership, deletion, and stale-state boundaries. Keep all operating data and
private text outside Git, preserve one implicit local principal, perform schema
changes only through an explicit migration, and do not run migrations at normal
startup. Verify the affected automated and representative browser states, then
update the execution guide's phase marker and evidence only if the exit gate is
actually met. Do not begin the next phase in the same thread.
```

### Deferred: review formulaic readiness

```text
Do not run this work without a newly approved evaluation purpose and contract.
After that approval, review the private Personal Corrections flywheel for
formulaic-rule readiness using only content-free aggregate recurrence and
category summaries unless I separately authorize private-content access.
Determine whether repeated patterns justify one focused research question or
whether more ordinary use is needed.
Do not treat reactive correction episodes as held-out evaluation evidence, do
not weaken Cleanup's account-independent boundary, and do not start provider
calls, spending, formal evaluation, or implementation. Return the evidence for
the recommendation and a copy-ready prompt for the single next research task.
```

## Updating this guide

When a phase completes:

1. Record the linked issue, bounded scope, delivery and decisive evidence with its limitations.
2. Change only the satisfied row to **Complete**; retain broader residual requirements explicitly.
3. Update the affected current issue summary and Project fields together; replace contradictory summaries and preserve labeled history.
4. Update **Active phase** and **Last reconciled** only to reflect separately authorized work. An unblocked row does not automatically become selected or active.
5. Revise a current prompt only when the separately selected next deliverable changes; historical prompts remain provenance.

Do not mark a phase complete from planning, mocked UI alone, or an unverified
implementation. Local edits and passing checks also do not imply that work is
committed, pushed, merged, deployed, or running.
