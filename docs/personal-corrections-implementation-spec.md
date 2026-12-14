# Personal Corrections implementation specification

- **Status:** Prepared editing workflow owner-approved 2026-12-02; earlier technical design retained where compatible; replacement implementation and activation not authorized here
- **Scope:** Private, single-user Personal Corrections; retained Smart-specific technical references
- **Execution authority:** [Personal corrections execution guide](personal-corrections-execution-guide.md)
- **Product authority:** [`PRODUCT.md`](../PRODUCT.md)
- **Architecture decision:** [ADR-0002](adr/0002-personal-corrections-ownership-and-state-portability.md)
- **Domain vocabulary:** [`GLOSSARY.md`](../GLOSSARY.md)
- **Complete-loop design confirmed:** 2026-10-11

**Historical sequence amendment, 2026-11-02:** The next overall delivery was selected as ongoing
suggestions, prospective activity history and accessible review under the
[product implementation plan](product-implementation-plan.md). This specification
retains Personal Corrections requirements for later separately authorized work;
its older active-child graph and build prompts are not instructions to resume.
Ordinary actions save no Personal Correction, even though the separate new
history policy will retain activity prospectively. Explicit saving, contextual
reuse, state isolation and unresolved Personal Corrections backup policy remain
unchanged. This notice changes no schema/API or acceptance result.

