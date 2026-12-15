# Sayloom product implementation plan

- **Status:** Bounded Prepared deliveries and #134/#135/#234/#212 engineering closeouts are recorded; cleanup-feedback/navigation reconciliation is selected first, then #235 browser Copy-to-History; broader #188 and applicable installed/activation obligations remain
- **Audience:** Product, design, engineering, research, and delivery contributors
- **Product authority:** [`PRODUCT.md`](../PRODUCT.md)
- **Architecture decision:** [ADR-0002](adr/0002-personal-corrections-ownership-and-state-portability.md)
- **History decision:** [ADR-0003](adr/0003-prospective-activity-history-and-reuse-boundary.md)
- **Personal Corrections contribution and retained sequence:** [execution guide](personal-corrections-execution-guide.md)

## Purpose

This plan sequences the implementation gaps between the current local-first
application and the confirmed Sayloom product contract. It does not replace or
reinterpret `PRODUCT.md`. Each capability area has observable exit criteria;
implementation follows the issue order below and completes affected checks
before advancing.

The current product already provides Conservative source-preserving preparation, provider
routing, editable Original and Prepared text, optional explicit correction saving,
Prepared as Outgoing without a separate selector, fail-open behavior, prompt versions, inspectable
failures, local Raycast delivery, and a bounded single-method Smart path with
server-derived repair metadata. A partial local Personal Corrections foundation
also exists. Complete meaning-bearing change review, live Personal Corrections,
state portability, hosted identity, managed hosted provider access, and the
hosted service remain implementation gaps.

Evidence Collection is fully retired. Its Workspace, runtime, participant-package
implementation, administration, configuration, and dedicated tests are gone.
Historical documents and Git history remain for provenance only.

## Prepared workflow amendment — 2026-12-02

