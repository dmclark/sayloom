# Sayloom product contract

<!-- impeccable:product-schema 1 -->

- **Status:** Confirmed product authority
- **Audience:** Product, design, engineering, research, and delivery contributors
- **Authority:** This document is the sole authority for Sayloom's product
  vision, positioning, roadmap direction, audience, and scope.
- **Confirmed:** 2026-10-01; owner direction amended 2026-12-02

## Authority and supersession

This document supersedes every earlier statement of Sayloom product vision,
positioning, roadmap, audience, long-term outcome, or feature scope in the
repository and in Mandrel. Earlier product narratives are historical evidence
only. They do not authorize work or override this contract.

Technical, operational, evaluation, and design documentation remains
authoritative for verified current implementation facts within its stated
domain. When current behavior differs from this contract, describe the
difference explicitly as an implementation gap; do not weaken the product
direction to match the code.

## Platform

web

## Product Purpose

Sayloom supports its owner's ongoing single-user workflow: review imperfect
Voiceitt-generated text, consider passage-supported suggestions for spoken
words, manually correct wording, and copy or deliver the selected text.

The selected delivery aims to recover spoken words and phrases when supported
by the available text, with less manual correction and review burden. Correctly
spelled words can be recognition errors. Suggestions are hypotheses, not verified
speech. Do not assert an unsupported interpretation as correct: offer bounded
hypotheses or abstain. Deliberate rewriting to express a different meaning or
preferred outgoing wording is separate. Presentation improvements alone do not
demonstrate recovery.

Sayloom currently receives final Voiceitt text only, not audio, first-pass
recognition, confidence or N-best alternatives. It cannot establish which
Voiceitt pass introduced an error or verify speech. An API switch or access to
earlier recognition is not part of this delivery. The user remains authoritative;
model proposals, user actions and verified speech must not be conflated.

Sayloom is the product. Voiceitt Bridge is its predecessor. Sayloom is an
independent, unaffiliated companion to Voiceitt; it is not part of the Voiceitt
company or product.

## Positioning

Sayloom is the intended-text correction and preparation layer between Voiceitt
and the applications where a user communicates. It complements Voiceitt rather
than replacing speech recognition, and it does not claim access to the original
speech.

## Users

The governing scope is this owner's single-user local macOS workflow. Hosting,
other users, accounts and cross-device synchronization are deferred indefinitely,
not prerequisites or an active public-service roadmap.

The processing boundary accepts text, including typed or pasted input. This
does not establish usefulness for other people or authorize broader claims.

## Core text model

The approved Prepared editing workflow uses these roles:

- **Original:** The editable text received from Voiceitt, typing, or paste.
- **Prepared:** The current wording for immediate use, starting from current
  generated Prepared when available or the whole Original otherwise, then
  directly editable by the user. Keep generated and user-made changes distinguishable.
- **Outgoing:** The exact current Prepared wording available for explicit copying
  or delivery, not a separate editable value or Original/Prepared source choice.

The approved correction loop is:

1. Voiceitt places text in Original.
2. Start editing from current Prepared, or copy the whole Original if no current
   Prepared exists. A text selection never limits the starting passage.
3. The user inspects findings and directly edits Prepared or explicitly accepts
   a suggestion. Original remains the reference.
4. Optionally save selected eligible corrections for later contextual reuse.
5. Explicitly copy or deliver Prepared as Outgoing.

Editing for immediate use is primary; remembering Personal Corrections is
optional. Editing and accepting suggestions change current Prepared immediately,
without a separate confirmation step, implicit saving, copying or delivery.

## User-confirmed Prepared