**Surface and sequence amendment, 2026-11-10:**
[PRODUCT.md](../PRODUCT.md#personal-corrections-and-research-boundary) now requires
useful saved-correction influence in inspection-first assistance, alongside
private history and accessible review. This supersedes the blanket next-delivery
deferral and Smart-only assistance surface above, not consent or privacy controls.
The [execution guide](personal-corrections-execution-guide.md#first-usefulness-gate)
records the later ordinary-use decision and remaining technical/operational
reconciliation. The retained
Smart-specific schema/API/event and ticket sections are bounded references, not
a ready-to-build issue-detection specification or a requirement to produce a
replacement first. No implementation phase is activated.

## Purpose

This specification owns the approved bounded Personal Corrections contract for
Original-first review/save and contextual influence in inspection-first assistance.
The owner approved the [bounded contract](https://ampcode.com/artifacts/saved-correction-contribution-proposal-9482cb13-748a-42ee-b86a-30c16a4e93f4)
without selecting build work. The approved contract below governs that selected
contribution. Retained schema, API, event and Smart-specific sections remain
references where compatible; they are not a ready-to-run implementation plan.
The [approved first-increment technical design](#approved-provider-free-original-reviewsave-technical-design)
settles provider-free Original review/save; broader reuse, management/export
representation and implementation details outside that increment remain separate work.
Backup implementation and saved-correction/history activation sequencing remain
gated; the later Prepared amendment selects configurable 30-day protected retention.

**Owner amendment, 2026-11-12:** Initial inspection and explicit alternative
application target current Original, without requiring generated Prepared.
Separate review starts from selected current Original wording, freezes Observed
and lets the owner supply Intended wording or explicitly adopt and edit an
alternative. It is available without a finding or Prepared. Review shows the
source, individual operation, reusable anchored phrase pair, applicability
restriction and optional bounded sentences, with unchecked selections. Only
Save selected authorizes durable reuse; saving need not apply wording and
ordinary editing/application/dismissal saves nothing. Existing Prepared review
and broader Smart paths remain intact. The approved bounded contract below
settles the selected review, reuse and conflict semantics without selecting
exact schema/API/event spellings or authorizing implementation.

This document does not authorize implementation, migration, private-data
access, provider traffic, GitHub mutation, or operation of the stable
application. State-root migration and Evidence Collection retirement precede
this phase and are recorded complete in the execution guide. Personal
Corrections still precede new-state inheritance.

## Approved Prepared editing workflow

**Precedence, 2026-12-02:** This section and
[PRODUCT.md](../PRODUCT.md#user-confirmed-prepared) supersede the older
selection-first entry, separate Prepared confirmation, unchecked initial
selections and outgoing-source choice below. Those interaction details describe
earlier designs/deliveries, not requirements for the replacement. Other bounded
save, security and privacy requirements remain binding. The owner approved
[prototype revision 3](https://ampcode.com/artifacts/visuals/prepared-corrections-prototype-6332a267-0bf3-4a27-8c91-109a4398d220)
in the [approval thread](https://ampcode.com/threads/T-01a22e3b-be52-7173-81f6-307f81e1eec0).
[Workflow notes](https://ampcode.com/artifacts/prepared-correction-workflow-dd2544c6-b993-4167-a71d-d126306caee0)
provide supporting detail; their pre-approval draft status is superseded, not
their explicit provisional boundaries.

The [finalized owner walkthrough](https://ampcode.com/threads/T-01a23818-0529-7202-b8b7-19d78a746860)
settles the later intent, warning, draft, replacement, size, provisional-anchor
and backup policies below. These supersede conflicting earlier technical/policy
clauses throughout this document; remaining mechanisms are explicitly gated.

### Editing and optional saving

- Start from current Prepared when available, otherwise copy the whole Original,
  including with preparation Off or unavailable. Selection never limits the
  starting passage. Original remains the reference; no parallel full-passage
  editor is added to Inspection.
- Edit Prepared directly for immediate use. Prepared is also Outgoing; copying
  and delivery remain explicit. Remove the separate Prepared-confirmation step,
  outgoing-source selector and Original-footer **Review for Personal Corrections**
  path when implementing this replacement. These are approved future changes,
  not claims that the existing application already behaves this way.
- Show manual corrections alongside findings, explicitly identifying origin.
  Link wording and list items in both directions with matching colors; activating
  list wording selects the corresponding text, without a separate Locate button.
  Unreliable/stale locations must not be guessed from identical wording elsewhere.
- Eligible manual corrections and explicitly accepted suggestions default checked.
  Recognition repairs already applied by generation in Prepared also appear as
  color-linked candidates, with distinct provenance and initially unchecked for
  saving. Selecting them explicitly approves their Intended wording for saving;
  their presence in Prepared alone is not owner approval. Grammar/style-only
  polishing is not a recognition-correction candidate. Ambiguous changes require
  manual designation as recognition repairs in optional details before becoming
  saveable, plus independent mechanical validation. Unknowns stay out of Check
  all; designation alone saves nothing. No provider classifier is selected.
  Unresolved findings, including findings with no alternative, cannot become
  saved confirmed Intended wording. Explicit acceptance applies a chosen
  suggestion to Prepared and makes an eligible correction checked; it does not
  save. A checkbox used to accept an unresolved suggestion is an explicit
  application action, not persistence approval on its own.
- One **Save selected corrections** action atomically approves 1–20 checked
  eligible mappings. Preserve source/display order and all bounded durable-field
  previews. Editing, accepting, leaving checked, copying, delivery, dismissal and
  inaction save nothing. Unchecking does not undo Prepared. Changing an anchor,
  mapping or restriction requires renewed review/selection; default checking
  does not authorize silent revision of approved fields.
- **Check all** and **Uncheck all** affect eligible save candidates only. They
  change selection, not Prepared; they neither apply unresolved suggestions nor
  save anything.
- Keep compact rows using the existing production visual language: checkbox,
  small optional-details control (prototype ellipsis), wording and small inline
  **Accept**. Do not repeat visible Help labels or expand explanations by default.
  Prototype amber/wavy unresolved, blue/solid manual and violet/solid accepted
  presentation remains subject to production accessibility validation. Annotation
  and simulated-save controls are prototype tooling only; no save-message change
  was requested.
- Saving, unchecking or save failure does not undo Prepared. Preserve edits and
  reviewed selections on failure for safe retry. Exact same-ID/same-payload
  idempotence, atomic rollback and uncertain-commit reconciliation still apply.

### Whole Original retention with saved corrections

**Owner decision, 2026-12-02 — approved future behavior, not implemented:**
when **Save selected corrections** successfully saves Personal Corrections,
retain the whole frozen Original from that reviewed passage/revision with the
saved corrections. Keep the actual Observed → Intended mapping and its source
identified separately: Observed may come from Prepared, so the retained Original
is not necessarily the mapping's before wording or verified spoken text.

This is a data-model change with no change to the approved editing UI and no
additional save step. Opening, editing, accepting suggestions or selecting
checkboxes alone does not retain Original through this mechanism. Failed saves
must not leave an independently retained snapshot; exact retry/idempotence,
atomicity and passage/revision safeguards must cover the retention as well as
the mappings. Never substitute a later Original for the reviewed snapshot.

Retention preserves context for possible future use; it does **not** authorize
automatic contextual reuse, provider transmission, training or evaluation of
the retained passage. The historical-sentence exclusion from future processing
requests remains binding and also applies to this snapshot. Existing authorized
reuse of the approved mapping itself is unchanged. No automatic import or
backfill from private history is authorized.

Apply Personal Corrections' private-storage, inspection, export and deletion
protections to the retained Original, including shared-record deletion scope.
Development-state isolation remains unchanged. The initial whole-Original ceiling
is 100,000 Unicode code points: retain the exact captured field value, including
whitespace/newlines, or save nothing from the batch. Oversize Original blocks
saving with an explanation, not editing/copying. Never truncate to optional-sentence
limits. Storage representation and transport/schema validation remain engineering
gates below. Managed-backup policy is now settled as protected retention, default
30 days with a configuration-file override; activation mechanisms remain gated.

This narrowly supersedes earlier clauses in this specification excluding full
Original from durable correction records or save payloads. It does not authorize
retaining full Prepared snapshots, provider output, credentials or private wording
in logs/diagnostics, or turn candidate derivation into a persistence operation.

The [context research report](https://ampcode.com/artifacts/recognition-correction-context-8e44b82d-b738-42a2-8501-3d8525e20c58)
records evidence and limitations; its access follows the approval thread.
[Johnson et al.](https://www.isca-archive.org/interspeech_2025/johnson25_interspeech.pdf)
study human-corrected examples within a call, while
[Jiang et al.](https://aclanthology.org/2024.lrec-main.341.pdf) study selected
document context. They support considering richer text context, not a proven
optimal anchor, full-passage retention requirement or Voiceitt efficacy claim.
Retention is the owner's design choice, not a result established by those papers.
Preceding-word-first is the approved provisional default, with valid following-word
fallback and following/expanded alternatives available for review and adjustment.
Show exact reusable phrases and independently revalidate each choice. Anchors
satisfy the current nonempty reusable mapping representation, not edit location;
exact identities/ranges/validated operations locate edits. They establish neither
semantic applicability nor an optimal permanent reuse design. Retaining Original
selects no future retrieval method or context window.

### Passage lifecycle and saved-item authorization

**Finalized owner policies, 2026-12-02:** Work on one live passage. Replacing the
whole selected Original by dictate/paste is intentionally unprompted, even with
dirty Prepared or identical replacement text. The replacement creates a fresh
passage identity, retires old Prepared/unsaved selections and leaves saved
corrections unchanged. Selection alone does not switch passages. An old-passage
in-flight approval remains immutable and cannot change the new Outgoing.

Other edit-discard warnings remain a long-term capability, on by default and
switchable off via a flag or preference. Exact mechanism/UI is deferred; no
settings screen is required. Cover partial Original edits, Clear, other switches,
explicit regeneration and browser unload where supported. When a warning applies,
cancel preserves exact text, identity and selection before loss; recommend Keep
editing as the safe default. Disabling warnings changes prompting only, never
passage isolation, saved authorization or stale-result protection. Saving/copying
does not itself mean owner edits may be discarded. Every generation/Retry success
and failure path must reject stale revisions rather than overwrite owner wording.
Outgoing is current Prepared exactly, including deliberately empty Prepared.

Persistent draft recovery is deferred for this increment. Unfinished Original,
Prepared, edit history and pending approval payloads stay in memory, not browser
storage or durable recovery records. Crash/completed reload can lose unsaved work;
do not promise no-loss recovery. Read-only committed-approval reconciliation is
distinct from draft recovery and absence of a receipt is not proof of noncommit.

Passage-origin editing, replacement review, cancellation and failed saving leave
the previously active saved correction active until a specifically confirmed
replacement successfully saves. Show that named item's old/proposed mapping,
operation, restriction and scope; never infer a target from equal wording or
replace all matching Observed entries. Ambiguous lineage needs explicit management
target selection or a reviewed distinct mapping. Successful replacement atomically
ends the old authorization and establishes the reviewed revision. Preserve disabled
entries/profile and concurrent management changes. Genuine management editing
still suspends reuse immediately; cancellation leaves old wording disabled.

Freeze the exact selected batch, Original, provenance and replacement confirmation
independently of continued Prepared editing. Identical retry or read-only receipt
lookup resolves uncertainty; altered payloads require new review, never an altered
retry. Historical outcomes cannot reopen stale review or change newer output.

### Retention privacy and backup policy

Inspection, export and transactional deletion cover the exact retained Original
and each mapping's actual source/provenance. Export must use a reconciled
`personal-corrections-export-v2`, not silently change export-v1; legacy snapshots
remain absent, never fabricated. Content-bearing responses are no-store and
rendered as text. Recent lists are bounded summaries; detail retrieves Original.
Never send retained Original/full episode objects to processing or providers.

Deleting an entry/alias removes every affected shared episode, its entire Original,
approval rows and linked events; preview shared-evidence loss and preserve unrelated
current entries. No receipt mirror or content-bearing tombstone may reconstruct
deleted text. Preserve/advance the surviving profile authorization generation even
after its last entry is removed, so a deleted uncertain approval cannot replay as
a fresh save. Deleted UUID receipts are unavailable, not indefinitely idempotent;
never automatically resubmit them. Disablement retains Original. State inheritance,
when separately delivered, must copy/verify the complete correction graph.

**Owner-selected backup policy:** protected managed backups retain corrections and
Original for a default 30 days, configurable through the private configuration
file. Live deletion does not immediately delete every backup copy; deleted wording
may remain until expiry. User-created exports remain outside managed deletion.
Protection, override scope/allowlists, legacy deadlines, expiry while stopped and
deletion-safe restore must be specified and verified before activation. Restore
must not silently reactivate deleted corrections. The subsequently approved
[managed backup mechanisms](managed-backups.md) define frozen creation-based
deadlines, `LOCAL_TEXT_MANAGED_BACKUP_RETENTION_DAYS`, a text-free deletion journal
with a persistent generation floor, hourly logged-in/awake maintenance and
preserve/refuse handling for unknown legacy holdings. Copy/restore or default
changes cannot extend existing deadlines. Operational setup and #212 combined
acceptance remain separately gated. Do not introduce hidden private-text audit
copies or claim physical SQLite free-page/WAL erasure. This policy supersedes older undecided
omit/purge/retain alternatives below, not ADR-0003's separate history contract.

### Retained invariants and open implementation decisions

Preserve source provenance, exact passage/revision binding, stale/late-response
protection and no overwrite of owner edits by generation or Retry. Manual
candidate derivation is provider-free and writes nothing. Opening Prepared
does not authorize unrelated generated differences as Personal Corrections.
Save remains explicit, owner-scoped, bounded, revision-checked and atomic;
management edits still suspend reuse. History is not reuse authorization.
Cleanup independence, migration refusal, no startup migrations, deletion/export,
backup and activation boundaries are unchanged.

**Selected engineering contracts, not delivered features:** the shared limits,
v3 API/receipts and pending-v2 cutover are specified in
[Prepared engineering contracts](#prepared-engineering-contracts). These supersede
the earlier recommendations and conflicting v2-only clauses below for the new
workflow. They close design choices, not implementation or performance acceptance.

- #209/#210/#224 implement the same bounded evidence and comparison rules;
  #209 retains independent isolated-mapping validation, #210 owns volatile
  operation/occurrence lineage, and #224 owns durable approval/receipt boundaries.
- #224 uses per-episode Original, per-mapping provenance, exact retry and additive
  migration preserving populated v2. No new v2 writes after cutover; committed
  v2 receipts remain readable. Startup never migrates, clears, seeds or backfills.
- #210 owns warning configuration detail, editor/source lineage, anchor controls,
  empty Outgoing, passage guards and named replacement confirmation. #211 owns
  read-only recent/detail recovery, not draft persistence or replacement writes.
  Validate desktop keyboard/noncolor semantics, both link directions and zero-width
  removals in production under separately authorized verification.
- #135 owns inspectable Original, export-v2 and shared-evidence deletion closure;
  #134 owns backup protection/expiry/configuration and deletion-safe restore.
  These are ordinary-use activation prerequisites, not work implied complete by
  #209. Any newly required product/privacy policy needs explicit owner approval.

### Issue ownership and acceptance adaptation

[#209](https://github.com/dmclark/sayloom/issues/209) retains independent backend
derivation/approval validation; it does not settle anchor preference or editor
comparison logic. [#210](https://github.com/dmclark/sayloom/issues/210) owns browser
reconciliation to the unified Prepared interaction and optional mixed saving.
[#211](https://github.com/dmclark/sayloom/issues/211) retains read-only approval
recovery. [#224](https://github.com/dmclark/sayloom/issues/224) owns the new backend
Original/provenance/replacement contract and migration/cutover gates; #210/#211
depend on its shared contract, not completion of #209 alone.
[#212](https://github.com/dmclark/sayloom/issues/212) must verify the replacement
contract after #210/#211/#224, not preservation of the superseded two entry paths.
[#135](https://github.com/dmclark/sayloom/issues/135) and
[#134](https://github.com/dmclark/sayloom/issues/134) retain privacy/backup closure;
[#188](https://github.com/dmclark/sayloom/issues/188) retains broader activation
sequencing, including the independent history boundary. No historical umbrella
or inheritance work is resumed by these dependencies.

Later separately authorized acceptance must cover whole-passage entry with and
without current Prepared, direct editing, both link directions, explicit
acceptance versus saving, checked defaults versus unresolved findings, selected
only mixed saving, unchecking without undo, safe failure/retry and exact Outgoing.
Include repeated wording, neighboring unselected repairs and stale/late results.
Also verify manual intent designation/style exclusion, generated unchecked
defaults, exact empty Outgoing, same-text select-all passage replacement without
warning, default-on/disabled other warnings, volatile-draft loss boundaries,
active-until-success replacement versus management suspension, 100,000/100,001
Original bounds, Unicode/newlines, exact/altered snapshot retries, replacement
races/rollback and populated-v2 preservation. #212 records #134/#135 operational
and privacy prerequisites separately from affected-feature acceptance.
Resolve the open production decisions before claiming their acceptance; prototype
checks do not establish production conformance or efficacy. No application code,
operations, private-data access, provider calls or activation is authorized by
this documentation/tracker reconciliation.

### Prepared engineering contracts

**Selected engineering design, 2026-12-02:** the following contracts are for
separately authorized implementation. They do not reopen owner policies, resume
#209 WIP, establish runtime feasibility or authorize migration/activation. The
existing implementation is v2; the names and limits below describe its successor.

#### Comparison and evidence limits

Keep two comparisons: frozen Original → starting Prepared for generated changes,
and starting → current Prepared for net owner edits. Original-seeded Prepared has
no generated differences. Do not attribute generated wording to manual intent.
Each of the three transient strings is at most 100,000 Unicode code points;
exceeding a comparison limit leaves editing/copying available without truncating
the passage or pretending that no changes exist.

| Boundary | Initial hard limit and behavior |
| --- | --- |
| Candidate evidence | At most 64 connected regions and 64 occurrence records per request; no unbounded keystroke log. Excess regions remain visibly unreviewed; submit a bounded subset explicitly, never silently drop selected work. |
| Local alignment | Each side of a region is at most 2,048 code points and 256 lexical tokens. Guard before alignment. Use bounded token dynamic programming with forward/reverse ambiguity checks; at most 65,536 token-pair cells per pass, 2,097,152 cells summed over **all** passes/validations in one request. Stop before exceeding the budget. No unrestricted whole-passage SequenceMatcher fallback. |
| Editor lineage | At most 256 volatile splice/Undo transactions and 64 live connected evidence regions. Compact to base-coordinate ranges, not intermediate full texts. On capacity loss retire affected save evidence/selection and saved-item links; preserve current Prepared. Native Undo outside retained lineage is editable but cannot revive authorization. |
| Approval | 1–20 visibly grouped mappings and at most 64 selected occurrence references in total; each occurrence belongs to exactly one mapping. No truncation to fit. |
| Text fields | Reusable phrase sides 1–200 code points; per-mapping restriction and optional episode sentences at most 500 each. Exact Original 0–100,000 code points; no strip/normalization. |
| Identifiers and offsets | Canonical lowercase UUID strings, optional identifiers null when unavailable; revisions/generations JSON-safe integers 0–2^53−1, entry revisions 1–2^53−1. Offsets are half-open code-point positions 0–100,000, checked against the named layer; phrase-local spans are 0–200. No UTF-16 offsets on the wire. |

Linear scanning of the three complete strings for validation and captured-splice
reconstruction is allowed. Alignment is local only. Regions derive from checked
splices or bound generation/finding locations; absent reliable locations, only
a whole region within these limits may use fallback alignment. A large whole
paste or unlocated generated result is not silently divided by matching repeated
substrings. Return `comparison_limit` or `ambiguous_location` for affected regions,
retain any independently validated regions, and require renewed review after
narrowing. A previous selection never survives a limit/ambiguity failure merely
because wording matches. Snapshot saving still requires whole Original.

The cell limits are a deterministic work envelope, **not measured latency**.
#209/#210/#224 must share counting semantics, including reverse and phrase
validation passes; #212 must exercise repetitive maximum-size inputs and worker/
server responsiveness on the actual stack. Run browser alignment off the main
editing path, coalesce to one active/latest request, and discard stale responses.
Abort is an optimization, not the revision guard. Cleanup's unrelated alignment
behavior is not changed by this correction-route contract.

#### Source, occurrence and saved-item lineage

The common `binding` contains `review_id`, `passage_id`, `original_revision`,
`prepared_id`, `prepared_generation`, `prepared_revision` and `base_kind`
(`generated` or `original_seed`). Revisions never rewind on Undo or equal text;
new whole-Original replacement always creates a new passage identity. A candidate
response echoes the entire binding, application instance and authorization
generation. Starting Prepared is revision zero within its prepared ID/generation;
current revision advances from zero. Original source revision equals the binding's
Original revision; accepted source revision names its pre-application Prepared
revision. Never round or wrap counters on the JavaScript boundary. Only an exact
live binding can change current browser review state.

Each occurrence has `occurrence_id`, `source_layer` (`original`,
`starting_prepared`, `accepted_source`), `source_revision`, absolute
`source_range` and `current_range`, plus `provenance` (`manual`, `generated`,
`accepted_suggestion`, `mixed`) and `intent` (`recognition`, `style_only`,
`unresolved`). Generated sources locate Original, net manual/mixed sources locate
starting Prepared. An accepted suggestion records its pre-application revision,
`finding_id` and `alternative_id` and a transient `accepted_source_text` (at most
200 code points) equal to its exact reusable before phrase; its captured splice
must reconstruct current wording in that region. Generated/mixed ancestry may
include one generation request UUID and one accepted finding/alternative pair;
additional or uncertain ancestry becomes unresolved, not an invented history.
No provider response, explanation or arbitrary metadata object is carried.

Candidate requests validate source slices against their declared full layer, or
the bounded accepted source and checked splice. Region evidence consists of
source/current ranges and compact composed splices (at most 64 total), each with
source/current ranges; replacement text is sliced from current Prepared, not
duplicated as a keystroke log. Validate order, unaffected gaps and reconstruction
against the supplied layers. Accepted-source evidence also binds its current
region; the server verifies consistency, not that a browser action or speech
actually occurred. Splice history stays volatile and is not approval authority.

Disjoint splices transform ranges while preserving occurrence identity. Touching
a change, anchor or approval-bearing wording invalidates selection and replaces
the candidate revision; boundary insertion at a zero-width location is overlap.
Compose connected edits against the base; split only across independently
unchanged boundaries. Repeated/moved/ambiguous overlaps remain unsaveable. Undo
to base removes the net candidate; Redo cannot resurrect selection. A generated
intermediate is never independently approved by selecting its edited descendant.

Before Save, group only exact-equal mapping fields (operation, both phrases,
spans, restriction and replacement target/confirmation), keeping first display
order and every occurrence reference. Per-occurrence provenance remains distinct.
Normalized-equivalent but differently displayed mappings require an explicit
representation choice, not renderer deduplication. Source ranges locate reusable
phrases; current ranges locate their resulting phrases, including zero-width
change spans. Anchors cannot cross **any** neighboring change, selected or not.
The server independently validates isolated operations, exact separators,
nonempty phrases and adjacent anchors; intent designation alone cannot bypass it.

A successful current receipt may attach `(approval_id, mapping ordinal, entry_id,
saved_entry_revision)` to the exact selected occurrences. Later contiguous edits
may carry that named ancestor solely as a replacement proposal, never as current
authorization or checked selection. Disjoint edits preserve the link; merged,
split, multi-target or lost lineage clears automatic targeting. Equal wording,
normalization keys and historical recovery never create a saved-item link.
Replacement always requires a fresh exact old/proposed preview and confirmation.

#### Versioned API and transport

Use `personal-correction-v3` on the existing provider-free
`POST /api/personal-corrections/candidates` and `POST /api/personal-corrections/episodes`.
Strict schemas reject unknown fields, duplicate JSON keys, wrong types and excess
lists. Candidate input contains `correction_contract_version`, the common
`binding`, `original_text`, `starting_prepared_text`, `current_prepared_text`,
bounded regions/occurrences and requested phrase ranges. Candidate output contains
binding/preconditions, ordered eligible or explained-unsaveable candidates and
`comparison_status` (`complete`, `partial`, `limit`, `ambiguous`); it is not an
authorization token. Partial results must identify unreviewed regions explicitly.
Candidate derivation writes nothing, needs no prompt/provider and retains no cache.

Save input contains `approval_id`, version, `source_mode=user_confirmed`,
`application_instance_id`, `expected_authorization_generation`, the common binding,
exact `original_text`, optional episode sentences and ordered `mappings`.
Each mapping contains operation, exact reusable phrases, phrase-local change
spans, its own `applicability_context`, ordered occurrence metadata above, and
optional `replacement`. Only recognition-designated, independently valid mappings
are admitted. No confirmation ID, global source kind, full Prepared, splice log
or accepted-source text is saved. Approval validates the bounded phrases again;
Original-layer ranges can also be checked against retained Original. Other source
ranges are labeled client-declared historical metadata, not independently
reconstructable full Prepared or proof that all browser differences were reviewed.
Candidate validation plus live UI guards establish source consistency; do not
invent signed review tokens or durable drafts to overstate server guarantees.

For `replacement`, require `replace_entry_id`, `expected_entry_revision` and
`confirmed_old` containing operation, exact phrases, restriction and enabled
state. The containing mapping is the exact confirmed proposal; no second proposed
copy. Scope is the named entry only. Null replacement means new/equivalent mapping,
never inferred mutation. Existing equivalent disabled entries/profile stay disabled.

Candidate/save routes accept uncompressed UTF-8 JSON only, at most 4 MiB
(4,194,304 bytes) of actual body, enforced while streaming **before** buffering/
JSON parsing regardless of Content-Length. Reject unsupported Content-Encoding;
check declared oversize early but also count actual/chunked bytes. Do not widen
unrelated routes. Within that cap, non-passage JSON (serialize compactly with
ASCII escaping and replace the three passage strings with empty strings) is at
most 512 KiB; apply the same envelope bound to Save with its one Original field.
No arbitrary strings/objects beyond the bounded schema are allowed.

Three 100,000-code-point strings cost at most 3,600,000 bytes under maximal
12-byte escaped astral encoding. Adding the 524,288-byte non-passage allowance
gives 4,124,288 bytes, below 4 MiB (empty-string quotes are already in the
allowance). Thus a compact conforming client can represent the maximum text
envelope; extra wire whitespace/escaping can still cause 413. This arithmetic
does not prove parser memory, HTTP chunking or latency feasibility. Validate
real transport enforcement and schema-generated worst cases before delivery.

Snapshot/transient validators reject surrogate code points, NUL and C0/C1
controls except tab, LF and CR; preserve all other code points and whitespace.
Phrase/restriction validators retain their stricter existing rules. Offsets refer
to the captured browser field value, not pre-browser newline bytes. Reject rather
than normalize a mismatch. All content/error responses are no-store; validation
errors must omit submitted values, private text, digests and raw parser errors.
Use safe 413 `request_too_large`, 422 `invalid_review`, 409
`personal_correction_version_conflict` / `approval_payload_changed` /
`authorization_changed` / `replacement_conflict`, and 503
`personal_correction_save_unavailable` with outcome unknown when commit cannot be
established. No error clears Prepared, implicitly retries or creates a new UUID.

#### Receipt, constraints and transaction

Use one exact Original snapshot on `PersonalCorrectionEpisode`, not a shared
snapshot table or content-bearing receipt mirror. Store v3 binding fields on the
episode; store restriction, provenance/occurrence metadata, saved entry revision
and replacement confirmation on its ordered mappings. Bounded occurrence metadata
may be strict versioned JSON on each mapping; no occurrence-text archive or
unbounded ancestry table. Historical mappings retain their exact approved wording
when a current entry/alias is revised.

Database checks require v3 Original present and within bounds (empty is distinct
from null), required bindings/generations, valid enums, 1–20 mapping ordinals,
phrase/spans/source range bounds and paired replacement fields. JSON validity/type/
list bounds and parent-v3 required fields need insert triggers where CHECK cannot
inspect the parent. Extend immutable episode/mapping UPDATE triggers to v3,
including moving rows between versions; privacy DELETE remains possible.
Keep owner-scoped approval uniqueness, owner-consistent entry/alias/episode foreign
keys and restriction-sensitive mapping uniqueness. Store validation enforces
contiguous order, total occurrence bound/unique IDs, grouping and count at least
one before commit; the transactional store is the only supported writer.
UUID syntax, Unicode validity, exact reconstruction and lexical meaning of spans
are HTTP **and store** checks, not claims a SQL length check proves them.

Under the existing `BEGIN IMMEDIATE` reservation:

1. Validate bounded v3 input at the store boundary. Look up owner/approval UUID.
   Compare the complete canonical approval, including exact Original, bindings,
   instance/expected generation, ordered mappings/occurrences, provenance,
   restrictions, optional sentences and replacement confirmations. Object-key
   order/JSON escaping are irrelevant; array order and all string code points
   are significant. Optional omitted fields become null; only a blank restriction
   normalizes to null, before review/freeze. Never compare normalization keys or
   a digest instead of approved text. Exact committed retry returns its receipt
   before current instance/generation/target checks; altered payload conflicts.
2. For a new UUID, check instance and profile generation, all isolated mappings,
   target owner/revision/confirmed old values, duplicate targets and identity
   collisions. No automatic latest-revision retry. An identity held by another
   entry conflicts, even when that entry is disabled. Never merge/delete it.
3. Insert Original and ordered evidence; create/equivalently reference new entries
   or update only named replacement entries and their single current alias in
   place. Preserve alias IDs and historical links; refuse unsupported multi-alias
   targets rather than run legacy delete-all-aliases logic. Advance replaced entry
   revision; preserve entry/profile disablement. Increment profile authorization
   generation once per transaction containing replacements, not once per row.
4. Append existing `alias_observed` capture events and commit everything together.
   Any failure, including snapshot insertion or later replacement, rolls back the
   entire batch. Retain no snapshot on failure and emit no processing-use event.

The v3 receipt contains `receipt_version=personal-correction-receipt-v3`, immutable
`approval` (the canonical submitted fields plus episode ID/time and per-mapping
ordinal, entry/alias IDs and `saved_entry_revision`), and separate mutable
`profile`/`corrections`. Do not use current rows to reconstruct historical approval
or fill its saved revision. Exact retry means identical historical `approval`, not
byte-identical current-state fields after later management changes. Return 201 on
first commit and 200 on exact committed replay. Owner-scoped UUID detail returns
the same versioned historical serializer, independently of current instance.

`GET /api/personal-corrections/episodes` supplies recent summaries with `limit`
1–50 (default 20), ordered newest-first by `(created_at, episode_id)` and a strict
content-free keyset cursor. Summaries contain IDs/time/version/mapping count and
snapshot availability only, never Original/phrases. Detail uses the existing UUID
route; v1/v2 fields unavailable historically stay absent, not fabricated. Missing/
deleted detail returns safe 404 approval-not-available, not proof of noncommit.
Reads use one transaction and write nothing; #211 renders text/no-store, never
restores a stale editor or attaches links to newer work. #135 includes this exact
graph in export-v2 and shared-evidence deletion; no duplicate detail API is needed.

#### Additive migration and pending-v2 cutover

Add a forward revision after `0007_personal_corrections_v2`; preserve every
populated v2 entry, alias, episode, mapping, event, ID, timestamp, generation and
disabled state. New nullable columns remain null on legacy rows. Do not fabricate
Original, provenance or historical saved-entry revisions from current entries.
Keep existing v2 receipt serialization unchanged, including its absence of new
fields; v1 remains readable as legacy detail/export where representable, not a
newly invented v2 receipt. Update readiness revision only with matching code;
ordinary startup never migrates. The older pre-0007 content refusal still applies.
Downgrade refuses if any v3 episode or other v3-only authorization/metadata would
be lost, before dropping anything; no discard-Original downgrade option.

**Cutover choice: no new v2 writes, with read-only pending reconciliation.**
Before separately authorized cutover, drain live v2 saves while the old runtime
is available: stop initiating saves and let known in-flight outcomes settle.
This is a precondition, not permission to clear drafts or claim all clients were
found. Interrupted/unknown pending v2 requests remain possible and are handled:

- Existing committed owner/UUID + exact validated v2 payload: return unchanged v2
  historical receipt, even from an old instance. Changed same-ID payload conflicts.
- UUID absent after cutover: return 409 version conflict with explicit reload and
  read-only UUID/recent lookup guidance, **without any write**. Absence means
  unavailable here, not proof no save ever happened. Candidate v1/v2 and new legacy
  write paths also return version conflict; no compatibility bypass.
- Never convert a pending v2 request into v3, infer Original from it, or resend it
  under a new UUID automatically. A fresh v3 save requires current full review and
  Original. Reload may lose volatile drafts; no new durable recovery is introduced.
- Duplicate requests straddling the switch serialize on the database writer:
  either old v2 committed before cutover and is reconciled, or the new runtime
  rejects an absent UUID. Quiesce the old writer before changing readiness/schema;
  never run mismatched old/new writers concurrently. Migration execution, stopping
  runtimes and release operations remain separately authorized, not runbook actions
  executed by this design.

#### Discriminating future acceptance

These are synthetic mechanics/contract checks, not reusable owner repair examples
or efficacy evidence. Recognition-intent fixtures must distinguish intended-text
recovery (including correctly spelled substitutions/additions/removals) from
deliberate style rewrites and unchanged preservation controls; spelling-only cases
do not cover the product goal.

- At each region/token/cell/list/body boundary and one beyond, reject before
  excess work; repetitive 100,000-code-point passages remain editable/copyable.
  Count every reverse/local validation pass; do not return an empty success after
  budget exhaustion. Exercise chunked/no/false Content-Length and escaped astral
  JSON, not only ordinary UTF-8. No raw validation input appears in errors/logs.
- Generated edit in A plus manual edit of the second repeated phrase in B:
  selection saves only B with truthful layer, no substring relocation. Test
  touching anchors, zero-width boundaries, IME, Undo outside retained history,
  mixed ancestry, 64/65 occurrences and normalized-but-not-exact grouping conflicts.
- Freeze Save, then edit or replace Original with identical text: receipt remains
  historical, editor stays usable, no saved-item link moves to the new revision.
  Saved ancestor with two possible targets requires explicit choice; no inference.
- Same UUID with changed Original whitespace, provenance, occurrence order,
  restriction or confirmed target conflicts; reordered JSON keys/escaping do not.
  Exact retry after replacement/disable/restart returns the same historical
  approval and separately current state, never re-enabling or reverting entries.
- Two replacements of one target, another-entry identity collision and concurrent
  disable/delete/edit fail the entire mixed batch. Failure after Original or first
  replacement leaves zero partial snapshot/entry/event changes. Historical alias
  links and disabled state survive a successful revision.
- Populated v2, disabled-profile-only and empty-store upgrade; exact v2 pending
  committed retry versus absent/altered retry after cutover; no fabricated legacy
  fields or new v2 write. Deleted UUID plus retained generation cannot replay as
  a fresh save. Lossy downgrade refuses; startup is readiness-only.

No tests or transport/performance runs have established these outcomes yet.
#212 verifies combined affected acceptance after the owners' individual checks;
#135 privacy closure, #134 backup mechanisms and #188 saved-correction/history
activation sequencing remain independent gates. Warning configuration and
production accessibility remain #210 implementation details. Any new policy or
retention requirement must return to the owner, not be inferred from these limits.

## Approved bounded inspection-first contract

### Scope and precedence

The approved contribution combines explicit Original-first review/save,
contextual cross-session reuse and complete management/privacy boundaries for
replacements and anchored additions/removals. It does not require broader
automatic Smart completion or a separate effectiveness assessment. Storage,
retrieval or extra highlights alone do not complete the contribution.

This section governs the selected contribution where older generated-result
state machines, replacement-only schema/API/events or Smart-only assessment
references below differ, except where the later
[Prepared editing amendment](#approved-prepared-editing-workflow) replaces the
interaction. No historical issue graph, build prompt or assessment is activated.

### Original-bound review and independent save (earlier entry design)

The December 2 amendment replaces this selected-Original entry and its unchecked
defaults, not the independent explicit-save, bounded-field or anchor safeguards.

Separate review starts from a nonempty selection in current Original. Freeze
exact Original, draft revision, selection offsets and selected Observed wording.
It works without a finding, successful processing result or Prepared, including
with preparation Off. The owner supplies Intended wording or explicitly adopts
and may edit an offered alternative. A finding alone supplies no Intended.

Show source, individual operation, reusable before/intended pair, applicability
restriction and all optional durable sentence text. Selections start unchecked;
one Save selected approves 1–20 selected mappings atomically. Bound each reusable
phrase side to 200 Unicode code points, applicability text to 500 and each
optional containing sentence to 500. Sentence previews are independently
editable/removable; never silently truncate or retain surrounding documents.

An addition/removal needs a reviewed, nonempty before/intended phrase pair with
enough unchanged wording to anchor the change. Review may expand the selection
within frozen Original, visibly showing the expanded Observed pair. Store the
individual operation separately from its reusable anchored pair. No empty
trigger, context-free insertion or delete-everywhere rule is saveable for reuse.

Saving does not apply wording, regenerate, confirm Prepared, change Outgoing,
copy or deliver. Inspection, editing, alternative application, dismissal and
inaction save no Personal Correction. Existing Prepared and retained Smart
review paths identify their own before/after sources and share this explicit
approval boundary. Applying wording first changes Original and requires a newly
bound review, not relocation of an obsolete one.

### Identity, authorization and transaction semantics

Equivalent mappings share owner, operation, normalized reusable before/intended
pair and the same approved restriction. Intended term alone is not identity.
Differing restriction text remains separate; do not infer semantic equivalence,
merge meanings, overwrite another mapping or broaden authorization silently.
Preserve exact approved display text, operation, provenance, revisions and
episode/history links for every repair type.

First approved save creates an enabled profile only if absent. Respect existing
global disablement. Saving an equivalent disabled mapping does not silently
re-enable it; show its state and require explicit re-enable. Adapt or retire
direct-create paths that bypass reviewed approval.

Original-first review has manual provenance and no processing prompt. Bind it
to frozen Original/selection and review identity, not Prepared. Settings alone
do not invalidate owner-supplied wording; revalidate an offered alternative
before adoption. Original edits, Clear/new passage, replacement even with
identical text, another review, reload/restart or a conflicting management
revision invalidate review. Never revive validity by text equality or searching
for another occurrence. Stale responses cannot reopen review or alter output.

Save is one transaction with an approval ID and immutable selected payload.
Same-ID/same-payload retries return the committed outcome; changed payloads
conflict. Validation/transaction failure leaves no partial batch. Management
writes are owner-scoped and revision-checked; conflicts preserve newer state.

An edit after an explicitly authorized Save is sent cannot reliably reverse a
server commit. Retire stale browser effects without claiming rollback. Make
the exact approval outcome reconcilable in management; do not resave altered
content under the same approval ID. Reload loses unsaved review, not a committed
mapping. Save failure never triggers provider retries.

### Contextual influence in automatic preparation

Server-owned retrieval supplies only matched, enabled, approved mappings to
the single automatic preparation request as typed untrusted evidence under
`preparation-v1` ([#234](https://github.com/dmclark/sayloom/issues/234)). Add no model pass,
detector service, provider choice, request stream or automatic retry. Public
callers do not supply profile rows or owner IDs. Original-first review/save
does not require provider availability.

This supersedes the earlier Smart-only retrieval boundary for this increment.
Legacy Off/Conservative/Smart values cannot select another preparation policy.
The fixed policy permits least-change spelling and passage-supported recognition
repairs, abstains when meanings compete and applies stronger caution to
consequential wording. Mechanical lexical budgets do not establish semantic correctness.

Retain exact NFKC/apostrophe/casefold/whitespace normalization, lexical boundaries,
significant punctuation, deterministic ordering, duplicate handling and the
50-unique-mapping bound. Addition/removal retrieval matches approved anchored
before wording. Overflow or retrieval failure omits the entire mapping set,
exposes a content-free diagnostic and preserves usable processing/Original.

Supply only reusable before/intended pairs, operations and approved restrictions.
Historical sentences, occurrence history/counts, unrelated mappings, local IDs
and exports never enter assistance. Judge applicability using current draft,
approved restriction and selected Writing domain where available; do not invent
a domain or require a new domain UI for this slice.

A trigger match alone justifies neither warning nor replacement. Require
passage-supported recognition concern; preserve literal, contradictory,
inappropriate, already-correct or unresolved ambiguous wording. Counts, recency
and retrieval order cannot choose intent. Independent qualified findings may
remain when a mapping is inapplicable. Findings may have no replacement and
remain hypotheses, not verified speech.

Retain the findings contract's limits, statuses, independently validated
code-point spans and explicit chosen-alternative application at the bound
Prepared occurrence. Automatic changes retain PRODUCT.md's stricter
eligibility and complete lexical-change visibility. Keep CART clean, Outgoing
exact and manual editing/copying/delivery uninterrupted.

Track mapping/profile revisions in request-local state. Edit initiation,
disablement, revision or deletion retires outstanding mapping-bearing results
and actionable suggestions; later processing uses current authorized state.
Do not guess how to subtract a mapping's influence from a mixed result.
Management itself never regenerates or rewrites current Prepared.

### Complete management and separate history boundaries

One management area exposes all durable mapping fields, anchors, restrictions,
enabled state, revisions and linked bounded episodes/minimized history.
Beginning an edit persistently suspends reuse; cancellation leaves old wording
disabled. Reviewed Save authorizes revised wording; explicit re-enable restores
unchanged authorization only. Ordinary edits must not silently delete historical
evidence by replacing all alias rows.

Retain the hard-delete cascade, including shared linked episodes and their
sentence evidence, without deleting unrelated surviving entries. Disclose lost
shared history before confirmation. Alias deletion follows the same rule at
alias scope. UI deletion is current-state live-database deletion; registered-state
purge is a separate preview-and-confirm administration action. Do not scan
unregistered locations or remove user exports silently.

Download private export is a coherent versioned snapshot supporting every
operation/restriction and minimized history, with no server-managed copy.
Import stays deferred. Keep local ownership, no-store responses, privacy-safe
errors/logs, credential separation and independent development states. Start
later migration design from verified current schema, not the retained 0003
reference; normal startup never migrates or seeds. New-state inheritance remains
later work after Personal Corrections, with no backfill or synchronization.

Distinguish trigger observed, mapping supplied and intended repair produced
for all operations. Inspection supply is not a produced repair; explicit
application is a user action, not proof of correctness or mapping causation.
Exact revised event names remain technical design. Add no raw model output,
efficacy feedback or content-rich activity capture to these minimized events.

The later Prepared amendment selects protected backups with a configurable
30-day default. #134 must specify/verify protection, expiry and deletion-safe
restore before ordinary-use activation; live deletion can leave backup copies
until expiry. ADR-0003's restore-safe activity-history deletion is separate.

Prospective activity history and accessible review remain separately contracted
obligations. Before saved-correction activation, decide explicitly whether an
approved warned interim route applies or history must arrive first; #197's
exception alone does not answer this. No recording, prior-passage reuse,
historical import, research reuse, training, Google access or capture expansion
is selected. These decisions do not block isolated engineering after separate
authorization.

### Verification and later increment boundary

Later authorized work must verify explicit/no-write boundaries, all anchored
operations, coexistence, atomic retries/conflicts, contextual influence and
abstention, cross-session persistence, Cleanup isolation, management/deletion/
export, late results, Prepared/CART and the applicable backup policy. Use
isolated synthetic data and the normal HTTP-to-browser path with inspected
desktop interactions. These are correctness/privacy/operational checks, not a
mandatory effectiveness study or evidence of verified speech.

The recommended first increment is provider-free Original-selected manual
review/save, now covered by the [owner-approved technical design](#approved-provider-free-original-reviewsave-technical-design).
Its anchored representation and distinct-restriction identity are settled for
that increment; do not present a replacement-only model as complete delivery.
This increment alone establishes neither contextual contribution nor
management/privacy completion. No build
work is selected. Real-data activation, operations and Git delivery retain
their separate authorization boundaries. Browser acceptance remains deferred
and unpassed, not a prerequisite to agreeing this contract.

## Approved provider-free Original review/save technical design

**December 2 supersession:** This earlier increment remains technical provenance
for bounded representation, validation, immutable approvals and recovery. The
[Prepared amendment](#approved-prepared-editing-workflow) replaces its two browser
entry paths and confirmation/unchecked-default clauses, including acceptance
references below. Do not implement the superseded interaction literally.

**Status: owner-approved technical design; no build work selected.** The owner
approved the revised design in the [design and approval thread](https://ampcode.com/threads/T-21f6b7a5-3d3b-4c43-bdea-dbaa9b59dcc6),
without authorizing publication or implementation. The later document-preparation
authorization permits local edits for review only, not commit, push, publication,
migration execution, private-data access or runtime activation.

**Verified design baseline:** [PR #202's merge commit](https://github.com/dmclark/sayloom/commit/177079420f0093afe0e2bc86f598438627435739).
The approved bounded contract above, PRODUCT.md and ADR-0002 govern product
behavior. This section owns the first increment's technical choices where
retained schema, API, capture, event, migration and acceptance references below
differ. It does not settle broader contextual reuse or management/history design.

### Outcome and scope

The owner can select current Original wording, supply Intended wording, inspect
individual changes and explicitly save selected Personal Corrections. This works
with preparation Off, without Prepared, without a finding and without a provider
request.

Saving does not apply wording, regenerate, confirm Prepared, change Outgoing,
copy or deliver. It authorizes approved mappings for later contextual reuse,
but this increment does not implement that reuse.

Included:

- Original-selected manual review, with replacements and anchored additions/removals.
- Atomic approval of 1–20 selected mappings.
- Restriction-sensitive identity and independent mapping state.
- Immutable approval outcomes, retries and reconciliation.
- Read-only inspection of saved fields and approval details.
- Preservation of existing Prepared confirmation and separate saving review.

Excluded:

- Retrieval, prompting, personalized findings or automatic correction.
- Full management editing, deletion, export or registered-state purge.
- Activity-history recording, prior-passage reuse or inheritance.
- Provider changes, efficacy studies and ordinary-use activation.

The read-only management surface serves this isolated engineering increment,
not the complete approved contribution.

### Individual changes and reusable phrases

Use these names consistently in the UI, API and domain records:

| Field | Meaning |
| --- | --- |
| `operation` | `replacement`, `addition` or `removal`. |
| `reusable_before_text` | Nonempty approved phrase that becomes the future trigger. |
| `reusable_intended_text` | Nonempty approved intended phrase, retaining any unchanged anchor. |
| `before_change_span` | Individual changed range within the reusable before phrase. |
| `after_change_span` | Corresponding range within the reusable intended phrase. |

Changed wording is obtained from the spans; no second stored text copy is needed.

| Operation | Individual before change | Individual after change |
| --- | --- | --- |
| Replacement | Nonempty | Nonempty |
| Addition | Empty | Nonempty |
| Removal | Nonempty | Empty |

A removal has empty individual after wording, not an empty reusable intended
phrase. The latter retains unchanged anchor wording. All spans are half-open
Unicode code-point ranges and must slice their corresponding phrase exactly.
The server independently validates the operation; submitted spans do not
establish its classification.

### Opening and editing Original review (superseded interaction)

Retained for the earlier increment's provenance. Implement the unified
[Prepared workflow](#approved-prepared-editing-workflow), not a second editor
or Original-footer path. Bounds and renewed review of changed durable fields
remain applicable; initial eligible selections now default checked.

A desktop-accessible **Review for Personal Corrections** action requires a
nonempty selection in current Original. Before focus moves, capture in browser
memory passage identity, draft revision, exact frozen Original, initial selection
offsets and selected wording, and a new review identity.

The review labels its source **Selected Original**. Intended begins empty; the
owner supplies it. An explicitly adopted, already available alternative may
populate it only after its occurrence and revision are revalidated. Adoption
makes no provider request.

Empty Intended is valid input for proposing a removal. It becomes saveable only
after a nonempty reusable anchored pair is established.

Derive ordered candidates using the existing lexical-operation vocabulary. Each
candidate shows the individual operation and changed wording, reusable before
and intended phrases, any expansion beyond the initial selection, and a
selection checkbox, initially unchecked.

Use one applicability restriction for the selected batch, matching the existing
approval surface. Separate approvals can save different restrictions.
Per-candidate restriction editing is deferred. Optional Observed and Intended
sentences are episode-level fields; each can be independently edited or removed.

Editing a candidate unchecks that candidate. Changing the shared restriction or
sentence fields unchecks all candidates. Saving requires explicit selection
after those changes. More than 20 candidates may remain visible, but only 1–20
may be selected. Never silently save or discard a prefix.

### Constructing and validating anchors

Candidate construction:

1. Compare frozen selected wording with the owner's Intended wording.
2. Use existing ordered lexical alignment to identify individual operations.
3. Construct each candidate independently: its intended phrase contains only
   that operation, not neighboring unselected changes.
4. Preserve exact punctuation and separators. Lexical token spans alone are not
   a complete character-edit script.

For each candidate, the unchanged prefix and suffix surrounding its individual
change must be identical on both sides. Replacing the before-change range with
the after-change wording must reproduce the complete reusable intended phrase
exactly.

For every submitted mapping, the server independently derives lexical changes
from the reusable phrase pair using the existing lexical vocabulary. Require
exactly one lexical change corresponding to the declared operation, valid
change spans locating that repair, exact reconstruction of the intended phrase,
and compliance with the applicable anchor rule. Reject pairs with no lexical
change, mislabeled operations, pairs containing additional lexical changes,
and a purported replacement that merely encloses an addition/removal in
unchanged wording. Submitted spans cannot bypass operation classification.

For an addition/removal, the owner can expand the before range within frozen
Original. Display the expanded phrase before approval. Construct the intended
phrase by applying only the selected individual operation to that expanded
source range. Expansion must not cross another changed range or silently
incorporate another repair.

An addition/removal pair must contain at least one complete unchanged adjacent
lexical token. This is a mechanical minimum, not a claim of sufficient context
in every passage. The owner reviews and explicitly selects the displayed anchor.
If alignment cannot isolate the operation without choosing among ambiguous
locations or incorporating another change, mark it unsaveable and explain that
its source range or Intended wording must be narrowed or adjusted. Do not search
for another occurrence, invent an anchor or relabel the operation. Replacement
candidates require nonempty changed wording on both sides, but no unchanged anchor.

Bounds:

- Each reusable phrase side: at most 200 code points.
- Shared restriction: at most 500 code points.
- Each optional sentence: at most 500 code points.
- Full transient source revisions: retain the existing 100,000-code-point request bound.

Convert browser UTF-16 selection offsets explicitly to and from code-point
offsets. Validate source slices before displaying or approving candidates.
HTML `maxlength` is not authoritative because it counts UTF-16 units. Client
validation must permit otherwise-valid text within the code-point bounds;
server validation remains authoritative. Retain field-specific private-text
and control-character validation. Never silently truncate durable fields.
Over-limit sentence previews must be edited or removed.

### Mapping identity and independent state

One entry represents one reusable mapping. Distinct before phrases do not share
an enable/edit/revision unit merely because their Intended wording matches.
Identity is local owner, operation, normalized reusable before, normalized
reusable intended, and exact approved restriction. Use existing NFKC,
apostrophe, casefold and whitespace normalization for phrase keys. Significant
punctuation remains significant.

Absent or blank-only restrictions become no restriction. Otherwise retain and
compare exact text; do not casefold, paraphrase or infer semantic equivalence.
Each mapping owns its enabled state and revision. Saving or managing another
mapping cannot alter either.

Equivalent saves reuse the mapping and create a new approval episode. Preserve
canonical mapping display text while recording the exact wording approved in
the new episode. Differing restrictions remain distinct. Saving an equivalent
disabled mapping does not re-enable it.

Keep the existing persistence subsystem and episode/event relationships:

- Extend entries with operation and reusable before/intended identity.
- Existing `intended_term` may remain the physical column for intended phrase
  text; domain/API names use `reusable_intended_text`.
- Retain alias rows needed for existing references, without a second independent
  authorization lifecycle. A new entry has one corresponding before-phrase alias.

The approved [#204 migration exception](https://github.com/dmclark/sayloom/issues/204)
replaces legacy splitting and evidence reassignment with refusal when any
correction content exists. It does not invent triggers or convert legacy records.

### Source-specific bindings and API

Extend existing candidate and episode endpoints with `personal-correction-v2`.

**Original selection:** bind review to frozen Original, passage identity, draft
revision, initial selection and expanded source ranges. Candidate derivation
accepts the transient Original snapshot and owner-supplied Intended wording.

**Manual Prepared edit:** the replacement retains exact starting/current
Prepared and Original passage/revision provenance, not a separate confirmation
step. Production binding and comparison details, including Original-seeded entry,
remain open under the December 2 amendment. Do not invent an Original selection
or treat the prototype alignment as validation.

Both variants have a review identity and converge on the same bounded
mapping/approval representation. Preserve their distinct source labels and
invalidation rules.

`POST /api/personal-corrections/candidates` accepts the source-specific binding
and transient text required by that variant. Return echoed review and
source-binding identifiers, candidates, bounded sentence previews, current
authorization generation and running application-instance identity.

Candidate derivation writes nothing. Full revisions remain request-scoped,
with no database retention, request-body logging or echoed private values in
errors. Manual review requires schema/application readiness, not Smart
availability or a processing prompt. Its route must not perform the current
unconditional active-prompt lookup.

`POST /api/personal-corrections/episodes` accepts:

- Approval UUID and review identity.
- Source discriminator and source-specific bounded binding metadata.
- Application-instance identity returned during candidate derivation.
- Manual provenance: `source_mode = user_confirmed`, no processing prompt.
- Expected authorization generation.
- Ordered selected mappings, including individual-change spans.
- Shared restriction and optional approved sentences.

Original-selection binding metadata includes passage/revision and
initial/expanded source offsets. Manual Prepared binding metadata includes the
relevant Prepared binding identities/revisions, with no invented
Original-selection offsets. Approval contains no full Original or Prepared
snapshots in this earlier increment. The later
[retention amendment](#whole-original-retention-with-saved-corrections) requires
the reviewed whole Original to be retained on successful save; its payload and
binding design must be reconciled before implementation. The server validates
bounded representation and transaction preconditions. The browser establishes whether its live passage still matches
the frozen review. Client-supplied metadata is not independent server proof of
the live draft. Responses identify the approval and review concerned; they
cannot authorize reopening stale review.

A committed response contains immutable episode/mapping details and affected
mapping references. Return current mapping/profile state separately from the
immutable historical approval. Add owner-scoped approval-detail lookup and a
bounded, paginated recent-approval list in the existing management area. These
support reload recovery without storing unsaved review in browser storage.
A missing result is not proof that no save ever occurred. All content-bearing
responses use `Cache-Control: no-store`. Errors contain no submitted private wording.

### Atomicity, retries and conflicts

Store immutable approved fields in episode and episode-mapping records:
exact approved wording, restriction and change spans; source-specific binding
metadata; review identity; expected authorization generation; and
application-instance identity. Do not add a duplicate full JSON payload store.
Define canonical serialization of these fields for exact retry comparison.
Compare ordering and exact approved display text. Phrase normalization determines
mapping identity, not permission to alter an approval payload.

Serialize approval writers through SQLite's write-transaction boundary before
reading conflict-sensitive state:

1. Look up the owner-scoped approval UUID.
2. If committed, compare its immutable payload and return that outcome or conflict.
3. For a new approval, validate application-instance identity and authorization generation.
4. Validate all mappings and resolve equivalent identities.
5. Create missing mappings, episode, ordered approval rows and capture events.
6. Commit everything together.

Database uniqueness constraints provide a backstop:

- Same ID and payload: return the committed receipt.
- Same ID with changed payload: HTTP 409, no writes.
- Invalid representation or operation: HTTP 422, no writes.
- Stale instance or conflicting authorization generation: HTTP 409, no writes.
- Transaction failure: roll back the entire batch.
- Lost transport response: outcome unknown until retry or reconciliation.

Resolve an already committed retry before checking the current instance or
generation. Its original instance identity remains part of its immutable
payload. After restart, an identical request can reconcile a commit; changing
its instance identity under the same approval UUID conflicts.

An absent profile is generation zero. First approved save creates an enabled
profile at generation zero only when no profile exists. Preserve existing global
disablement. Every profile toggle or management mutation advances generation
transactionally and uses an expected-generation/revision check. Ordinary new
approvals do not advance it, so unrelated saves do not invalidate one another.
This conservative generation may reject review after an unrelated management
mutation, but cannot overwrite newer state. If first saves race, the serialized
second transaction sees the first profile and preserves its state. No save
resets disablement. Explicit profile enablement cannot create an absent profile;
first approved save remains the creation boundary.

Collapse exact repeated mappings visibly before approval. If
normalized-equivalent candidates have incompatible display/change
representations, require the owner to choose one. Do not choose silently inside
the save transaction.

### Staleness and uncertain saves

An unsent Original review becomes stale after Original editing, Undo/Redo,
Clear or passage replacement; replacement with identical text under a new
passage/revision identity; another review opening; reload or application restart;
or a conflicting management change. Settings alone do not invalidate manual
Intended wording. Prepared review retains its existing source-specific validity
checks.

Late candidate responses cannot reopen dismissed or superseded review. A new
application-instance identity invalidates old unsaved review rather than silently
rebinding it. Once Save is sent:

- Freeze the selected payload and approval UUID.
- Do not permit altered-payload retry under that UUID.
- Subsequent editing retires browser effects but cannot cancel a server commit.
- Late success cannot modify Original, Prepared or Outgoing.
- While review remains current, explicit retry sends the identical approval.
- After reload or staleness, use management reconciliation rather than
  reconstructing an altered approval.

No save failure starts processing or a provider retry.

### Prepared compatibility and legacy writes

The December 2 workflow replaces the confirmation interaction and two separate
browser entry paths. Preserve exact source-validity protections, source labels,
v2 approval safeguards and no implicit saving while adapting the browser; do
not preserve the old unchecked default or confirmation step as requirements.

Retain read access to legacy records, but not a second v1 saving implementation:

- v1 candidate/approval submissions receive a structured version-conflict
  response instructing reload; rejected requests write nothing.
- Existing approvals remain inspectable using their recorded version.
- Do not invent missing historical fields or promise retroactive v2 retry behavior.

Retire direct `POST /entries` creation and remove the direct-add form. Disable
the legacy destructive entry-update path for migrated mappings, including
mappings reused by v2 approval. Protection depends on the mapping and its
evidence links, not merely an episode version. Until reviewed management is
separately delivered, mapping fields are inspectable but not editable through
that legacy path. Global disable/re-enable remains revision-checked;
independent per-mapping management is later work.

### Events and privacy lifecycle

Retain `alias_observed` for explicit capture. It records the before phrase
represented in an explicitly approved capture, at most once per approval/mapping.
It is not a processing encounter, correctness judgment or verified speech.
Do not create `profile_supplied` or `intended_produced` during manual saving.
Capture events commit with approval. No additional feedback or activity-history
capture is introduced.

Only approved bounded wording is durable in this earlier increment, except for
the whole Original required by the later
[retention amendment](#whole-original-retention-with-saved-corrections).
Retain no full Prepared snapshots or raw provider output, credentials in
correction records, or private wording in errors, diagnostics or request logs.
Development-state databases remain independent. Historical sentences never
become future processing evidence.

Future hard deletion must cover private approval fields and shared-episode
consequences. Do not retain hidden receipt copies outside that scope. Deletion
and post-deletion idempotency behavior belong to later management design; this
increment promises neither deletion nor indefinite receipt retention.

### Migration and rollback

Add a forward Alembic migration after verified revision
`0006_confirmed_correction_batches`. Under the approved #204 exception, check
entries, aliases, episodes, episode mappings and events before modifying schema
or data. Any populated guarded table causes a content-free refusal requiring
separately authorized correction-data handling. Preserve the schema revision,
all correction data and unrelated configuration; do not split, convert, clear
or reassign legacy evidence.

For an eligible empty store, introduce operation and complete mapping-identity
constraints, immutable bounded v2 approval fields, source-specific binding
metadata and authorization generation. Preserve owner-scoped foreign keys and
cascades, prompts, targets and settings; create no profile, correction or seed.
A content-free profile alone is eligible: preserve its enablement and initialize
generation to zero, consistent with absent-profile and first-save generation.

Normal startup reports schema readiness only; it never migrates or seeds.
Downgrade refuses when the old schema cannot represent stored mappings
losslessly. Operational backup, export, rollback and migration execution require
separate authorization.

### Acceptance and remaining gates

Later implementation must verify:

- **Independent entry:** preparation Off, no Prepared/finding and unavailable
  provider; zero provider calls.
- **Source variants:** Original selection and manual Prepared review retain
  their own truthful bindings and validity rules.
- **Correct binding:** repeated wording, identical-text passage replacement,
  stale responses and supplementary Unicode.
- **Operations:** server classification rejects mislabeled, no-change and
  multi-change pairs; valid anchored pairs reconstruct exactly.
- **Mixed passages:** selected mappings exclude neighboring unselected repairs.
- **Identity/state:** equivalent phrases reuse one mapping; restrictions
  coexist; siblings have independent state; disabled equivalents remain disabled.
- **Limits:** both sides of code-point limits, including supplementary
  characters; no truncation.
- **Transactions:** concurrent first saves, equivalent saves and management
  races; injected failure leaves no partial records.
- **Receipts:** lost-response retry creates one episode; changed payload
  conflicts; restart allows committed reconciliation but rejects new
  stale-instance approval.
- **Profile creation:** first save creates an enabled profile; an existing
  disabled profile remains disabled.
- **No implicit effects:** opening, editing, dismissing, confirming Prepared,
  copying and delivery save nothing; saving changes no output.
- **Compatibility:** Prepared review works through v2; retired endpoints
  cannot bypass approval or destroy evidence.
- **Migration:** absent and content-free disabled/enabled profiles upgrade without
  seeds or unrelated configuration changes; each populated guarded table causes
  refusal with schema revision and all data unchanged. Incompatible downgrade
  fails; startup never migrates, clears or seeds. Use synthetic isolated stores only.

Use isolated synthetic data through store, HTTP and desktop-browser paths.
Inspect affected review and recovery states. These are engineering checks, not
an efficacy study. Before applicable real-data activation, separately resolve
Personal Corrections backup policy, saved-correction/history activation
sequencing, and remaining management/privacy delivery and acceptance.
#197 browser acceptance remains separately deferred/unpassed and is not a
prerequisite to approving this design. No acceptance is established by design
approval or these local documentation edits.

## Complete-loop design and evidence boundary

The owner confirmed the retained Smart-loop design in [the complete-loop design session](https://ampcode.com/threads/T-01a12c59-2533-768a-810a-3458f41436b1).
The [closed design decision's resolution](https://github.com/dmclark/sayloom/issues/163#issuecomment-6113213278)
is provenance for that scope, not approval of flag-only assistance or runtime
acceptance. PRODUCT.md explicitly extends contextual mapping use to inspection-first
assistance; the approved bounded contract above defines the selected adaptation.
The following Smart-loop requirements retain their broader scope without
making automatic Smart completion a prerequisite for inspection-first delivery.

The contract is **repair → review → explicitly save → contextual reuse**:

- Smart puts inferred wording directly into Prepared. Successful Smart repairs
  can open a separate save review without retyping. Neither **Looks right** nor
  copying/delivery saves a correction.
- Successful Smart repairs, user corrections to Prepared, and valid bound
  Original-edit capture share one explicit save review. It identifies the
  before/after source, previews all durable fields,
  and atomically saves 1–20 selected mappings. Generated changes outside a
  Prepared edit are not proposals from that edit.
- Additions, removals, and replacements all support reuse. An addition/removal
  needs an explicitly approved short before → intended phrase pair containing
  enough unchanged wording to anchor it. Review shows the individual operation
  and editable reusable pair. Without a meaningful anchor, the edit may remain
  in Prepared but is not yet saveable for reuse. Empty triggers are not rules.
- Exact normalized trigger matching retrieves candidates. Smart uses the
  current draft, selected Writing domain, and approved applicability restriction
  to apply or abstain. Literal, contradictory, inappropriate, and unresolved
  ambiguous uses remain unchanged. Correctly recognized intended wording stays
  unchanged. Matching does not authorize unconditional replacement.
- Differing intended phrases or applicability restrictions remain separate;
  equivalent mappings may be deduplicated. No save overwrites another mapping
  or silently broadens its restriction. Recency/counts do not resolve ambiguity.
- One management area covers all operations. Beginning an edit suspends reuse;
  explicit reviewed save authorizes the revision. Cancelling retains the prior
  wording disabled. Explicit re-enable of an unchanged correction restores its
  existing authorization. Management never silently rewrites current Prepared.
- Optional historical sentences are bounded, previewed, editable/removable,
  and never supplied to Smart. Events distinguish observed, supplied, and
  produced for every reusable operation without correctness/causation claims.
- Download private export is a management action with no retained server copy.
  Live-database deletion scopes and shared-episode cascades remain binding.
  The selected configurable 30-day protected-backup policy requires #134's
  protection/expiry/restore verification before activation; live deletion is not
  immediate erasure from backups, and user-created exports are not removed.

Every lexical change remains reviewable with advisory uncertainty when Original
is visible. Review does not gate copying/delivery; Outgoing is the exact visible
selected value. CART has no inline correction markings. Core Cleanup remains
independent of Personal Corrections.

The [merged Prepared-confirmation delivery](https://github.com/dmclark/sayloom/pull/167)
records exact manual confirmation and optional atomic selected-replacement
saving only. It does not complete [ordered mixed mappings](https://github.com/dmclark/sayloom/issues/150)
or this loop. Correct Prepared requires current Prepared; Original-seeded
confirmation is deferred. The dependable-preparation evidence gate is agreed,
not passed. No provider/runtime acceptance or general efficacy is established.

The phrase “red cat delivery” → “Raycast delivery” is discussion evidence for
contextual judgment, not an unconditional rule or permission to save a mapping.
No additional private recognition-repair record was inspected or reconstructed.

**Retained broader technical work:** the [approved first-increment design](#approved-provider-free-original-reviewsave-technical-design)
now owns manual review/save representation, provenance, capture events and the
forward-migration boundary. Broader contextual reuse, management/export and
their implementation details remain separate work; the reference tables below
are not competing first-increment instructions. Fuzzy/semantic retrieval,
import, outcome ratings, analytics, and post-confirmation typo assistance remain
deferred. The owner-agreed
[single-user usefulness assessment](personal-corrections-execution-guide.md#agreed-single-user-usefulness-assessment)
defines usefulness acceptance separately from implementation correctness.
Its design is agreed; execution and acceptance remain outstanding. The
[closed usefulness design resolution](https://github.com/dmclark/sayloom/issues/164#issuecomment-6113842273)
records assessment-design provenance. Inspection-first acceptance adaptation is
unresolved; the retained Smart assessment is not approved for issue highlighting.

## Confirmed outcome and non-goals

The first release serves one implicit private local principal with durable
`owner_id = "local"`. It adds no account, login, owner selector, or owner UI.
The user can:

1. turn a successful Smart repair or a user-supplied repair into a reviewed
   correction episode;
2. explicitly review and approve an Original → Intended mapping;
3. save a Personal Correction for live use in later sessions;
4. inspect, edit, disable, or delete a Personal correction;
5. have matching enabled replacement or anchored addition/removal mappings
   contextually inform later inspection-first findings and optional suggestions
   as well as Smart correction, without affecting Cleanup;
6. inspect content-minimized recurrence events; and
7. export the current private state in a versioned machine-readable format.

The release does not add hosted identity, multiple users, device sync, model
training, cross-user learning, automatic approval, outcome claims, `helped` or
`wrong` feedback, formulaic Cleanup rules, or evaluation evidence. Accounts
remain deferred until multi-user, device-sync, or hosting boundaries exist.
Any renewed research requires a new approved evaluation purpose and contract.

Core Cleanup remains account-independent. No Personal correction setting,
entry, alias, episode, event, lookup, failure, or export may change Cleanup's
eligibility, prompt, request, result validation, or fallback behavior.

## Current implementation seams

The implementation must extend, rather than bypass, these current boundaries:

- `ApplicationDatabase` and Alembic own the SQLite schema. Startup compares the
  database revision with `SCHEMA_REVISION`; it does not migrate or seed.
- Stores use short SQLAlchemy transactions and the database enables SQLite
  foreign keys on every connection.
- `/api/cleanup` resolves the active prompt and delegates to `CleanupService`.
  `CleanupService` already accepts request-scoped Smart context and curated
  knowledge, while Conservative requests reject either form of evidence.
- Smart evidence is framed as untrusted JSON for the provider. Personal
  corrections must become typed server-selected evidence within that frame;
  historical sentences must not enter it.
- The browser's `draftRevision`, request sequence, abort controller, exact
  Original, mode, and task-context comparisons reject stale processing results.
  Missed-repair state must use the same invalidation boundary.
- Existing lexical review uses ordered additions, removals, and replacements
  with validated spans. Candidate derivation should share that vocabulary and
  implementation rather than introduce a second diff contract.

Ordinary `/api/cleanup` callers must not submit profile rows or select an owner.
The application route owns local-principal selection and retrieval before it
constructs the internal Smart request. Evidence Collection is retired and is
not a Personal Corrections write path.

## Terms used here

- **Local principal:** The constant internal owner key `local`. It is not a
  hosted account or display name.
- **Profile:** The local principal's persisted Personal Corrections enablement
  state and entries.
- **Entry:** A managed reusable correction with approved before → intended
  wording, operation, applicability restriction, authorization/enabled state,
  and linked history. Replacement-oriented storage below is a starting point,
  not a complete representation of the approved model.
- **Episode:** One explicit approval containing selected before/after mappings
  and optional bounded observed and intended sentences.
- **Use ID:** A random UUID identifying one capture approval or one Smart
  request for idempotent event recording. It contains no text.

## Durable model requirements and replacement-oriented schema reference

For the first increment, the [approved technical design](#approved-provider-free-original-reviewsave-technical-design)
supersedes the retained replacement-oriented shapes below, including grouped
alias authorization, intended-term-only uniqueness and v1-only approval fields.
These references do not replace its one-entry-per-mapping lifecycle.

All content lives in the existing private application SQLite database. IDs are
random UUID strings. Timestamps are UTC. Every content-bearing table carries
`owner_id`, and every store query includes `owner_id = "local"`; route-only
filtering is insufficient.

**Schema reference, not a complete-loop implementation prescription:** the
tables below preserve the earlier replacement-oriented design. In particular,
canonical-term-only uniqueness, replacement-only links, and generated-result
provenance need revision. Complete-loop approval requires reusable anchored
additions/removals, separately scoped mappings, and user-confirmed provenance.
Do not force empty operations into aliases or treat these older shapes as a
reason to narrow the confirmed product design.

### `personal_correction_profiles`

| Column | Contract |
| --- | --- |
| `owner_id` | Primary key; `CHECK (owner_id = 'local')`. |
| `enabled` | Required boolean. |
| `created_at`, `updated_at` | Required UTC timestamps. |

No row means no saved Personal Corrections and therefore disabled. The first
approved save creates the profile row and an enabled entry in the same
transaction. Later global disablement changes `enabled` but does not alter
individual entries. The migration creates no profile row or other seed data.

### `personal_correction_entries`

| Column | Contract |
| --- | --- |
| `id` | UUID primary key. |
| `owner_id` | Required foreign key to the profile, with delete cascade. |
| `intended_term` | User-visible canonical term; 1–200 Unicode code points. |
| `intended_key` | Server-derived normalization key. |
| `applicability_context` | Nullable approved context; at most 500 Unicode code points. |
| `enabled` | Required boolean; newly approved entries are enabled. |
| `revision` | Positive integer for optimistic concurrency. |
| `created_at`, `updated_at` | Required UTC timestamps. |

The replacement-oriented reference uses unique `(owner_id, intended_key)`.
That alone is insufficient for the confirmed model: mappings with different
applicability restrictions must coexist, including when intended text is equal.
The revised uniqueness design must deduplicate equivalent mappings without
merging differing restrictions. Owned child references remain mandatory.
Empty context is stored as `NULL`.

### `personal_correction_aliases`

| Column | Contract |
| --- | --- |
| `id` | UUID primary key. |
| `owner_id`, `entry_id` | Composite foreign key to the owned entry, with delete cascade. |
| `observed_alias` | User-visible alias; 1–200 Unicode code points. |
| `alias_key` | Server-derived normalization key. |
| `created_at`, `updated_at` | Required UTC timestamps. |

`(owner_id, entry_id, alias_key)` is unique. The same normalized alias may
belong to multiple intended terms because an observed form can be ambiguous;
deterministic retrieval supplies all matching candidates and Smart may abstain.
The management UI must disclose such ambiguity rather than silently replacing
one entry.

### `personal_correction_episodes`

| Column | Contract |
| --- | --- |
| `id` | UUID primary key. |
| `owner_id` | Required owned-profile foreign key, with delete cascade. |
| `approval_id` | Client-generated UUID, unique per owner for retry idempotency. |
| `observed_sentence` | Nullable approved pre-edit sentence; at most 500 Unicode code points. |
| `intended_sentence` | Nullable approved post-edit sentence; at most 500 Unicode code points. |
| `source_mode` | Earlier generated-result reference: `conservative` or `smart`; manual provenance also needs representation. |
| `prompt_version_id` | Bound generated-result prompt; user-confirmed episodes have no processing prompt. |
| `correction_contract_version` | Fixed value `personal-correction-v1`. |
| `created_at` | Required UTC timestamp. |

Either or both sentence fields may be removed before approval. The surrounding
Original, Prepared, Outgoing, task context, provider payload, and model output
are never stored in these tables under this earlier representation. The later
[retention amendment](#whole-original-retention-with-saved-corrections) requires
a separately designed whole-Original representation; do not overload or truncate
it into these optional bounded sentence fields. Other snapshot exclusions remain.

### `personal_correction_episode_mappings`

| Column | Contract |
| --- | --- |
| `id` | UUID primary key. |
| `owner_id`, `episode_id` | Composite owned-episode foreign key, with delete cascade. |
| `ordinal` | One-based display order, unique within the episode. |
| `operation` | `addition`, `removal`, or `replacement`. |
| `observed_text` | Nullable selected before text; at most 200 code points. |
| `intended_text` | Nullable selected after text; at most 200 code points. |
| `entry_id`, `alias_id` | Nullable owned profile references for a reusable replacement. |

The save boundary accepts 1–20 selected mappings in display order. The earlier
operation-level shape has null observed text for an addition, null intended
text for a removal, and both values for a replacement. It describes the
individual lexical change, not the complete reusable trigger.

The confirmed design supersedes episode-only addition/removal storage and
replacement-only reusable links. Each saved addition/removal must also have a
reviewed, nonempty anchored before → intended phrase pair and be manageable,
retrievable, and linked to history like a replacement. Storage must distinguish
the individual change from that pair. Exact revised columns/constraints remain
technical design work, not an approved migration in this session.

### `personal_correction_events`

| Column | Contract |
| --- | --- |
| `id` | Integer primary key. |
| `owner_id`, `entry_id`, `alias_id` | Required owned profile references, with delete cascade. |
| `episode_id` | Nullable owned episode reference; set only for capture recurrence. |
| `use_id` | UUID for one approval or Smart request. |
| `event_type` | `alias_observed`, `profile_supplied`, or `intended_produced`. |
| `occurred_at` | Required UTC timestamp. |

`(owner_id, use_id, entry_id, alias_id, event_type)` is unique. Events store no
sentence, Original, Prepared, context, matched offset, provider, model, prompt,
or correctness field. Counts are derived from events; duplicate counters are
not stored.

The earlier replacement event names are retained as a technical reference.
The complete-loop event representation must support every reusable operation.
A later Smart request may record:

1. `alias_observed` when retrieval finds the enabled alias;
2. `profile_supplied` when the selected mapping is committed to the internal
   Smart request boundary; and
3. `intended_produced` only when a valid Smart result performs the approved
   repair at the matched trigger, including an anchored addition or removal.
   Intended wording elsewhere in Prepared is not evidence of that repair.

These names describe observations only. They do not assert that profile
evidence caused the output or that the output was correct.

## Validation and normalization

Length limits are measured in Unicode code points in both request validation
and SQLite `CHECK` constraints. Text must be valid UTF-8 after JSON decoding,
must not contain NUL or other disallowed control characters, and is stored in
the exact user-approved display form.

The initial normalization key is deterministic and locale-independent:

1. Unicode NFKC normalization;
2. replace curly apostrophe `’` with ASCII apostrophe `'`;
3. Unicode `casefold`;
4. collapse every run of Unicode whitespace to one ASCII space; and
5. trim leading and trailing whitespace.

Stage 1 performs no stemming, phonetic matching, punctuation deletion, fuzzy
matching, or synonym expansion. Any broadening requires evidence from observed
misses and a later explicit decision.

## Bounded observed and intended sentences

When editing begins after a current Cleanup or Smart result, the browser freezes
the exact pre-edit Original in memory. During the same editing session, each
input refreshes the prospective post-edit Original and restarts the existing
cleanup debounce. The latest revision becomes the exact post-edit Original when
the edit settles or the user invokes **This is what I meant**. The browser
derives the changed range from the two bound revisions' common prefix and
suffix, then prefills the sentence containing that range on each side. Sentence
boundaries are the nearest preceding and following `.`, `?`, `!`, or line
break; the start or end of the value is the fallback. Delimiters remain in the
preview.

The preview never includes a neighboring sentence. A sentence longer than 500
code points may be shown ephemerally, but approval remains disabled until the
user edits it to at most 500 code points or removes it. The API and database
independently reject an over-limit value. Truncation is never silent. Both
observed and intended values are visible and independently editable/removable
before save.

This deliberately simple segmentation is an implementation boundary, not a
linguistic claim. Abbreviations and punctuation-free dictation may produce a
larger preview, but the storage limit remains absolute.

## Capture and approval

The [approved first-increment design](#approved-provider-free-original-reviewsave-technical-design)
owns Original-selected review and manual Prepared bindings. The retained
generated-result Original-edit state machine and invalidation list below do
not impose result/prompt prerequisites on manual review, invalidate manual
Intended wording on settings changes, or roll back an already committed save.

### Shared review entry paths (earlier design)

The December 2 [Prepared amendment](#approved-prepared-editing-workflow)
supersedes the separate entry paths, confirmation step and unchecked defaults
in this retained section and its later verification/build references. Their
save, source-validity and privacy safeguards remain applicable. They are not
instructions to preserve the superseded UI.

Successful Smart repair review uses that repair's bound before/after values.
Correct Prepared uses only its frozen starting Prepared and confirmed wording.
The Original-edit path below retains its exact pre/post binding. Review names
the source rather than implying every before value is the Original field.

All paths show unchecked candidates, individual changes, approved reusable
phrase pairs, applicability restrictions, and optional bounded sentences. Save
is separate from judging a repair correct, confirming Prepared, or delivery.
Dismissal or save failure leaves confirmed Prepared and Outgoing intact.

For manual Prepared review, Original changes, another correction opening, or
Regenerate make it stale; settings changes do not. No provider or invented
prompt provenance is needed. The state machine and input-change rules below
describe the generated-result Original-edit path, not a rule that settings
changes may invalidate a manual confirmation.

### Original-edit capture state machine

```text
┌──────┐  current result  ┌──────────┐  first Original edit  ┌───────────┐
│ Idle │─────────────────▶│ Eligible │───────────────────────▶│ Available │
└──────┘                  └──────────┘                        └─────┬─────┘
                                                                  │ explicit
                                                                  │ action
                                                                  ▼
                                                            ┌───────────┐
                                                            │ Reviewing │
                                                            └─────┬─────┘
                                                                  │ save
                                                                  ▼
                                                            ┌──────────┐
                                                            │ Saving  │
                                                            └──┬────┬──┘
                                                       retryable │    │ success
                                                          failure│    ▼
                                                                 │ ┌─────┐
                                                                 └▶│Saved│
                                                                   └─────┘

Any invalidating action: Eligible / Available / Reviewing / Saving → Stale → Idle
Dismissal: Available / Reviewing → Idle, with no write
```

### Binding a missed result

`Eligible` exists only for a current Cleanup or Smart result and snapshots:

- result/request sequence;
- draft revision and exact pre-edit Original;
- mode, task context, prompt version, and correction contract version; and
- Prepared-result identity needed to prove that the result was current.

The first Original input starts one editing session. Further input before review
updates its post-edit revision rather than making the interaction stale; this is
required for ordinary multi-keystroke and dictation edits. `Available` begins
when that editing session settles for the cleanup debounce interval, or when the
user invokes the action, and binds the latest exact post-edit revision. The
automatic regeneration for that same revision may complete without invalidating
`Available`; otherwise the interaction could disappear before use. That
response must match the exact post-edit revision and transformation inputs.
After review opens, any further edit is a new revision and makes the review
stale. Any unrelated result replacement is also stale.

### Review and save

**This is what I meant** derives ordered addition, removal, and replacement
candidates from the frozen pre/post revisions. It does not alter Original or
Prepared. Review shows every candidate unselected by default, both bounded
sentences, and all durable text. The user may select 1–20 mappings, edit the
mapping text, edit or remove either sentence, and edit/remove applicability
context.

The interface describes this action as **save a Personal Correction**, never as
“data collection.” Save requires explicit review and approval of the displayed
Original → Intended mapping. That approval authorizes the saved correction for
live Smart use across later sessions until it is edited, disabled, or deleted.
Beginning a management edit suspends the prior mapping's reuse; the edited
mapping must be reviewed and explicitly saved before reuse. Cancelling retains
the previous wording disabled. Explicit re-enable of unchanged wording restores
its existing authorization.

Save is one database transaction. For each selected reusable mapping it:

1. validates the operation and its reviewed reusable before/intended pair;
2. normalizes the pair and deduplicates only an equivalent owned mapping with
   the same applicability restriction, or creates an enabled mapping;
3. preserves differing intended wording or restrictions as separate mappings;
4. creates the episode and ordered mapping rows; and
5. creates idempotent capture `alias_observed` events.

The unique `approval_id` makes a retry after a lost response return the original
saved episode rather than duplicate it. An equivalent mapping adds recurrence
to the equivalent mapping; it does not create a duplicate. Saving a differing
restriction does not replace an existing one. A deliberate management edit
requires explicit review/save and cannot silently broaden another mapping.

Ordinary editing, regeneration, Copy, target delivery, Outgoing selection,
inaction, dismissal, closing the dialog, or leaving the page writes nothing.

### Invalidation

The following make a bound review or in-flight save stale immediately:

- another Original edit after review binds the post-edit revision;
- Clear, a new draft, or replace-all input;
- mode or task-context change;
- prompt/version change;
- manual regeneration not bound to the exact post-edit revision;
- a stale or out-of-order response;
- result replacement for different inputs;
- page reload or application restart; or
- deletion or revision change of an entry being edited in management.

A stale Save is rejected before a request is sent. Server responses carry the
saved entry revisions; management writes use `expected_revision` and return
HTTP 409 on conflict. A 409 never overwrites or deletes newer state.

## API boundary

The [approved first-increment API design](#source-specific-bindings-and-api)
owns v2 manual candidate/approval requests, source-specific bindings and
reconciliation. Its [compatibility policy](#prepared-compatibility-and-legacy-writes)
governs v1 submissions and retired direct/destructive write paths. The broader
route reference below does not add management, deletion, export or retrieval
implementation to that increment.

The following replacement-oriented route reference requires payload revision
for anchored operations and all three review sources; it is not a new API
implementation authorization. All routes select the constant
local principal internally, call `require_configuration`, use privacy-safe
validation errors, and return `Cache-Control: no-store` for content-bearing
responses.

| Method and route | Contract |
| --- | --- |
| `GET /api/personal-corrections` | Return global state, entries, aliases, bounded episodes, and content-minimized history for management. |
| `PUT /api/personal-corrections/profile` | Globally disable or re-enable an existing local profile. Accept only `enabled`; it cannot create an absent profile. |
| `PUT /api/personal-corrections/entries/{id}` | Revision-checked save of a reviewed edit to intended term, aliases, context, or enabled state; changed mapping text is not reusable before this explicit save. |
| `DELETE /api/personal-corrections/entries/{id}` | Revision-checked hard deletion with the disclosed cascade. |
| `POST /api/personal-corrections/candidates` | Derive ordered lexical mappings and sentence prefills from exact pre/post revisions without writing them. |
| `POST /api/personal-corrections/episodes` | Idempotently approve bounded sentences and 1–20 selected mappings in one transaction. |
| `GET /api/personal-corrections/export` | Stream the version 1 private export from one read transaction. |

The candidate request accepts the same 100,000-code-point maximum per full
revision as current cleanup input, plus bound result metadata. Full revisions
exist only for request processing and are not retained or echoed in errors. The
response contains candidates and sentence prefills but no durable ID. The
episode request contains `approval_id`, bound mode/version metadata, only the
reviewed bounded fields, selected mappings, and explicit context-conflict
choice when needed; it never resubmits the surrounding documents.

Ordinary `/api/cleanup` remains the only processing route. Its public input
keeps Original, mode, and optional Smart task context but does not accept
Personal corrections payloads or owner IDs. The route performs server-owned
retrieval and constructs the internal request described below.

## Deterministic Smart retrieval

**Retained Smart-specific reference:** The following algorithm does not specify
inspection-first detection or mapping influence. Exact normalized candidate
retrieval and applicability controls remain required, but a match alone justifies
neither a replacement nor a mapping-derived warning. No new retrieval algorithm,
endpoint, field or event shape is selected here.

Retrieval runs only when all of these are true:

- mode is Smart;
- the local profile row exists and is globally enabled;
- the entry and alias are enabled by virtue of the entry being enabled; and
- the normalized approved trigger occurs in normalized Original at a lexical
  boundary. For an addition/removal this is the anchored before phrase, not an
  empty alias or a word to delete everywhere.

A lexical boundary means an alias beginning or ending with a Unicode letter,
number, mark, or underscore cannot be adjacent to the same class in Original.
Punctuation otherwise remains significant. Matching retains normalized offsets
only in memory for result comparison; offsets are not persisted.

Matches sort by:

1. earliest normalized start offset;
2. longest normalized alias first;
3. `alias_key`;
4. `intended_key`; and
5. entry UUID.

Duplicate occurrences of the same alias-entry pair in one Original produce one
retrieval item and one event of each applicable type. Up to 50 unique mappings
may be supplied, matching the current bounded Smart-knowledge request limit. A
51st match causes profile retrieval to fail open as a whole: Smart continues
without Personal corrections, no occurrence rows are written for that request,
and the UI exposes a content-free safe diagnostic. It must not send a silently
partial or order-dependent profile.

Each retrieved item keeps entry and alias IDs only in local request state for
event correlation. The typed object serialized inside the existing untrusted
Smart-evidence JSON frame contains only the approved reusable before/intended
pair, its operation, and applicability restriction. Observed/intended sentences,
local IDs, other aliases, disabled entries, recurrence counts, and events are never sent to the
provider. The Smart prompt treats mappings as user-owned evidence, using the
current draft and selected Writing domain to judge applicability. It must
abstain for literal, contradictory, inappropriate, or unresolved ambiguous
uses. Differing meanings/restrictions are supplied as separate candidates;
recency and counts cannot decide between them. Correctly recognized intended
wording stays unchanged. Retrieval order is not a replacement priority.

The public cleanup request model must no longer accept ordinary caller-supplied
profile content. The route builds a separate internal Smart request after
server-side retrieval. Conservative mode reaches `CleanupService` with no task
context or profile evidence exactly as it does now.

## Failure behavior

Personal corrections must never remove access to Original, block Copy or
delivery, or convert a Cleanup request into Smart.

| Failure | Required behavior |
| --- | --- |
| Profile read, normalization, or retrieval fails | Run Smart without profile evidence; show a content-free retryable diagnostic. |
| Occurrence write fails before Smart handoff | Do not supply profile evidence; run Smart without it so `profile_supplied` is not falsely claimed. |
| Provider, timeout, or result validation fails | Preserve existing fail-open-to-Original behavior; retain only successfully committed observed/supplied events. |
| `intended_produced` write fails after a valid result | Keep the Prepared result and review queue; show history as incomplete without logging text. |
| Candidate derivation fails | Preserve current Original, confirmed Prepared, and Outgoing eligibility; save remains unavailable. |
| Approval validation fails | Keep current review state in browser memory and identify fields to fix; write nothing. |
| Approval transaction fails | Roll back every entry, alias, episode, mapping, and event write; allow idempotent retry while current. |
| Management/export read fails | Leave durable state unchanged and return a content-free safe error. |
| Export is interrupted | Leave no server-side artifact; a partial browser download is not a successful export. |

Validation handlers for Personal corrections routes must not echo request
bodies or private text. Routine logs may contain operation, safe error code,
row counts, durations, and content lengths, but not terms, aliases, context,
sentences, profile JSON, exports, or provider payloads.

## Management and deletion

Personal corrections is one user-visible management area for all repair types.
It shows global enablement, approved before/intended pairs, individual
operations, applicability restrictions, per-correction enabled state,
content-minimized event counts/history, and linked bounded episode evidence.
Exact layout is an implementation choice; hiding any durable field is not.

An entry update is transactional, owner-scoped, and revision-checked. Disabling
an entry prevents future retrieval but preserves its episodes and history.
Global disablement prevents all retrieval but preserves entries.

Beginning an edit suspends that correction's reuse. Explicit review/save
authorizes revised wording; cancellation leaves the previous wording retained
but disabled. Explicit re-enable of unchanged wording restores its existing
authorization. Neither management nor save silently regenerates or rewrites
current Prepared. Conflict handling remains revision-checked and never
overwrites newer state.

UI deletion is scoped to the currently active development state. It must not
claim to remove the correction from another state. A separate administration
command may purge Personal Corrections across registered states only. Before
writing, that command must preview the affected registered states and require
explicit confirmation; unregistered directories are outside its scope.

Entry deletion is a hard delete. In one transaction it deletes:

- the entry and every alias;
- every linked occurrence event;
- every episode containing a mapping linked to that entry, including that
  episode's other mapping rows and sentence fields; and
- no unrelated entry.

Deleting the whole shared episode is intentionally privacy-favoring: sentence
evidence that supported a deleted entry must not remain indirectly reachable
through another mapping. Surviving profile entries remain, but recurrence from
that shared episode disappears. The confirmation states this consequence.
Deleted content is absent from all later API responses and exports; there are
no tombstones or application audit copies.

Removing an individual alias uses the same privacy rule at alias scope: it
deletes that alias, its events, and every episode containing a mapping linked to
it, while preserving the entry and its other aliases. Editing alias text is a
revision-checked entry update; episode mapping text remains the exact approved
historical value, while future retrieval uses the edited alias. The management
confirmation distinguishes edit from deletion and states the deletion cascade.

Deletion claims must name their scope: current-state UI deletion or confirmed
purge across the previewed registered states. Neither flow claims deletion from
unregistered directories, managed SQLite backups, or user-created exports.

**Selected policy, implementation gated:** The
[Prepared retention amendment](#retention-privacy-and-backup-policy) supersedes
the older omit/purge/retain choice: protected backups, default 30 days with a
configuration-file override. #134 owns protection, expiry and deletion-safe
restore before activation. Live deletion does not immediately remove older
backup wording. User-created exports are never silently removed by UI deletion
or registered-state purge.

## Versioned private export

**Earlier export-v1 reference:** #135 must reconcile this representation to
export-v2 for the Prepared retention contract, including exact Original and
provenance/revision metadata. Do not publish the changed shape under version 1.

`GET /api/personal-corrections/export` produces UTF-8 JSON with
`Content-Disposition: attachment`, `Cache-Control: no-store`, and media type
`application/vnd.local-text.personal-corrections+json;version=1`. The server
does not retain an export file.

The top-level object is:

```json
{
  "schema_version": "personal-corrections-export-v1",
  "exported_at": "<UTC RFC 3339 timestamp>",
  "profile": {
    "enabled": true,
    "entries": [],
    "episodes": [],
    "events": []
  }
}
```

Entries contain ID, intended term, approved context, enabled state, revision,
timestamps, and aliases with IDs and timestamps. Episodes contain ID, approval
ID, optional sentences, source mode, prompt version ID, contract version,
timestamp, and ordered mappings. Events contain ID, linked IDs, use ID, event
type, and timestamp. Normalization keys and `owner_id` are internal and omitted.

Arrays sort by creation time then ID; mappings sort by ordinal. The export is a
snapshot from one read transaction. Empty or never-enabled state still exports
the version, timestamp, `enabled: false`, and empty arrays. Deleted rows and
unrelated application configuration are absent. Import is not part of stage 1.

**Confirmed delivery surface:** Personal Corrections management offers
**Download private export**. It emits one versioned snapshot and writes no
second server-managed copy. The replacement-oriented v1 representation above
needs technical reconciliation for anchored operations and distinct
restrictions before implementation. Import remains deferred.

## Development-state location and inheritance

The development-state root moves from the current macOS Application Support
location to `${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/`. A
dedicated administration operation performs and verifies that migration before
activation. Normal startup never moves state files or runs database migrations.

After Personal Corrections are implemented, creation of a new development
state must inherit them when an eligible source was explicitly activated for
that creation. The source is read in one transaction, copied as a coherent
snapshot, and verified in the destination before activation. API keys and other
protected shared configuration are not part of the Personal Corrections
snapshot.

If an eligible source exists and snapshot creation, copy, or verification
fails, initialization fails before activation and preserves the source. It must
not silently substitute an empty profile. If no eligible source exists,
initialization reports an explicitly empty Personal Corrections profile and may
activate the state. Creation performs no backfill into existing states and no
post-creation synchronization; parallel states may diverge.

## Database migration and rollback

The [approved first-increment migration design](#migration-and-rollback)
starts after `0006_confirmed_correction_batches` and refuses populated-store
upgrade rather than converting legacy evidence under the approved #204 exception.
It refuses lossy downgrade. The historical plan below is not its migration
baseline or an instruction to create already-existing tables.

**Earlier migration plan, not current execution instructions:** the one-revision
plan below predates the recorded foundation, approval, and manual-confirmation
migrations. A later implementation design must start from the verified current
schema, not recreate these tables or downgrade to this older assumed baseline.
This session authorizes no migration or rollback.

Add one Alembic revision after `0003_unified_preparation_default`. Upgrade:

1. creates the six tables, ownership-aware foreign keys, checks, unique
   constraints, and retrieval/history indexes;
2. creates no profile, entry, setting, event, or seed row; and
3. updates `SCHEMA_REVISION` so an old database reports `mismatch` until the
   explicit controlled migration runs.

The explicit administration path owns database migration. Normal application
startup remains read-only with respect to schema, seed state, and state-root
location and returns `setup_required` on a missing or mismatched revision.

Downgrade to `0003_unified_preparation_default` drops child tables before
parents. It is intentionally data-destructive and must refuse to proceed when
Personal corrections rows exist unless the operator passes an explicit
destructive-downgrade acknowledgement after creating and verifying a private
export. The exact acknowledgement flag belongs to the admin CLI, not normal
startup. Rollback requires the matching pre-feature application version; schema
downgrade alone is not a supported mixed-version runtime.

Migration tests must cover fresh upgrade, predecessor upgrade with unrelated
configuration preserved, no row creation, foreign-key enforcement, all checks
and uniqueness rules, refused non-empty downgrade, acknowledged downgrade, and
re-upgrade. Startup tests must prove that missing and predecessor schemas are
not mutated.

## Privacy invariants

1. One implicit local principal owns every Personal corrections query and row.
   No API accepts an owner selector.
2. Only explicit approval writes knowledge. Editing, Copy, delivery, Outgoing,
   inaction, dismissal, and model-repair review do not.
3. Full Original, Prepared, Outgoing, task context, and surrounding documents
   never enter Personal corrections tables, exports, errors, or routine logs.
4. Both optional sentence fields are previewed, editable/removable, bounded to
   500 code points, and enforced at API and storage boundaries.
5. Historical sentences and occurrence history never enter processing requests,
   including inspection-first requests; no new historical-context channel is created.
6. Only matching enabled approved mappings from an enabled profile may inform
   inspection-first assistance or Smart. Personal Corrections never inform Cleanup.
7. Profile evidence is advice, not a replacement command or automatic warning.
   Contextual findings may have no alternative; lexical Smart changes remain
   under the Smart review contract. Ordinary inspection or application saves nothing.
8. Disablement is reversible retention. Deletion is hard removal within its
   declared current-state or confirmed registered-state live-database scope.
   Managed-backup handling is unresolved, so complete durable deletion must not
   be claimed.
9. Export contains only Personal corrections state and writes no server-side
   copy. It is private data, not a support artifact or Git attachment.
10. Reactive episodes are excluded from held-out evaluation unless a future
    approved evaluation purpose and contract independently qualifies them.
11. API keys remain in protected shared configuration and never enter Personal
    Corrections tables, snapshots, or exports. Keychain storage is deferred.
12. Each development state owns an independent snapshot. New-state inheritance
    is transactional and verified, never silently empty when a source exists,
    and never followed by automatic synchronization.

## Acceptance checks

The [approved first-increment acceptance scope](#acceptance-and-remaining-gates)
identifies its isolated engineering checks. Broader reuse, management/export
and history checks below remain retained obligations, not additional work
selected by that design or claims of passed acceptance.

The [ordinary-use boundary](personal-corrections-execution-guide.md#ordinary-use-boundary)
governs the selected inspection-first delivery. The owner will use it normally
and see how it goes; no separate effectiveness assessment, paired comparison,
repetition schedule, effort report or usefulness sign-off is required. Useful
saved-mapping influence and reduced repeated repairs/total effort remain product
goals, not a mandatory measurement task.

Observed/supplied/intended-produced events do not represent issue detection,
useful warnings, owner correctness or causation. The approved first increment
defines explicit capture events only; processing-event adaptation remains
separate work. Passing retained event checks cannot establish inspection-first usefulness.

Retain implementation correctness, preservation, authorization, privacy and
operational checks with synthetic isolated data. The retained checks below
include broader Smart-specific behavior; a bounded technical contract must
identify the checks applicable to the selected slice without claiming broader
completion. They do not prove owner-specific effectiveness. The
[original Smart assessment](personal-corrections-execution-guide.md#agreed-single-user-usefulness-assessment)
and closed #164 remain provenance, not a required inspection-first evidence
package or a passed gate. The [provider decision](product-implementation-plan.md#providerapplication-reconciliation-and-independent-gates)
closing #172 selects OpenAI Direct for ordinary use; no deadline or independent
safety requirement is silently waived. The managed-backup check below still applies before any complete
durable-deletion claim. No execution, private-data access or activation is
authorized by this reconciliation.

### Persistence and migration

- A fresh migration creates an empty, disabled-by-absence profile with no seed
  write; predecessor configuration survives upgrade and rollback tests.
- Database checks reject over-limit/private-invalid text even when API
  validation is bypassed.
- Store tests prove every read/write/delete includes the local owner and that a
  foreign-owner fixture cannot be returned or mutated.
- Equivalent normalized replacements reuse one entry and alias while creating
  a distinct episode/event; differing context is never overwritten silently.
- Revision conflicts and repeated `approval_id` requests are deterministic.

### Capture and stale state

- Cover all three review entry paths, unchanged unchecked selections, atomic
  selected save, source identification, and no saving from repair confirmation.
- Prove anchored addition/removal reuse rather than episode-only storage, and
  preserve differing applicability restrictions without silent merging.
- Browser/API tests cover asymmetric addition, removal, and replacement
  examples whose expected mappings are not derived from production diff code.
- One Cleanup miss and one Smart miss reach review with exact pre/post binding
  and bounded editable sentences.
- A multi-keystroke edit retains one frozen pre-edit revision and binds the
  latest settled post-edit revision. Same-revision automatic regeneration
  preserves availability; every listed invalidating action makes review/save
  stale.
- Dismissal, ordinary edit without the explicit action, Copy, delivery,
  Outgoing selection, model-repair review, and inaction produce no write.
- A lost save response followed by retry creates one episode only; a failed
  transaction creates no partial row.

### Retrieval and correction isolation

- Include positive anchored addition/removal reuse and literal, contradictory,
  conflicting-mapping, inappropriate-context, and already-correct controls.
  Exact matching only retrieves candidates; a matched trigger must not force
  a repair. Smart writes repairs into Prepared, not suggestions beside it.
- Case, Unicode, apostrophe, whitespace, punctuation, lexical-boundary,
  duplicate-occurrence, ambiguous-alias, disabled-entry, and globally disabled
  cases prove the exact normalization and ordering contract.
- Fifty matches are deterministic; 51 fail open without partial evidence or
  occurrence rows.
- Smart provider payload inspection contains only matched mapping fields and
  approved context. It excludes sentences, other aliases, events, counts, and
  unrelated entries.
- Conservative/Cleanup requests and outputs are byte-for-byte unchanged by
  profile state, including when retrieval fails.
- Provider failure, timeout, malformed output, and event-write failure preserve
  the existing usable Original path.

### Events, deletion, and export

- Events distinguish observed, supplied, and intended-produced. An unchanged
  result, unrelated canonical text elsewhere, or invalid result does not create
  `intended_produced`.
- Deleting an entry removes aliases, linked events, and every linked episode
  while retaining unrelated entries; future export cannot reveal deleted text.
- Current-state deletion and preview/confirm cross-state purge scopes are
  exercised separately; neither claims to purge unregistered locations,
  managed backups, or user-created exports.
- The confirmed managed-backup policy is exercised, not merely documented,
  before complete durable deletion is accepted.
- Export validates against a checked-in v1 schema/fixture, has stable ordering,
  includes all approved fields and only content-minimized events, and emits no
  server-side artifact.

### Representative UI

- Desktop and narrow-browser checks cover disabled/empty, capture available,
  review with over-limit sentence, save failure/retry, ambiguous alias warning,
  disabled entry, delete confirmation, history, and export.
- DOM/accessibility checks prove Original remains editable, Prepared remains
  read-only, and capture or Personal corrections failures do not gate Copy,
  Outgoing, or target delivery.

## Unresolved choices

The bounded contract above and retained complete-loop product choices are
confirmed. The [provider-free Original review/save technical design](#approved-provider-free-original-reviewsave-technical-design)
is owner-approved; no build is selected. Broader representation and the choices
below remain open outside that increment. In addition,
saved-correction activation requires an explicit decision on whether an approved
warned interim history route applies or history must be delivered first.

1. **Anchored operations and identity:** manual review/save representation,
   provenance, deduplication, capture events and migration direction are settled
   by the approved first-increment design. Broader reuse, management/export
   representation and implementation remain separate work.
2. **Managed-backup mechanisms — Gated:** protected retention is selected with a
   configurable 30-day default; #134 still owns protection, legacy expiry,
   stopped-service enforcement and deletion-safe restore before activation.
3. **Export surface — Confirmed:** management-area Download, no server copy.
4. **Exact management composition:** Navigation and component layout remain an
   implementation choice, but every durable field and destructive consequence
   must stay inspectable.

Fuzzy aliases, outcome feedback, import, hosted ownership, device sync,
retention beyond the selected backup policy, automatic formulaic rules, Keychain
storage, and any use of episodes in evaluation are deferred product work, not
implementation choices.

## Earlier ticket-reconciliation proposal — non-operative reference

The following proposal predates bounded Prepared-confirmation delivery and the
complete-loop design. Its replacement-only and episode-only assumptions are
superseded by the confirmed contract above. Its issue dispositions, blockers,
new-ticket graph, and readiness labels are not current instructions. Live issues
own actionable state; this session neither decomposes build tickets nor
authorizes tracker mutations. Retain the proposal only for provenance until a
separately authorized planning task reconciles actual implementation work.

### Create umbrella

**Title:** `Deliver the private single-user Personal corrections flywheel`

**Labels:** `enhancement`, `ready-for-agent` only after this specification and
the two blocking product choices are confirmed.

**Body:** Link this specification and the execution guide. State that the
umbrella owns stages 2–8 for one implicit local principal; Cleanup remains
account-independent; startup never migrates; ordinary use never approves; and
reactive episodes are not held-out evidence. Use the child graph below as the
definition of sequence. Close only after the first usefulness demonstration,
not after schema or UI completion.

### Revise existing issues

| Issue | Exact mutation | Blocking edges after reconciliation |
| --- | --- | --- |
| [#12](https://github.com/dmclark/sayloom/issues/12) | Retitle **Create the local Personal Corrections profile and management boundary**. Replace acceptance criteria with: the first explicitly approved save creates the profile row and enabled entry; schema and owner-scoped store; management read/edit/disable/delete without an unreviewed create path; optimistic revisions; explicit migration/downgrade; no startup migration/seed; no Original/Prepared retention; synthetic persistence/API/UI checks. Link this specification. Remove `#10` as a blocker because hosted identity is deferred; state that `local` is the only principal. | Umbrella only. |
| [#109](https://github.com/dmclark/sayloom/issues/109) | Retitle **Capture a bound missed repair for Personal corrections review**. Replace the claim that capture cannot lead to personalization with the state machine in this specification. Add bounded editable/removable observed/intended sentences and shared lexical candidates. Preserve no-write behavior for ordinary actions. Bind a normal edit session from one frozen pre-edit revision to its latest settled post-edit revision; allow exact post-edit automatic regeneration, then invalidate any edit after review opens or any changed transformation input. Remove #45 as blocker and remove `needs-triage`; add `ready-for-agent` only after the addition/removal choice is confirmed. | #12. |
| [#13](https://github.com/dmclark/sayloom/issues/13) | Retitle **Approve and save a Personal correction episode**. Replace model-confirmation-only input with selected user-supplied mappings from #109. Require replacement dedupe, idempotent `approval_id`, atomic episode/mapping/event write, context conflict review, bounded sentence enforcement, and no writes from dismissal/Copy/delivery/inaction. Remove #11 and #12 as direct blockers; #12 remains transitive through #109. | #109. |
| [#45](https://github.com/dmclark/sayloom/issues/45) | Keep title and current-result browser-local scope. Add a note: this is optional later positive confirmation of model-proposed repairs; it neither blocks #109 nor authorizes Personal corrections persistence. Do not close it and do not add it to the active flywheel's blocking path. | Keep #11 only. |

### Create tracer-bullet children

1. **`Retrieve matching Personal corrections for Smart only`** — Implement
   server-owned normalization, exact lexical-boundary matching, deterministic
   ordering, 50-item bound, typed Smart evidence, observed/supplied/produced
   events, and every fail-open path. Prove Cleanup isolation. **Blocked by #13.**
2. **`Complete Personal Corrections deletion, history, and private export`** —
   Implement inspectable content-minimized history, hard cascade semantics,
   current-state UI deletion, preview/confirm purge across registered states,
   the confirmed managed-backup policy, and export v1 with no server artifact.
   **Blocked by the Smart retrieval child and the managed-backup policy.**
3. **`Demonstrate the first private Personal corrections usefulness loop`** —
   Record the execution guide's nine-step gate with one real private mapping,
   using only content-free evidence in the issue. Do not paste private text or
   claim general efficacy. **Blocked by deletion/history/export.**
4. **`Add optional helped or wrong feedback for a produced correction`** —
   Define a separate explicit outcome signal; Copy, delivery, and inaction stay
   neutral. Keep it out of the first usefulness gate. **Blocked by the first
   usefulness demonstration; not blocked by #45 unless later design merges the
   two explicit review interactions.**
5. **`Review content-free Personal corrections patterns for formulaic research`** —
   Review aggregate recurrence and category summaries only and either open one
   focused formulaic-rule research question or record that more ordinary use is
   needed. Never graduate behavior into Cleanup without a separate versioned
   Cleanup contract and evidence. **Blocked by the first usefulness
   demonstration; recurring thereafter.**

### Preserve and defer

- Keep #9 as historical broader Smart/personalization context; add no blocking
  edge from its superseded fixed-arm sequence.
- Keep #46 open and mark its automatic-strategy path deferred; do not close it
  as completed by Personal corrections.
- Keep #60, #112, #116, #117 and downstream Cleanup/evaluation work open but
  deferred. They do not block this umbrella.
- Add no hosted-account, participant-package, formal-evaluation, or pilot issue
  to the active blocking graph.

The resulting active graph is exact:

```text
Umbrella
  └─ #12 local profile foundation
       └─ #109 bound missed-repair capture
            └─ #13 explicit approval and save
                 └─ New: Smart-only retrieval and events
                      └─ New: deletion, history, and export
                           └─ New: first usefulness demonstration
                                ├─ New: optional helped/wrong feedback
                                └─ New: recurring formulaic-readiness review

#45 remains on its separate #11 model-proposed-repair review path.
```