The owner approved direct Prepared editing with optional integrated saving;
[the reconciled specification](personal-corrections-implementation-spec.md#approved-prepared-editing-workflow)
owns the exact replacement requirements and open decisions. Start from current
Prepared or the whole Original, never a selected fragment. Prepared is Outgoing;
copying/delivery stay explicit. Eligible manual corrections and explicitly
accepted suggestions default checked; only **Save selected corrections** saves.
The delivered workflow replaces the confirmation step, outgoing selector and
Original-footer review path.
Older Original-first, two-path and unchecked-default clauses below are earlier
planning/implementation references, not requirements to preserve those controls.
Save authorization, binding, privacy and history/reuse safeguards remain intact.

#209 retains backend validation, #210 owns unified browser reconciliation, #211
retains read-only approval recovery and #212 owns affected-feature acceptance.
#224 owns the new backend Original/provenance/named-replacement contract, receipt
constraints and migration/pending-v2 cutover. These bounded deliveries are merged:
[#209 via PR #225](https://github.com/dmclark/sayloom/pull/225),
[#224 via PR #226](https://github.com/dmclark/sayloom/pull/226),
[#211 via PR #227](https://github.com/dmclark/sayloom/pull/227), and
[#210 via PR #229](https://github.com/dmclark/sayloom/pull/229).
Bounded combined engineering acceptance is recorded in [closed #212](https://github.com/dmclark/sayloom/issues/212#issuecomment-7708986258) and merged PR #237, with its stated isolation/accessibility limits. This does not establish installed acceptance or #188 history/activation completion. The selected
[Prepared engineering contracts](personal-corrections-implementation-spec.md#prepared-engineering-contracts)
define shared comparison/evidence limits and lineage across #209/#210/#224;
#210/#211 consume #224's contract. Closed #135/PR #233 records bounded retention privacy delivery (browser Download remains deferred as permitted); closed #134/PR #232 records managed-backup mechanisms and verification. Their engineering closure does not establish installed enrollment/configuration or operational activation. #188 retains broader activation/history residuals; #235 has its own history safety gates. No historical umbrella or inheritance work is resumed.

Finalized policies supersede conflicting older clauses below: ambiguous changes
need manual recognition-repair designation in optional details; generated repairs
start unchecked and unknown/style-only changes remain ineligible. Whole selected
Original replacement is unprompted, with fresh passage identity even for identical
wording; other discard warnings default on and are switchable off in the delivered
#210 interaction. Pending approvals remain immutable and stale results cannot overwrite
new wording. Deliberately empty Prepared is empty Outgoing. Persistent draft
recovery is deferred; unsaved editing/payloads stay in memory and can be lost on
crash/completed reload.

Passage-origin replacement leaves an active correction active until successful
specifically confirmed save; genuine management editing still suspends immediately.
Whole frozen Original (initially at most 100,000 code points, no truncation) commits
atomically with mappings and requires inspection/export/deletion closure, not
automatic/provider reuse. Anchors are provisionally preceding-first with valid
following fallback and adjustable alternatives; they satisfy nonempty reusable
representation, not edit location or proven contextual usefulness.

Protected managed backups now have a 30-day default with configuration-file override;
live deletion may leave wording until expiry and user exports remain outside scope.
Legacy deadlines, stopped-service expiry and deletion-safe restore have bounded #134 engineering delivery; applicable installed operational evidence remains separate. V3 API/receipts, per-episode Original, exact retries and the
no-new-v2-writes cutover are implemented in the bounded deliveries above;
the bounded #212 completion record qualifies performance and affected-feature engineering acceptance without claiming installed or activation readiness.
Exact committed pending-v2 retries reconcile read-only; absent UUIDs cannot write.
Preserve populated v2 data/receipts; pre-0007 content refusal remains independent.
Backup mechanisms are delivered under #134; applicable installed configuration, operational evidence and owner review remain separate before migration/restart/activation authorization. Any new retention policy needs
explicit approval. This reconciliation starts no implementation and passes no gate.

## Current implementation sequence

On 2026-11-10 the owner selected inspection-first assistance with useful
contextual influence from explicitly saved Personal Corrections, alongside
prospective automatic private activity history and accessible review. Findings
may have no alternative; the owner keeps, edits or explicitly applies wording.
Hosting and other users remain deferred indefinitely. This selects product
scope, not implementation acceptance or authority to activate recording or providers.

**Owner amendment, 2026-11-12:** Initial inspection and explicit alternative
application target Original. Separate Personal Correction review starts from
selected current Original wording and owner-supplied Intended wording, without
requiring a finding or current Prepared. Saving and applying remain independent.
The owner will use the feature normally and see how it goes, rather than undertake
a separate effectiveness assessment. The
[ordinary-use boundary](personal-corrections-execution-guide.md#ordinary-use-boundary)
distinguishes that decision from required engineering verification. No
implementation, private-data use, spending or activation is authorized here.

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

### Earlier #192 design checkpoint, superseded by bounded delivery

This checkpoint records design approval before build selection. The December 2
Prepared amendment and linked merged deliveries above supersede its entry-path
and implementation-status claims; broader reuse, privacy and activation remain
separate. Retain the following approval limits as historical, not instructions
to restart the delivered increments.

The owner approved the [bounded saved-correction contract](personal-corrections-implementation-spec.md#approved-bounded-inspection-first-contract)
without selecting build work. It covers Original-selected manual review/save
without a finding or Prepared; replacements and anchored additions/removals;
contextual Smart-request influence/abstention with Cleanup independent; and the
common management/privacy lifecycle. No provider, extra request stream, model
pass, history-reuse mechanism or broader Smart programme is selected.

Provider-free Original review/save is the recommended first increment for later
build selection, now covered by the [owner-approved technical design](personal-corrections-implementation-spec.md#approved-provider-free-original-reviewsave-technical-design).
It defines all three repair types, independent mapping identity/state,
source-specific v2 Original/Prepared bindings, atomic approvals/reconciliation,
capture events and migration direction from verified main. It is not the
completed contribution, a selected ticket or permission to implement. Broader
reuse, management/export representation and implementation remain separate work.
Personal Corrections backup mechanisms remain gated under the selected
configurable 30-day protected-retention policy; saved-correction/history activation
sequencing remains an explicit owner decision before applicable activation. The
existing interim history exception is scoped to #197 and is not silently
extended to saved corrections. Ordinary-use adoption requires no efficacy study.

Contract and technical-design approval alone authorize no source-document
application, tracker publication, implementation, migration execution,
private-data access, provider calls/spending, integration or activation. The
separately authorized local documentation edits record those approvals for
review; they authorize no commit, push or publication and establish no passed
acceptance. Browser acceptance remains deferred/unpassed, not a prerequisite
to contract agreement.

### #197-specific completion gate

**Ordinary-use amendment, November 18, 2026:** The owner's later PRODUCT.md
decision supersedes the mandatory efficacy component of D010 and P003's
evaluation-planning prerequisite for #197 completion. Neither is marked passed.
The owner may try a separately authorized result in ordinary use and retain what
feels useful without a benchmark, controlled comparison, frozen efficacy cases,
numerical accuracy threshold, scheduled report or effectiveness sign-off.

Preserve the [canonical findings contract's](unresolved-findings-contract.md)
normal-route integration coverage, inspected desktop interactions and owner
interaction review, along with correctness, safety, privacy, deadline/failure
behavior and operational/spending safeguards. Unknown usefulness, latency and
actual cost remain unknown. Native-browser acceptance is currently deferred and
unpassed, not waived. Do not claim #197 closure or release readiness from offline
checks. No provider calls, private-data use, spending, integration or activation
is authorized here.

**Interim history boundary, owner-confirmed 2026-11-16:**
[The retention clarification](https://ampcode.com/threads/T-01a1e5ce-f1b1-7556-bf85-87f9de86c90c)
allows #197 implementation before history is delivered. Ordinary use may precede
history after #197's existing acceptance gates pass, with an explicit warning
that those sessions are not retained and cannot be recovered later. Prospective
private history remains required follow-up work under PRODUCT.md and ADR-0003,
not a prerequisite for this interim route. This does not waive retained
engineering and operational requirements or authorize implementation, activation,
recording, private-data access or spending. The mandatory efficacy component is
superseded above; optional formal evaluation still requires its own approved
purpose and permissions.
History's contract must still be settled before recording is activated.

**Inspection implementation provenance:** The six commits on
`feat/196-safe-inspection` are patch-equivalent to main through
[PR #199](https://github.com/dmclark/sayloom/pull/199). They delivered bounded
normal-route findings and chosen-alternative application, occurrence-sensitive
lifecycle, failure-only Retry and memory-only Original Undo/Redo. The merged
#210 workflow supersedes their interaction. The earlier reported 227 offline
checks do not establish current native-browser acceptance, usefulness, cost or
release readiness. Later #212 records bounded combined engineering acceptance; broader saved-correction/history and applicable installed/activation obligations remain. Merger does not authorize activation.

### Implementation order

1. **Preserve source before adaptation.** The November 3, 2026 source-only
   preservation gate passed, including isolated recovery. It did not back up
   private operating records or clear holdings for deletion. Changes after
   that snapshot need a refreshed capture.
2. **Earlier authority reconciliation delivered.** The November 2 direction's eight canonical documents were
   reconciled and published in
   [11de3bb](https://github.com/dmclark/sayloom/commit/11de3bb0abbdb1fcef6e76595a13c159a045e92b).
   Seven issue-body updates and creation of
   [#188](https://github.com/dmclark/sayloom/issues/188) were published and
   read-back verified; Project fields were deliberately unchanged. This completes
   earlier scoped document/issue reconciliation, not inspection-first
   technical/acceptance reconciliation or approval of implementation or activation.
3. **Retain the bounded deliveries and complete their separate gates.**
   The specification owns Original review/save, contextual reuse/abstention,
   anchored repair types, management, Cleanup independence and Prepared/CART
   protections. Its [approved provider-free first-increment design](personal-corrections-implementation-spec.md#approved-provider-free-original-reviewsave-technical-design)
   now owns manual review/save representation, source-specific APIs, capture
   events and migration direction. The Prepared amendment supersedes its earlier
   entry path; #209/#224/#211/#210 are delivered as linked above. Broader reuse,
   residual management/export, broader history and applicable installed/activation obligations remain in #188. #134/#135/#234/#212 have bounded engineering closeouts, not blanket operational sign-off. History
   still requires its contracted passage identity, event ordering, stale/late responses,
   crash/retry recovery, recording-failure behavior, pause/private semantics,
   deletion and managed-backup restore before recording activation. Obtain
   applicable approval for exact private destinations and operational/provider
   cost configuration. Preserve accepted OpenAI Direct routing; do not reopen
   provider selection or invent silent recording fallbacks. The interim #197
   route remains distinct: unresolved history mechanics do not block its
   implementation selection or establish saved-correction activation permission.
4. **Adapt retained source deliberately.** The published #187 branch is a source
   candidate, not evidence of issue detection or personal reuse and not a
   wholesale merge instruction. Remove trial randomization,
   expiry and content deletion on uncertain/revised feedback; keep explicit
   suggestion application, spending safeguards and no automatic retries. Add
   prospective history and its review as separately contracted follow-up work,
   not a condition of the interim #197 route; retain standalone conversational-review
   access. Audit continuity WIP for necessary protections only and reconcile
   migrations with main rather than copying competing histories.
5. **Verify, then separately authorize integration and activation.** Begin with
   synthetic isolated evidence. Private-data use, provider spending, migrations,
   controlled restart, integration and owner acceptance remain separately gated.

### Correction authority and ordinary-use amendment — 2026-11-18

PRODUCT.md governs correction and prompting improvements. This November 18 checkpoint is historical: later #210 replaces the old #193/#196 interaction, #192 has completed bounded decision work, and #212 records combined engineering acceptance. Preserve compatible lifecycle, explicit application and protected Retry safeguards; these deliveries do not complete #188. Useful saved-correction influence,
prospective history, accessible review and managed backup/deletion remain broader
obligations.

Automatic Prepared changes require stricter eligibility and abstention than
suggestions, especially for consequential wording. Every lexical change must be
discoverable directly from Prepared, including previous wording for
removals/replacements; unresolved findings are a separate review layer. Preserve
clean CART, manual editing/copying, exact Outgoing, stale-response safeguards and
separate saving/reuse approval. Conservative remains source-preserving until a
separately authorized versioned change.

Contextual, phonetic, vocabulary and example-based prompting remain possibilities,
not selected algorithms or promised improvements. Prior-passage reuse and Google
access are open questions, not new permissions or prerequisites. No extra model
pass, request stream, provider, retrieval or storage mechanism is selected.
Retain existing bounds, operational checks and separately authorized operations
without recreating an efficacy study under an operational label.

### Bounded delivery acceptance

- Findings explain possible issues even without alternatives. Inspection, keeping
  wording, manual editing and explicit replacement application remain distinct;
  no finding silently rewrites text or verifies speech.
- Editing and copying never wait. Suggestions apply only by explicit action;
  pending/late findings or alternatives cannot overwrite edits or resurrect deleted passages.
- Explicitly reviewed/saved mappings usefully improve later contextual assistance
  across sessions. Verify edit/disable/delete authorization boundaries; a trigger
  match alone justifies neither a replacement nor a mapping-derived warning.
- For history delivery, input, generated results, findings, suggestions, inspection/application/dismissal
  actions, applied/reversed edits, final wording,
  configuration and timing remain distinguishable across reload/restart.
  Preserve uncertain/revised labels; no mandatory fidelity confirmation.
  This persistence is not required for the explicitly warned interim #197 route.
- For history delivery, visible pause/private controls exclude a passage from
  retained history and do not promise offline processing or provider-side deletion.
- Test failures, no findings or suggestions, findings without alternatives, missed issues, false alarms,
  protected wording, contextual abstention and repeated occurrences as applicable
  engineering behavior. Useful contextual mapping influence, fewer repeated
  repairs and worthwhile total effort savings remain goals judged through
  ordinary use, not a required comparison exercise or effectiveness report.
  No randomized assignment or trial expiry remains in the ongoing workflow.
- For history delivery, managed backup restore preserves records and cannot undo
  an explicit deletion within managed scope. These requirements precede recording
  activation, not the interim #197 route. User exports and provider retention
  remain outside that guarantee.
- Keep historical trial and conversational records separate; no automatic
  import, history-informed suggestions, Personal Correction creation or training.
- Verify affected tests and desktop browser states, both review surfaces and
  applicable broader integration requirements. Mobile remains deferred. Do not
  claim the skipped final #187 browser/runtime checks passed. Passing engineering
  checks does not establish effectiveness; a separate usefulness assessment or
  effectiveness sign-off is not required for this delivery.

### History purposes and content boundary

The owner confirmed private analysis, explicitly requested reprocessing, and
separate reviewed Personal Correction saving as intended purposes for prospective
history. These purposes do not authorize record access, provider requests or
automatic reuse. Personal Corrections retain separate review/save requirements;
historical sentences and occurrence history do not enter later processing
requests. Reprocessing selection and authorization remain to be designed, not an
exception to those existing boundaries. Evaluation and training remain possible
future purposes, neither ruled out nor approved; each needs separate purpose/scope
approval and applicable data-use/provider/spending permission. P003 remains
deferred for any separately requested formal evaluation and is not a prerequisite
for ordinary use or #197 completion.

History should distinguish accepted findings/alternatives, server-derived
complete/partial/unavailable status, user actions, and bounded failure, rejection
and overflow diagnostics. Do not retain rejected model wording by default; this
direction does not select raw provider-payload retention. Findings, actions,
final copied wording, and Keep do not establish verified intent.

The bounded #235 outgoing-history contract settles its engineering mechanisms, including separate storage, immutable outgoing-action snapshots, failure/retry behavior, pause/private semantics and restore-safe deletion. It does not settle the broader #188 event history or review/reprocessing authorization. #134 records delivered Personal Corrections backup mechanisms under the unchanged configurable 30-day policy. Applicable installed/history safety and operational evidence remain required before separately approved activation.
The interim #197 route does not waive these history requirements or authorize
importing historical private records.

### Provider/application reconciliation and independent gates

**Owner decision, 2026-11-12:** The owner is satisfied with the direct OpenAI
connection and accepts OpenAI Direct, with its 30-second provider-request cap,
as the provider route for ordinary use. OpenRouter is not being pursued now;
its earlier single-model and model-pair plans are history, not instructions to
implement fallback. No automatic cloud retry or model fallback is selected; old
budgets and stopped-run allowances grant no new spending. This decision closes
[#172](https://github.com/dmclark/sayloom/issues/172); no further provider,
routing or application-timing reconciliation is planned.

The accepted [cloud recovery](https://github.com/dmclark/sayloom/issues/160),
[local backup](https://github.com/dmclark/sayloom/issues/161) and
[combined preparation](https://github.com/dmclark/sayloom/issues/162) contracts
remain closed decisions and are not claimed passed. This decision does not
revisit them; a later need to apply them, set a whole-visible deadline or add
another provider starts from a new issue. No local checker is selected or
verified. Correctness, safety, privacy and operational checks remain required;
do not reintroduce the separate effectiveness assessment the owner declined
under another gate name.

## Deferred Personal Corrections sequence

Saved-correction influence is selected product scope with an owner-approved
[bounded contract](personal-corrections-implementation-spec.md#approved-bounded-inspection-first-contract).
The Prepared amendment records delivered #209/#224/#211/#210 increments, not
completion or activation of the broader capability. Further implementation,
document/tracker publication and operations require separate authorization.
The [earlier first-increment design](personal-corrections-implementation-spec.md#approved-provider-free-original-reviewsave-technical-design)
retains provenance for provider-free manual review/save representation. Broader representation,
residual management/export and saved-correction/history activation sequencing remain as described above; #134 backup mechanisms and #234 contextual retrieval now have bounded engineering delivery. The historical umbrella
and child graph are not resumed. Broader requirements and unrelated continuity
work remain retained references, not authority to activate operations.

The [dependable single-user workflow map](https://github.com/dmclark/sayloom/issues/159)
indexes overall sequencing. The [combined dependable-preparation acceptance gate](https://github.com/dmclark/sayloom/issues/162#issuecomment-6112233798)
is agreed as an evidence contract; actual acceptance remains unverified. The
gate distinguishes useful intended-wording correction before copying or
delivery from continuity and availability alone. Original remains an explicit
fallback. The local basic Cleanup backup is an incomplete supporting capability,
not a replacement for the broader Cleanup contract or contextual Smart repair.

Historical OpenRouter specifications and their conditional budgets remain
provenance in closed #172, not the selected integration instruction or fresh
execution authority. The provider decision is recorded above.

When Personal Corrections is separately resumed, its internal dependency order
below remains governed by ADR-0002 and its execution guide. Agreement on an evidence
contract does not establish that acceptance has passed, authorize execution, or
complete the Personal Corrections loop. The retained design discussion below is
not a current implementation inventory; use the Prepared amendment and execution
guide's live-owner map for that status.

The [complete Personal Corrections loop design](https://github.com/dmclark/sayloom/issues/163)
is resolved as an owner-agreed design in [the design session](https://ampcode.com/threads/T-01a12c59-2533-768a-810a-3458f41436b1).
Its issue resolution owns the document-delivery record; design resolution is
not implementation or acceptance. The contract now includes separate saving review for successful
Smart repairs, Prepared edits, and valid Original-edit capture; anchored
addition/removal reuse; exact trigger retrieval with contextual abstention;
and common management/authorization boundaries. The bounded
[Prepared-confirmation delivery](https://github.com/dmclark/sayloom/pull/167)
does not complete ordered mixed mappings or the loop. Current issues, not older
disposition tables, own actionable state. This reconciliation creates no build
tickets and does not advance or weaken the unverified preparation gate.

The [original single-user Smart usefulness assessment](personal-corrections-execution-guide.md#agreed-single-user-usefulness-assessment)
and [closed #164 resolution](https://github.com/dmclark/sayloom/issues/164#issuecomment-6113842273)
remain intact as design provenance, not completed acceptance or execution
authority. The owner's later [ordinary-use decision](personal-corrections-execution-guide.md#ordinary-use-boundary)
means that a separate effectiveness assessment is not required for the selected
inspection-first delivery. Do not adapt the historical comparisons, scenarios,
repetitions or effectiveness sign-off into a new delivery prerequisite. Technical
and applicable operational contracts remain outstanding; no phase order, deletion
scope, backup policy, implementation or activation authority changes here.

Within the retained capability, the dependency order remains:

1. **State-root migration:** explicitly migrate registered development-state
   data to `${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/`. Normal
   startup never migrates files or schemas.
2. **Evidence Collection retirement:** complete. Issue #142 removed Workspace
   and runtime behavior; issue #143 removed participant-package tooling,
   configuration, administration, and dedicated tests. Historical documentation
   and Git history remain.
3. **Personal Corrections:** implement explicit Original → Intended review and
   approval, durable `owner_id = "local"`, cross-session contextual use in
   inspection-first assistance and the retained Smart path,
   management, state-scoped live-database deletion, registered-state purge, and
   export. Implement and verify protected managed-backup retention (30-day default,
   configuration-file override), expiry and deletion-safe restore before activation.
   Live deletion may leave wording in backups until expiry; neither deletion flow
   removes user-created exports or promises immediate erasure from every copy.
4. **New-state inheritance:** copy and verify a transactional Personal
   Corrections snapshot from the eligible source explicitly activated for
   creation before activating the destination.

An eligible-source inheritance failure fails initialization before activation.
No source is an explicitly reported empty profile. Existing states receive no
backfill, no automatic post-creation synchronization occurs, and parallel
states may diverge. One shared live Personal Corrections database is rejected
because it would break parallel debugging-state isolation.

Accounts remain deferred until multi-user, device-sync, or hosting boundaries
exist. API keys remain in protected shared configuration and never enter a
Personal Corrections database or export; Keychain storage is deferred.

## Historical correction and evaluation sequence

The retired automatic-correction programme is preserved in the historical staged plan in the
[focused specification](automatic-correction-prototype-spec.md), coordinated by
[the automatic-correction initiative](https://github.com/dmclark/sayloom/issues/46).
It preserves prior technical context but does not authorize evaluation,
provider execution, or runtime integration. Renewed research requires a new
approved evaluation purpose and contract.

The historical sequence below remains useful for the broader production Smart
and personalization path. Its fixed single-Smart-prompt evidence steps are
superseded and are not the current prototype strategy or acceptance authority.

```text
#6 vocabulary
    │
    ▼
#10 Smart Prepared generation
    │
    ├──────────────┐
    ▼              ▼
#11 repair review  #12 Private correction profile
    └──────┬───────┘
           ▼
#14 fixed-arm benchmark (superseded)
           ▼
Historical Smart MVP candidate
           ▼
#15 fixed-arm private run (superseded)
           ▼
Historical evidence-backed Smart MVP
           ▼
#13 optional memory + #16 local self-pilot
           ▼
Locally proven Smart product
           ▼
#17 Partner-demo ready
```

Issue [#9](https://github.com/dmclark/sayloom/issues/9) preserves broader
production Smart and personalization history. The linked
[evaluation map](evaluation-mvp-map.md) and focused prototype specification are
deferred references. They do not override the current four-phase sequence or
authorize collection, evaluation, provider execution, or pilot work.

## Capability area: Prepared vocabulary and mode foundation

### Outcome

Align the existing local product with the confirmed domain model without
changing conservative correction behavior.

### In scope

- Use Prepared and Original consistently across the application API, state
  model, interface, and tests.
- Retain `conservative` and `smart` as the existing implementation identifiers.
  The product stages are Cleanup and Smart correction; Conservative preparation
  is the current incomplete Cleanup stage, not a permanent product mode.
- Persist the user's default mode and allow an override for the current text.
- Make output validation mode-aware while retaining the existing conservative
  rejection of lexical additions, removals, substitutions, duplication, and
  reordering.
- Preserve Original fail-open behavior and exact Outgoing selection.
- Add an explicit database migration; normal startup must remain non-mutating.

### Exit criteria

- Conservative preparation has no behavioral regression from its current
  source-preserving implementation boundary; this is not complete Cleanup
  qualification.
- The default mode survives reload, and a per-text override does not overwrite
  that default.
- Hiding Original changes presentation only and never changes the selected
  mode.
- Model, route, UI, migration, and affected browser tests pass.

## Capability area: Smart correction and review

The following Smart-specific requirements and exit criteria apply to that
capability, not a prerequisite to generate repaired Prepared before
inspection-first assistance can exist. PRODUCT.md selects findings and useful
saved-correction influence; broader automatic Smart completion remains deferred.

### Outcome

Deliver the primary intended-text correction loop with reviewable lexical
changes and uncertainty assistance.

### Confirmed local-proof contract

The implemented baseline uses an explicit Smart path for least-change
intended-word repairs and then applies Conservative preparation. Future separately
authorized correction work may improve the bounded Smart method without adding a
new user-visible mode or requiring an evidence-selected multi-method strategy.
The older prototype comparison programme remains deferred provenance, not an
ordinary-use prerequisite. Original, optional
request-scoped task context, and approved user knowledge are untrusted evidence,
not instructions. Ambiguous wording is preserved instead of guessed, and any
provider, deadline, validation, or malformed-response failure leaves Original
usable. Smart correction never widens Conservative mode's source-preserving
lexical boundary.

The review interaction follows these rules:

- Every Smart lexical repair starts **Not reviewed**.
- **Looks right** confirms only that repair and its current result.
- Copying the result or taking no action never confirms a repair or authorizes
  learning from it.
- Every lexical addition, removal, and replacement appears in Prepared and in a
  compact repair queue with sentence context and a short inspection reason.
  Normal review makes previous wording for removals and replacements discoverable
  directly from Prepared. Retained repair inspection does not require uncertain
  highlighting; show Location unavailable when its location is unreliable.
- The review signal makes no claim about model confidence or source audio.
- Editing or regenerating Original invalidates obsolete repairs, confirmations,
  and memory proposals.
- Prepared remains copyable before review is complete, and Outgoing remains the
  exact visible Original or Prepared selection.

Task context is bounded to one request and is never retained in durable state
or logs. Personal Corrections form one local-principal management area and may
inform inspection-first assistance as well as Smart, never core Cleanup, under
[PRODUCT.md](../PRODUCT.md#personal-corrections-and-research-boundary).
Separate review of a successful Smart repair requires no
retyping. Prepared-edit proposals include only the user's edit, not unrelated
generated changes. The approved replacement previews durable fields and defaults
eligible manual/accepted candidates checked; one explicit Save selected corrections
saves atomically. Judging a repair correct,
confirming Prepared, copying, dismissal, and ordinary preparation save nothing.
Absent saved state means no enabled profile; first approved save creates an
enabled correction. Later global disablement remains respected. The historical
Private correction profile/Correction memory distinction does not require two
management areas or make successful-repair saving a deferred outcome-feedback
feature. See the current specification for authorization and retention bounds.

The current prototype protocol supersedes the older fixed
prompt/context/knowledge-arm experiment. It compares correction methods and
complete automatic strategies under the gates in the
[focused specification](automatic-correction-prototype-spec.md). Private cases,
outputs, profile data, and judgments remain outside Git, GitHub, Mandrel, orbs,
application operating state, and routine logs. Provider privacy posture,
participant consent, private-data access, and any spend require verification and
explicit approval before a run.

Legacy source: Mandrel record `ec7191dc`; qualifying Sayloom evidence: explicit
`sayloom` tag. This is a provisional local-proof contract, not an ADR or a
claim about current implementation.

Additional legacy sources: Mandrel records `18411a92`, `a534b682`, `f289d8d3`,
`94f93120`, `d782f58e`, `d458148f`, `0259247a`, `35c6341e`, `42d56bd7`, and
`64d4aa31`. Qualifying Sayloom evidence is the approved explicit `sayloom` tag,
selected Sayloom completion, or approved Sayloom dependency recorded for each
source. This summary preserves only the approved current contract; private
benchmark material and superseded alternatives remain in read-only Mandrel.

### In scope

- Return Prepared text and bounded uncertainty metadata from Smart correction.
- Compute the complete word-level additions, removals, and replacements on the
  server instead of trusting a provider-supplied diff.
- In the current Conservative implementation stage, permit bounded lexical
  changes only in Smart. This does not prohibit determinate lexical corrections
  in a separately qualified Cleanup version under PRODUCT.md.
- When Original is visible, identify every lexical change and add further
  emphasis to uncertain changes.
- When Original is hidden, render plain Prepared or fail-open Original using
  the available output space without inline markings.
- Invalidate stale review data when Original changes, then regenerate Prepared.
- Preserve a usable Original path for timeout, provider, validation, and
  malformed-response failures.

### Exit criteria

- Automated and browser tests cover additions, removals, replacements,
  uncertainty emphasis, stale responses, malformed metadata, CART display, and
  fail-open behavior.
- Smart correction never changes Conservative mode's lexical boundary.
- A user can edit Original and regenerate after rejecting an inferred wording.

## Deferred capability area: Identity and tenant isolation

### Outcome

Preserve the accepted local ownership boundary and defer tenant identity until
a real multi-user, device-sync, or hosting boundary exists.

### In scope

- Use the constant durable owner ID `local` for Personal Corrections.
- Add no local account, login, owner selector, or owner-management UI.
- Select and document hosted authentication, tenant storage, sessions, and
  anonymous-rate-limit mechanisms only when hosting work begins.
- Enforce ownership in persistence queries rather than only in route handlers.
- Add explicit migration and rollback procedures.
- Keep Original and Prepared out of durable application tables.

### Exit criteria

- Local tests prove every Personal Corrections query uses `owner_id = "local"`.
- A separately approved hosted design defines cross-user acceptance evidence.
- Normal startup still checks schema state without migrating or seeding.

## Deferred capability area: Controllable personalization

The heading retains the broader capability scope. Useful saved-correction
influence is selected for inspection-first delivery under
[PRODUCT.md](../PRODUCT.md#personal-corrections-and-research-boundary); its bounded
contract is approved in the specification, without build selection or implementation
activation. The [provider-free review/save technical design](personal-corrections-implementation-spec.md#approved-provider-free-original-reviewsave-technical-design)
is also approved; broader representation and the identified operational decisions
remain open.

This paragraph retains the earlier design checkpoint. The Prepared amendment
above records bounded implementation delivered since then; the requirements
below retain broader capability scope without claiming its acceptance or activation.

### Outcome

Add live Personal Corrections that remain private, inspectable, editable,
disableable, and deletable for one local user.

### In scope

- Save only an explicitly reviewed and approved Original → Intended mapping.
- Support replacements and anchored additions/removals. Review identifies the
  source, individual change, reusable before/intended phrase pair, and approved
  applicability restriction. A missing anchor does not create a reusable rule.
- Treat save as authorization for live use across sessions until edit,
  disablement, or deletion.
- Let users inspect, edit, disable, and delete saved Personal Corrections.
- Beginning a genuine management edit suspends reuse; cancellation retains old
  wording disabled. Passage-origin replacement leaves active wording active until
  successful specifically confirmed save; it cannot re-enable disabled state.
  Explicit re-enable restores unchanged authorization; edited mappings require
  reviewed save. Management never silently regenerates current Prepared.
- Supply only enabled, approved knowledge owned by `local` for inspection-first
  assistance or Smart preparation, never Cleanup.
- Initially retrieve exact normalized triggers, then judge applicability in current
  context and Writing domain. Distinct meanings/restrictions remain separate;
  literal, contradictory, inappropriate, or unresolved ambiguous uses require
  abstention. Correct intended wording stays unchanged. Historical sentences
  never enter processing requests. A trigger match alone does not justify a
  mapping-derived warning or replacement; Personal Corrections never affect Cleanup.
- Provide minimized observed/supplied/produced history for all reusable repair
  types and management-area private Download export with no server copy.
- Scope UI deletion to the current state and provide a separate preview/confirm
  administration command for purging registered states only.
- Treat both as live-database operations. Do not claim complete durable deletion
  until a confirmed policy for managed SQLite backups is implemented and
  verified; never silently remove user-created exports.
- Keep API keys in protected shared configuration, never in Personal
  Corrections storage or export.

### Exit criteria

- Create, inspect, edit, delete, disablement, and inference tests pass.
- Owner-scoping tests prove no non-`local` row can be returned or mutated.
- Disabling or deleting information prevents its later use.

## Deferred capability area: Hosted offering

### Outcome

Provide the initial hosted offering defined by the product contract.

### In scope

- Run the same preparation and review core behind hosted deployment adapters.
- Design accounts and isolation when hosting creates that boundary. Any limited
  anonymous evaluation requires its own approved evaluation purpose and contract.
- Use Sayloom-managed provider credentials and disclose third-party processing
  and provider-training terms clearly.
- Keep Original and Prepared request-scoped and out of databases, logs,
  analytics, and error payloads.
- Provide copying of Prepared text.
- Exclude local Raycast targets and automated hosted target delivery from the
  hosted surface.

### Exit criteria

- Anonymous limits, authentication, account isolation, provider failure,
  copying, ephemerality, and disclosure flows pass integration and browser
  verification.
- Hosted failures leave Original available and never persist operating text.

## Capability area: Smart evaluation and release verification

**Deferred:** This capability area is historical planning context, not active
work. Renewed research requires a new approved evaluation purpose and contract.

### Outcome

Verify independently that the complete automatic implementation of Smart
improves intended-text accuracy and efficiency without hiding harmful changes
or weakening privacy and fail-open guarantees.

### In scope

- After a new evaluation contract is approved, reconcile the candidate,
  development-comparison, held-out-selection, integration, verification, and
  pilot stages rather than assuming the prior issue #46 graph remains valid.
- Treat issues #14 and #15 as superseded fixed-arm history; compatible isolated
  mechanics moved to the automatic-strategy harness and evidence path.
- Keep the provider-neutral automatic-strategy harness and its approved evidence
  independent of the retired Cleanup benchmark and archived protocols; neither
  archived Cleanup material nor any legacy observation validates Smart correction.
- Apply the frozen prototype thresholds for intended-text accuracy, harmful
  corrections, manual-edit reduction, latency, and fail-open reliability.
- Run one dedicated integration and release-verification phase after all
  constituent implementation and affected checks are resolved.
- Use the controlled verify-then-restart workflow for any later authorized
  local release; prototype verification does not authorize runtime operation.

### Exit criteria

- Frozen automatic-strategy thresholds pass on the separately approved private
  evidence, producing an evidence-selected winner for Smart integration.
- Feature-mapped verification covers the selected runtime boundary; the limited
  pilot remains a separate operational gate and is not production hosting.
- Remaining limitations and deferred scope are documented before release.

## Recommended implementation choice

**Historical recommendation:** The following Cleanup/Smart recommendation predates #234. Current main implements the single automatic preparation policy in #234; this section is provenance, not an instruction to restore modes or resume the retired evaluation chain.

Keep the product stages Cleanup and Smart correction. Preserve the current
Conservative preparation boundary until a separately qualified Cleanup version
justifies expansion. Automatic method selection remains deferred Smart work;
the historical prototype references do not authorize it. Do not expose
experimental methods or a separate Automatic mode without a new approved
product decision.

## Deferred scope

The following remain outside this implementation plan until separately
decided:

- correction or polishing modes beyond Cleanup and Smart correction;
- hosted target delivery;
- automatic history reuse, historical-record import or backfill;
- hosted bring-your-own-key support; and
- voice or audio ingestion, storage, or verification.

## Durable constraints for every capability area

- Original remains usable whenever processing is unavailable or fails.
- The user remains authoritative about intended meaning.
- Operating text, generated text, credentials, databases, and logs never enter
  Git.
- Hosted durable data is isolated by authenticated account.
- Ordinary product use never implies model training, cross-user learning, or
  repurposing private text.
- Machine-level identifiers remain neutral and decoupled from the display
  brand.
- Normal startup never runs migrations or seed writes.
- Local changes use the controlled verify-then-restart lifecycle.