**Owner amendment, 2026-12-02 — approved future behavior, not implemented
acceptance:** The owner approved revision 3 of the
[Prepared corrections prototype](https://ampcode.com/artifacts/visuals/prepared-corrections-prototype-6332a267-0bf3-4a27-8c91-109a4398d220)
in the [approval thread](https://ampcode.com/threads/T-01a22e3b-be52-7173-81f6-307f81e1eec0).
This replaces the separate Prepared-confirmation interaction, Original-footer
**Review for Personal Corrections** entry and outgoing-source selector when the
replacement is implemented. Earlier deliveries remain implementation provenance.

Show manual corrections alongside detected findings in the inspection list,
explicitly distinguishing their origins. Link each list item to its wording with
matching colors; activating the wording selects the corresponding text without
a separate Locate button. Keep compact rows using the existing visual language:
checkbox, small optional-details control, wording and small inline **Accept**.
No repeated visible Help labels or expanded explanations by default.

Eligible manual corrections and explicitly accepted suggestions default checked
for saving. Recognition repairs already applied by generation in Prepared also
appear color-linked, distinguishable from owner changes, and unchecked until
approved for saving. Grammar/style-only polishing is not a recognition-correction
candidate. Ambiguous changes require the owner's manual recognition-repair
designation in optional details and mechanical validation before becoming
saveable; unknowns stay out of Check all. Designation alone saves nothing.
Unresolved findings cannot supply confirmed Intended wording.
Applying a suggestion and saving it are separate actions. One explicit
**Save selected corrections** action saves checked eligible candidates; editing,
accepting, leaving checked, copying, delivery and inaction save nothing.
**Check all** and **Uncheck all** affect eligible save candidates only, without
changing Prepared, applying unresolved suggestions or saving.
Unchecking does not undo Prepared. Save failure preserves Prepared and the
reviewed selections for safe retry; unchanged idempotent approvals remain required.

The prototype presents unresolved findings as amber/wavy, manual corrections as
blue/solid and accepted suggestions as violet/solid. These are approved prototype
presentation, not a validated production accessibility specification. Annotation
and simulated-save controls are prototype tooling, not application requirements.

Retain exact passage/revision binding and stale/late-response protections.
Generation or Retry must not overwrite owner-edited wording. Manual candidate
review calls no provider and must not treat unrelated generated changes as
owner-approved mappings. Work on one passage at a time. Whole selected Original
replacement by dictate/paste is intentionally unprompted, even with dirty Prepared
or identical replacement wording: establish a new passage identity and retire old
Prepared/unsaved selections, without changing saved corrections or frozen old-passage
approvals. Other edit-discard warnings are on by default and switchable off via a
flag or preference; the mechanism/UI is deferred. Disabling warnings never weakens
passage/save isolation. Outgoing is current Prepared exactly, even deliberately empty.

Unfinished editing and pending approval payloads stay in memory for this increment;
persistent draft recovery is deferred. Crash/completed reload can lose unsaved work.
Read-only reconciliation of committed saves is not draft recovery or a silent resave.
Passage-origin edits/review/cancellation/failed saving leave a previously active
saved correction active until its specifically confirmed replacement saves
successfully. Genuine management edits still suspend reuse immediately; cancellation
leaves old wording disabled. Neither path silently re-enables disabled state or
overwrites distinct meanings/restrictions or concurrent management changes.

Successful explicit saving retains exact whole frozen Original, initially at most
100,000 Unicode code points, atomically with selected mappings. Preserve whitespace/
newlines or save nothing; oversize blocks saving, not editing/copying. Original is
separate from actual Observed/source provenance and gains no automatic/provider
reuse permission. Inspection, export and shared-evidence deletion must cover it.
Preceding-word-first anchors are an approved provisional default, with valid
following fallback and adjustable following/expanded alternatives. They support
the current nonempty reusable phrase representation, not edit location or proven
semantic applicability; future reuse design may revise it. Production comparison,
lineage/API/cutover mechanisms and accessibility remain engineering gates, not
implemented capabilities. The prototype's simple alignment is not validation.

The [implementation specification](docs/personal-corrections-implementation-spec.md#approved-prepared-editing-workflow)
owns the reconciled requirements and open boundaries. This amendment authorizes
neither implementation nor ordinary-use activation, private-data access or
provider calls. It does not change contextual reuse, history or privacy obligations.

## Correction and polishing modes

**Owner amendment, 2026-12-13 — selected direction, not implemented behavior:**
Focus on one automatic preparation policy for now, rather than selectable
Conservative/Smart policies. The earlier aim of maximizing flexibility has not
yet produced a meaningful correction solution for the owner. This supersedes
the selectable-policy direction below and ADR-0001's Conservative/Smart choice
for this increment; it does not select today's Smart implementation unchanged.
Automatic preparation stays on in the two-field Original/Prepared workflow;
do not add an on/off or pause control for preparation in this increment. Original
remains available as the reference, and manual editing and fail-open use remain
independent of successful processing. This does not remove history-privacy controls.
Automatic preparation includes spelling and least-change repairs of correctly
spelled words or short phrases where the passage strongly supports a recognition
error. Competing plausible meanings leave wording unchanged, with useful
passage-supported suggestions or findings where available. Awkwardness alone
does not justify repair. Names, quantities, dates, negation, commitments and
instructions require stronger support for automatic changes.

Relevant explicitly saved Personal Corrections are included as contextual
evidence in this increment, not unconditional replacement commands. Disabled or
deleted corrections do not qualify. Retained whole Original, historical
sentences and approval history do not enter provider requests. Generating or
applying a repair does not save a correction; explicit saving remains separate.
Exact engineering eligibility, retrieval and validation mechanisms remain to be
specified; these decisions do not establish recognition effectiveness.
Existing user-authority, privacy, explicit-save and fail-open boundaries remain
in force. This decision does not authorize runtime activation or deployment.

**Earlier two-stage direction, superseded where it conflicts with the amendment
above:** Cleanup and Smart below retain their existing correction contracts. Their
broader automatic correction requirements are not prerequisites for
inspection-first assistance. Useful influence from explicitly saved Personal
Corrections is part of the selected delivery boundary; broader automatic Smart
completion and mode redesign are not selected by this decision.

The product supports two correction stages. A user may select Cleanup alone or
Smart followed by Cleanup. A remembered default and per-text override are
future product behavior.

- **Cleanup:** The account-independent correction baseline. Each version freezes
  determinate eligibility and abstention rules for presentation fixes, spelling,
  and contextually obvious, effectively unambiguous misrecognitions. Cleanup
  may use a model, but its permitted behavior does not depend on a user account,
  Private correction profile, or Correction memory.
- **Smart correction:** The versioned moving frontier for less-determinate,
  contextual, or user-dependent repair. It may add, remove, or replace words,
  then passes its result through the same Cleanup baseline. Meaning-bearing
  changes remain reviewable, and uncertain changes receive additional emphasis.
- **Broader polishing — Deferred:** Future modes may change grammar, tone, or
  wording beyond recognition-error correction. Their exact boundaries are not
  yet decided.

The current source-preserving **Conservative preparation** is an incomplete
implementation stage of Cleanup, not a permanent third mode. A Smart behavior
may graduate into a new Cleanup version under an explicit, versioned eligibility
and abstention rule that remains determinate and account-independent, with
correctness and safety regression checks. A systematic efficacy evaluation is
not a prerequisite for trying or adopting improvements in the owner's ordinary
use. Cleanup and Smart versions do not change silently inside a released result
or during any separately authorized registered evaluation.

### Automatic repair, suggestions and abstention

Automatic changes to generated Prepared require a substantially stricter bar
than suggestions. They follow narrowly defined eligibility and abstention rules;
model confidence alone does not establish intended wording. Preparing text does
not automatically copy or deliver it or require approval for every changed word.

Where interpretations compete, offer a short set of meaningfully distinct,
passage-supported alternatives when useful, with keeping current wording always
available. A specific reason for inspection may support a finding without a
replacement. Do not fill a list merely to supply choices. Awkwardness alone does
not justify a repair or finding; unusual but intended wording remains valid.

Apply a higher automatic-repair bar where a mistaken change could materially
alter a person, quantity, date, negation, commitment or instruction. Prefer review
when that stricter bar is not met, without categorically prohibiting repairs to
these kinds of wording. Meaning-bearing punctuation also warrants caution.
Exact eligibility rules remain open; these principles do not establish a
validated automatic correction method.

## Smart writing domains and contextual input

These are confirmed high-level target requirements, not a claim of implemented
behavior or authorization to implement them.

### Writing domain

The user explicitly selects a **Writing domain**, labeled **Domain** in the UI,
with **General text** as the default. Smart does not silently switch the
selection. The provisional initial categories are **General text**,
**Development instructions**, and **Personal message**.

The selected domain helps Smart interpret likely terminology and repair
recognition errors when the surrounding wording supports that interpretation.
It does not justify inserting jargon or expand Smart's correction authority.
The same conservative scope applies across domains: recognition repair,
punctuation, capitalization, and very light cleanup, not broader rewriting.
Speech-to-prose editing remains deferred.

### Contextual input

Smart uses the whole current draft, including user edits, together with the
selected Writing domain, rather than interpreting each new dictation fragment
in isolation.

Context from earlier passages or the destination application and user-supplied
passage-specific guidance are optional inputs. Neither is required for Smart
processing to run. Smart must not silently collect outside context.
Passage-specific guidance helps interpret the text; it is not permission for
broader rewriting.

**Deferred:** Availability and implementation timing of these optional inputs,
their exact sources and controls, and domain configuration and UI mechanics.

### Evidence and prompting possibilities

Keep possible evidence sources and prompting approaches open for exploration:
whole-passage meaning, optional task context, vocabulary, explicitly saved
Personal Corrections, corrected earlier passages and relevant documents.
Earlier passages may support continuity within a task or conversation, or
persistent personalization across sessions; neither reuse mechanism is selected.
Prior content can expand candidate alternatives, but is not definitive authority
and does not by itself make an automatic change permissible. A correction
establishes intended wording for that earlier occurrence, not every later use.

Candidate strategies include contextual interpretation, possible sound-alike
words or phrase-boundary confusions, relevant examples, localized edits and
explicit no-change outcomes. Grammar can be a clue, not permission for prose
polishing. No strategy is selected or promised to improve accuracy, and no extra
model passes are presumed. Prompting must distinguish recognition repair from
rewriting and contextual evidence from instructions or replacement commands.

Google access is an open research possibility with no selected purpose.
Vocabulary support, document context and document storage are distinct possible
uses to compare with simpler alternatives; storage alone is not an accuracy
improvement. Compare evidence sources and approaches by potential repair value,
availability, privacy, retention, provider disclosure, cost and user effort.
Research recommendations are not confirmed features or authority to connect an
account, collect text or reuse private history. Existing Personal Corrections
and activity-history reuse boundaries remain in force. This exploration does
not reopen the out-of-scope Voiceitt API switch or assume unavailable audio,
earlier recognition, confidence or N-best inputs.

### Vocabulary and recurring misrecognitions

Vocabulary corrections and corrections for commonly misheard wording may
overlap without being identical. The vocabulary-correction concept includes
multiword phrases as well as individual words; recognition can sometimes
produce the intended phrase correctly and sometimes misrecognize it. Correctly
recognized wording should remain unchanged.

This relationship does not establish a separate vocabulary feature, a
file-configured vocabulary policy, or a shared correction mechanism. Those
choices remain undecided. Repair matching and evaluation methods remain
deferred; this discussion does not supersede the Personal Corrections contract.

## Personal Corrections and research boundary

**Personal Corrections** serve live personalization for one local user. Sayloom
saves a Personal Correction only after the user explicitly reviews and approves
an **Observed → Intended** mapping. Observed is the identified before wording
from the selected review path, which may already be Prepared. Saving authorizes
that correction for use in later sessions until the user edits, disables, or
deletes it. Ordinary editing, processing, copying, delivery, dismissal, or
inaction saves no Personal Correction. Automatic activity history below is
separate and grants no contextual reuse or research authorization.
Editing a saved mapping ends its prior authorization; the edited Observed →
Intended mapping must be reviewed and explicitly saved before live reuse.

The confirmed complete loop is **repair → review → explicitly save → contextual
reuse**. In the approved Prepared workflow, manual corrections and explicitly
accepted suggestions share the inspection list and explicit save action without
retyping. Judging a repair correct does not save it. Their before/after sources
remain identified; the before value is not necessarily the Original field.

Replacements, additions, and removals all support contextual reuse. Additions
and removals require a short, user-reviewed before → intended phrase pair with
enough unchanged wording to anchor the repair. Without a meaningful anchor,
the change can remain in Prepared but is not yet saveable for reuse. Review
shows the individual change, editable mapping and applicability restriction,
and any optional bounded historical sentences. Historical sentences and
occurrence history never enter later processing requests, including
inspection-first assistance.

Initial retrieval uses exact normalized trigger matching, not fuzzy or semantic
matching. A match makes a mapping a candidate, not a replacement command or a
reason by itself for a mapping-derived warning. Inspection-first assistance and
Smart use the current draft, selected Writing domain, and approved applicability
restriction to judge whether reuse fits. A mapping may support a contextual
issue finding without a replacement; independent qualified checker findings
remain possible. Correct intended wording stays
unchanged; literal, contradictory, inappropriate, or unresolved ambiguous uses
require abstention. Distinct meanings or restrictions remain separate; saving
one must not overwrite another or silently broaden its scope.

Saved mappings must usefully improve later assistance across sessions, including
contextual issue spotting, not merely be stored, retrieved, or produce more
highlights. A finding alone supplies no Intended wording and cannot create a
mapping. The approved unified entry starts from the whole current Prepared or
whole Original, not a selected fragment. The owner supplies Intended wording by
editing Prepared or explicitly accepting a suggestion, then optionally saves
eligible checked mappings. Saving and applying remain independent; existing
save-authorization safeguards survive replacement of the older entry paths.
Exact production derivation and recovery mechanics remain open.

One Personal Corrections area manages all repair types. Editing suspends the
saved correction's reuse until explicit reviewed save; cancelling retains the
old wording disabled. Explicitly re-enabling an unchanged correction restores
its existing authorization. Management changes do not silently regenerate or
rewrite current Prepared. Content-minimized history distinguishes a trigger
observed, a mapping supplied, and an intended repair produced, without claiming
correctness or causation. A private Download export supports user control with
no retained server copy. The existing live-database deletion and deferred
managed-backup boundaries remain unchanged.

The durable owner ID is the internal constant `local`. The local product has no
account, login, owner selector, or owner-management interface. Accounts remain
deferred until multi-user, device-sync, or hosting boundaries exist.

Personal Corrections are product state, not research collection. Product copy
says **save a Personal Correction**, not “data collection.” Formal evaluation
is deferred. Any renewed research requires a new explicitly approved evaluation
purpose and contract; ordinary use and saved corrections do not authorize
research reuse.

Evidence Collection is fully retired. Its UI, APIs, arming, leases, receipts,
delivery gates, participant-package implementation, administration, and
configuration are unavailable. Historical documentation and Git history remain
for provenance and grant no authority to resume collection or evaluation.

## Ongoing suggestions and automatic private activity history

**Owner direction, 2026-12-13 — selected follow-on, not implemented:**
Save Original and Prepared results on explicit Copy or target delivery. Record
copying as copying, not proof of receipt by another application. Generation or
editing alone does not trigger this outgoing-history snapshot. This is activity
history, separate from explicit Personal Correction saving, and is a separate
piece of work after the initial single-policy preparation increment. Exact
snapshot/provenance, failure handling, inspection, privacy controls and managed
backup/deletion integration require their own bounded contract before
implementation. Existing history privacy, deletion and no-implicit-reuse
boundaries below remain in force; this direction does not activate collection
or authorize historical private-data access.

This is confirmed product direction, not implemented or accepted capability.
Inspection-first assistance highlights possible spelling, grammar and word-choice
issues for inspection. An **issue finding** explains why a passage may deserve
attention and may have no replacement. A **suggestion** is an optional proposed
alternative, not the finding itself. Findings are hypotheses, not confirmed errors
or verified speech; unmarked wording is not a correctness guarantee. General
grammar/style advice does not substitute for passage-supported spoken-word recovery.

The owner may inspect, keep wording, manually edit, or explicitly apply an offered
replacement. Findings never silently rewrite text or block editing, copying or
delivery. This is an ordinary optional workflow, not randomized trial assignment
or a time-limited experiment. Failures leave editing and copying independent.
Retain spending safeguards, bounded requests and no automatic retries; exact
checker/provider configuration and application timing remain unresolved.

**Historical owner amendment, 2026-11-12 (editing surface superseded by the
December 2 Prepared workflow; ordinary-use boundary retained):** Initial inspection and explicit alternative
application target current Original, without requiring generated Prepared or
completion of automatic Smart. Inspection alone does not invalidate confirmed
Prepared; changing Original follows the existing Prepared/Outgoing invalidation
contract. The owner will use the feature normally and see how it goes, rather
than undertake a separate effectiveness assessment. No required benchmark,
paired comparison, repetition schedule, effort report or effectiveness sign-off
is a prerequisite for ordinary use. Useful saved-correction influence, fewer
repeated repairs and less total effort remain product goals, not mandatory
measurement work. Correctness, safety, privacy and operational verification remain
required; this decision neither claims effectiveness nor expands collection or
private-data permission. See the [ordinary-use boundary](docs/personal-corrections-execution-guide.md#ordinary-use-boundary).

Start history prospectively. Automatically retain Sayloom input passages,
generated results, findings, suggestions, inspection/application/dismissal actions,
applied/reversed corrections, final wording, and relevant settings/timing, keeping
their provenance distinguishable rather than overwriting earlier values. History
records what happened, not verified spoken wording or permission to reuse text in
later requests. Exact event representation and recording mechanics remain
unresolved implementation-contract work; this adds no source outside Sayloom or
new inference-reuse permission.

History stays private outside Git without automatic cloud sync and remains
until explicit deletion. Visible pause/private-passage controls exclude the
passage from retained history; they are not an offline/provider-privacy promise.
Uncertain or intentionally revised passages retain their labels rather than
being silently removed. Credentials and unrelated machine/application data
are excluded.

Include private managed backup and tested restore. Deletion must cover managed
backup copies and must not be undone by restoring one. User-created exports
and provider-side retention are outside that guarantee. Exact storage locations,
recording-failure behavior, pause semantics, deletion/restore mechanics and
provider/spending configuration require the bounded implementation contract
before activation; this document does not select them.

Keep existing trial records and conversational-review records intact and
separately accessible; do not import, combine or reclassify them automatically.
Retain the conversational review tool as a standalone local surface and add
accessible review of new Sayloom history. Unified UI redesign is not required.
Development-conversation capture remains a separate opt-in aid and is not
expanded by application history. History does not automatically inform later
suggestions, create Personal Corrections, enable training or authorize evaluation.

The retention and reuse boundary is recorded in
[ADR-0003](docs/adr/0003-prospective-activity-history-and-reuse-boundary.md).

## Review and CART display

Reviewing findings on unchanged wording is distinct from reviewing lexical
changes already made. Findings explain possible issues and optionally offer
alternatives; no replacement is required for inspection. Editor, hover, focus
and storage mechanics are not selected here.

When Original is visible, normal review makes every word addition, removal or
replacement discoverable directly from Prepared, including the previous wording
for removals and replacements, and emphasizes uncertainty. Highlighting only the
resulting word is insufficient. Exact visual treatment remains open. AI
confidence is assistance, not proof; the user can edit Original and regenerate
or directly edit Prepared under the approved replacement workflow.

When Original is hidden, the workspace is in CART-style display mode. Prepared
or fail-open text uses the available output space without inline correction
markings. Hiding Original changes presentation only: it does not change the
selected correction mode or silently switch processing behavior.

## User-specific personalization

Personalization belongs exclusively to one user. Information learned from one
person must never affect another person's corrections.

Users can inspect, edit, disable, or delete each saved Personal Correction.
Only an explicitly reviewed and approved Observed → Intended mapping becomes
durable personalization. Its authorization persists across sessions until the
user edits, disables, or deletes it. A reviewed and explicitly saved edit starts
new authorization for the edited mapping.

Private correction profiles and Correction memory may inform inspection-first
assistance and Smart correction, but never core Cleanup. Core Cleanup remains
independently usable and evaluable without an account or user-specific state.
Any future profile-backed Cleanup extension requires its own versioned contract
and correctness, safety and privacy verification and may not weaken the
account-independent Cleanup baseline. It does not require a systematic efficacy
evaluation for ordinary-use adoption.

In the local application, personalization stays in private state owned by
`local`. Personalization does not imply model training, cross-user learning,
evaluation, or consent to use private text for another purpose. Hosted identity
and account isolation remain future decisions for a real hosting boundary.

## Operating Context

The local single-user application is the selected product scope. Hosting and
other users are deferred indefinitely. The hosted requirements below are
retained only for that deferred scope, not an instruction to build or launch it.

### Local application

- Optimized initially for a personal macOS workflow.
- May use user-supplied provider credentials.
- Can publish Outgoing text to local integrations such as Raycast commands.
- Keeps operating data and personalization outside Git in private local state.
- Moves development-state data to
  `${XDG_DATA_HOME:-~/.local/share}/local-text/dev-states/` only through an
  explicit migration; normal startup never migrates it.
- Gives each development state an independent Personal Corrections snapshot.
  New states inherit and verify a transactional snapshot from the eligible
  source explicitly activated for creation before activation.
- Fails initialization when an eligible source exists but inheritance fails;
  when no source exists, reports an empty profile explicitly.
- Performs no post-creation synchronization or backfill, so parallel states may
  diverge.
- Limits UI deletion to the current state. Cross-state purge is a separate
  preview-and-confirm administration action over registered states only.
- Uses protected managed backups with a 30-day default retention and a
  configuration-file override for Personal Corrections and retained Original.
  Live deletion can leave deleted wording in older backups until expiry; neither
  live-database deletion flow removes user-created exports. Protection, expiry
  enforcement and deletion-safe restore require design/verification before activation;
  this is not immediate deletion from every copy or an implemented backup setting.

### Deferred hosted service

- Provides correction, review, personalization, and copying of Prepared text.
- May launch without automated delivery into target applications.
- Requires a separate account and isolation design once hosting creates that
  boundary; the local Personal Corrections contract does not pre-decide it.
- Uses Sayloom-managed third-party AI provider access by default, with clear
  disclosure, appropriate privacy terms, and no provider training on user
  content.
- May support bring-your-own provider keys later.
- Keeps Original and Prepared text ephemeral. It persists only the account
  configuration and user-specific personalization needed for the service.

## Delivery

Local delivery currently uses one explicit command per target and never presses
Return automatically. Outgoing must remain inspectable so the user knows the
exact value an integration will consume.

The initial hosted service may stop at copying Prepared text. Automated hosted
delivery is a future integration problem and does not block the core hosted
offering.

## Success

Sayloom succeeds when it:

- offers passage-supported spoken-word recovery without presenting hypotheses
  as verified speech or confusing recovery with deliberate rewriting;
- usefully spots consequential wording issues, with or without alternatives,
  including useful contextual influence from explicitly saved mappings;
- reduces repeated repairs and total correction/review effort after inspection,
  false alarms, editing, saving, management and recovery costs;
- makes meaning-bearing changes and uncertainty reviewable without disrupting
  CART display;
- prevents confident but harmful corrections from becoming invisible; and
- keeps activity history private, inspectable, recoverable and explicitly
  deletable within its managed scope, with separate control of personalization.

Recovery usefulness and total review/correction effort are joint outcomes.
Issue spotting and saved-correction influence are targets, not implemented or
accepted capabilities. Generic grammar/style improvement cannot replace recovery.
Response availability, historical records or successful source preservation
alone establish neither usefulness nor owner acceptance.

### Ordinary-use adoption

**Owner amendment, 2026-11-18:** The owner will try correction and prompting
approaches in ordinary use and keep what feels useful. This extends the November
12 ordinary-use boundary beyond inspection-first assistance: systematic efficacy
evaluation, benchmarks, controlled comparisons, numerical accuracy thresholds,
scheduled effort reports and effectiveness sign-off are not prerequisites for
trying or adopting improvements. This supersedes earlier mandatory efficacy
qualification and graduation gates; it does not describe unmeasured behavior as
proven or evidence-backed.

Consider intended wording recovered, correct wording preserved, missed repairs,
harmful changes and total review burden separately, without requiring the owner
to collect measurements. Fluency alone is not success. Correctness, safety,
privacy and operational verification remain required. Methods and unresolved
accuracy questions stay open rather than becoming claims or mandatory research
work. This product direction does not activate experiments, private-data reuse,
provider calls or runtime changes; each remains subject to its applicable
authorization boundary. Any formal evaluation remains separately authorized.

## Capabilities and Constraints

### Current implementation boundary

**Local inspection implementation, November 18, 2026:** The unpushed
`feat/196-safe-inspection` branch contains bounded normal-route findings and
chosen-alternative application, occurrence-sensitive lifecycle, failure-only
Retry and memory-only Original Undo/Redo. Its reported 227 offline checks do not
establish native-browser acceptance, usefulness, cost or release readiness.
Browser acceptance is deferred. This is not a statement that these capabilities
are merged or activated. Broader saved-correction and prospective-history
obligations remain outstanding.

The published phrase-alternatives trial branch is experimental source, not a
main delivery, completed trial or proof of benefit. Inspection-first findings,
optional suggestions, useful saved-correction influence, prospective automatic
history and managed history backup/restore remain planned work. Technical and
operational reconciliation remain outstanding; no checker is
selected. Existing trial permissions and budgets do not activate that work.

The current checkout is a useful local-first stage, not the complete product
described above. It provides an editable Original, a generated result named
**Prepared**, explicit outgoing selection, fail-open behavior, prompt
versions, inspectable failures, and local target commands.

Current automatic Cleanup is the Conservative implementation stage and rejects
lexical additions, removals, substitutions, duplication, or reordering. The
checkout also contains a single-method experimental Smart path and review
machinery, but not the broader automatic Smart strategy described by
this contract. The expanded Cleanup baseline, user-scoped learning, hosted
accounts, hosted provider management, and the hosted service are not
implemented unless later technical evidence says otherwise.

The checkout contains no live Evidence Collection Workspace, runtime,
participant-package, administration, or configuration behavior.

The current implementation uses **Prepared** for the generated or explicitly
user-confirmed result and reserves **Outgoing** for the exact selected delivery
value. The [bounded Prepared-confirmation delivery](https://github.com/dmclark/sayloom/pull/167)
records optional atomic selected-replacement saving. It does not complete
ordered mixed mappings, successful Smart-repair saving, contextual reuse, or
complete-loop acceptance. Runtime acceptance remains unverified.

The December 2 direct Prepared editing workflow is approved future behavior,
not an application change made by this documentation reconciliation. The
confirmation interaction, separate Original review and outgoing selector remain
implementation gaps until separately authorized replacement and verification.

### Durable constraints

- **Never block the user:** Original remains available, and unavailable or
  failed processing must leave a usable path forward.
- **User authority:** Sayloom proposes intended wording; it does not claim to
  know what was spoken or override the user's correction.
- **Private by default:** Dictated text, generated text, credentials, databases,
  logs, and other operating data never enter Git.
- **Local ownership:** The durable local owner ID is `local`; no local account,
  login, or owner UI exists.
- **State isolation:** Development states hold independent Personal Corrections
  snapshots and may diverge after creation; they do not share one live database.
- **Credential separation:** API keys remain in protected shared configuration,
  never in a Personal Corrections database or export. Keychain is deferred.
- **Explicit learning control:** No cross-user learning, model training, or
  repurposing of private text follows from ordinary product use.
- **Repository hygiene:** Commit project context deliberately; never add
  credentials, private machine paths, or copied predecessor implementation.
- **Neutral technical identity:** Package and machine-level identifiers remain
  decoupled from the Sayloom display brand.
- **No startup migrations:** Normal application startup checks schema state but
  does not migrate or seed databases and does not move development-state files.
- **Controlled local lifecycle:** Validated changes use the controlled
  verify-then-restart workflow rather than hot reload.
- **Predecessor isolation:** Sayloom never inspects, modifies, stops, or reuses
  the predecessor's private runtime state.

## Deferred decisions

The following remain open and must not be presented as committed behavior:

- Exact future correction and polishing modes beyond Cleanup and Smart
  correction.
- Exact Cleanup lexical eligibility, abstention, and graduation thresholds.
- The technical method for detecting and presenting uncertainty.
- Prepared editing: bounded production comparison/derivation, source/saved-item
  lineage, API/receipt/migration cutover and warning configuration mechanism.
  The provisional anchor default, passage/replacement timing and volatile-draft
  policy above are settled; production accessibility still requires validation.
- Evidence-source selection and prompting methods, including phonetic support,
  prior-passage reuse and any Google integration; potential usefulness is not
  established effectiveness or permission to access private data.
- The hosted target-integration mechanism.
- Exact history storage, recording-failure behavior, pause semantics and
  restore-safe deletion mechanics; prospective history itself is selected
  product direction, not deferred optional scope.
- Timing and design of hosted bring-your-own-key support.
- Personalization methods and retention controls beyond the confirmed first
  Personal Corrections contract.
- Hosted accounts, device sync, and their ownership boundary until a real
  multi-user, synchronization, or hosting requirement exists.
- Keychain storage for API keys.
- Managed-backup protection, override scope, legacy deadlines, expiry including
  stopped-service behavior and restore safeguards under the selected configurable
  30-day retention policy. Any new durable deletion bookkeeping needs an explicit
  retention contract; do not silently add private-text audit copies.
- Any renewed research or evaluation purpose and contract.

## Evidence on Hand

- The confirmed product interview and decision ledger in
  https://ampcode.com/threads/T-01a05f4e-9fac-71ec-96dc-2fea35b0d4e4.
- The accepted Personal Corrections ownership and state-portability decision in
  [`docs/adr/0002-personal-corrections-ownership-and-state-portability.md`](docs/adr/0002-personal-corrections-ownership-and-state-portability.md).
- The confirmed Cleanup, Smart, evaluation, and participant-boundary ledger in
  https://ampcode.com/threads/T-3a6a2274-45b0-4568-ae30-9f2f8845818b.
- The owner-confirmed correction authority, context-candidate and ordinary-use
  adoption amendments in the
  [purpose and accuracy interview](https://ampcode.com/threads/T-01a1ebbf-7a02-7407-b156-d275c81ac878).
- `ref:sayloom-product-contract` in the existing `voiceitt-bridge` Mandrel
  project.
- The current repository implementation and its technical documentation for
  verified shipped behavior.
- Superseded roadmap, UX-shape, and transcript-fidelity documents retained as
  historical evidence only.

## Product Principles

1. **Correct intended text, not speech.** Sayloom works from imperfect text and
   never claims to verify audio it does not receive.
2. **Keep the user authoritative.** Users can edit Original, regenerate
   Prepared, directly edit intended wording in Prepared, choose a
   correction mode, and control personalization.
3. **Make meaning-bearing changes reviewable.** Review supports trust without
   interrupting CART display.
4. **Never mix users' learning.** Personalization remains isolated, inspectable,
   and deletable.
5. **Separate current behavior from product direction.** Verified implementation
   facts do not silently narrow the confirmed product outcome.

## Documentation rule

Handoffs, plans, specifications, and Mandrel records should link to this file
and quote only the clauses that constrain their bounded task. They must not
restate a competing product narrative. Current implementation behavior,
proposed work, and confirmed product direction must always be labeled
separately.
