# Documentation map

Use this page to determine a file's documentation lifecycle before relying on
it. A document can be current without being product authority: its authority is
limited to the scope stated in that document.

[`PRODUCT.md`](../PRODUCT.md) is the sole authority for product vision,
positioning, roadmap direction, audience, and scope. The root-level
[`GLOSSARY.md`](../GLOSSARY.md) defines current domain vocabulary,
[`README.md`](../README.md) describes the current implementation and development
workflow, and [`DESIGN.md`](../DESIGN.md) contains the repository's design-system
reference. GitHub Issues own actionable work, and the private **Sayloom** Project
owns workflow state.

## Lifecycle convention

- **Current authority** defines an active contract, plan, protocol, or process
  within its stated scope.
- **Active reference** describes current implementation, workflow, or research
  input but does not set product direction or authorize operations.
- **Draft** is unfinished collateral and must not be used as an approved
  commitment or invitation.
- **Historical** is retained for provenance only. It may describe the state at
  a named revision, but it does not authorize current work.

Current documents remain directly under `docs/` or in a purpose-specific
current directory such as `docs/agents/`. Unfinished collateral lives under
`docs/drafts/`, and superseded or completed material lives under
`docs/archive/`. Do not add lifecycle suffixes such as `-current` or
`-superseded` to filenames; moving a file between these directories is the
lifecycle transition.

One historical exception is the retired Evidence Collection contract: it remains
at its existing path rather than under `docs/archive/` so established links keep
their provenance. Its prominent warning states that no live tooling remains and
that it grants no current authority.

This map is the canonical lifecycle inventory for `docs/`. When a document's
lifecycle changes, move both the file and its entry here. Historical Markdown
documents also keep a prominent warning at the top so direct links remain safe.
More specific status, scope, and authorization limits belong in the document
itself rather than being duplicated here.

## Current authorities

| Document | Authority |
| --- | --- |
| [Personal Corrections ownership and state portability decision](adr/0002-personal-corrections-ownership-and-state-portability.md) | Accepted ownership, explicit saving, isolation, portability and deletion boundaries; selected inspection-first contribution extends the retained Smart surface without activating implementation or changing internal dependency order. |
| [Prospective activity history and reuse decision](adr/0003-prospective-activity-history-and-reuse-boundary.md) | Prospective private history, separate reuse authorization, historical-record separation, and managed history backup/restore/deletion requirements. Implementation mechanisms and activation remain separately gated. |
| [Personal Corrections execution guide](personal-corrections-execution-guide.md) | Current live-owner map, bounded #209/#224/#211/#210 delivery status, preserved save/management controls and internal dependency order. #212 acceptance and broader privacy/history/activation remain outstanding; overall priority belongs to the product implementation plan. |
| [Personal Corrections implementation specification](personal-corrections-implementation-spec.md) | Approved bounded contract and provider-free Original review/save technical design, with retained broader reuse, management/privacy and inheritance references. Broader design, operational decisions and acceptance remain outstanding; design approval selects no build work. |
| [Product implementation plan](product-implementation-plan.md) | Selected inspection-first assistance, merged bounded Prepared workflow and staged private history/review; retained #197 sequencing, history purpose/content boundaries and separate recording activation requirements. Bounded delivery does not complete #212 acceptance or #188 history/activation. |
| [Unresolved findings contract](unresolved-findings-contract.md) | Owner-approved planned #197 supply, validation, binding and chosen-alternative behavior, finite generation budget, bounded completion gates and interim use before history. Not an implementation or execution authorization. |
| [Provider response-screening protocol](provider-response-screening-protocol.md) | Reusable synthetic response-reliability procedure; each run needs fresh explicit privacy, spending and execution approval. Not application qualification or activation authority. |
| [Raycast Target Management redesign implementation specification](raycast-target-management-implementation-spec.md) | Review-ready implementation contract for installed-application discovery, managed target lifecycle, readiness, safety, migration, and isolated real-device acceptance. |
| [Agent issue-tracker guidance](agents/issue-tracker.md), [triage labels](agents/triage-labels.md), [domain-doc guidance](agents/domain.md), and [workflow preferences](agents/workflow-preferences.md) | Current repository workflow guidance within each file's scope. |

## Active references

| Document | Use |
| --- | --- |
| [Development screenshot](images/sayloom-development.png) | Supporting image used by the root README, not an authority. |
| [Correction modes and fallback routing decision](adr/0001-correction-modes-and-fallback-routing.md) | Verified implementation and routing history. Its Conservative/Smart product boundary is superseded and must not authorize new work. |
| [Automatic correction prototype specification](automatic-correction-prototype-spec.md) and [evaluation map](evaluation-mvp-map.md) | Deferred programme references with historical evaluation criteria; both Smart-evaluation toolchains are retired. No separate effectiveness assessment is required for ordinary use; the later [#197-specific completion gate](unresolved-findings-contract.md#completion-gates-and-deferred-evaluation) does not revive this programme. These files grant no current collection, provider, evaluation, or pilot authority. |
| [Smart correction continuity and resilience specification](smart-correction-continuity-and-resilience-spec.md) | Parked design requiring reconciliation with the current Prepared workflow and provider decisions before any build selection. Retains its target requirements; it grants no implementation or operational authority. |

## Draft collateral

| Document | Status |
| --- | --- |
| [Privacy-safe runtime diagnostics](runtime-diagnostics-spec.md) | Deferred draft/reference for #191, retaining confirmed scope decisions and proposed mechanics pending review; no implementation or operational authority. |
| [Partner participant invitation](drafts/partner-participant-invitation.md) and [rendered PDF draft](drafts/partner-participant-invitation-draft.pdf) | Working draft with unresolved bracketed details; not participant-ready. |
| [Partner demonstration](drafts/partner-demo.html) | Illustrative demonstration collateral, not efficacy evidence or authorization. |

## Historical and superseded material

| Document | Superseded or completed by |
| --- | --- |
| [Architecture review, September 24, 2026](archive/architecture-review-2026-09-24.html) | Historical deepening proposals for the then-current architecture, including retired Evidence Collection and automatic-strategy owners. Provenance only; not current ownership or authority to implement the proposals. |
| [Contextual intended-wording repair research](archive/contextual-intended-wording-repair.md) | Historical exploratory findings dated 2026-10-09, with private wording omitted; not a selected strategy or current product authority. |
| [Frozen provider-screening reference bundle](archive/provider-response-screening/README.md) | Historical synthetic fixtures, source configurations and non-executable runner; the current response-screening protocol governs separately authorized reuse. Historical approval/pricing fields grant no new execution permission. |
| [Intended-meaning evidence collection contract](intended-meaning-evidence-collection-contract.md) | ADR-0002 and the live Personal Corrections direction. Retired historical contract retained at its current path; no live collection or participant-package tooling remains, and it grants no collection or evaluation authority. |
| [Automatic strategy evaluation harness](archive/automatic-strategy-evaluation-harness.md) | Retired Smart-evaluation harness and evaluation-only adapters; implementation and dedicated tests removed. Former criteria are provenance, not a required ordinary-use assessment or a passed gate. |
| [Correction benchmark pipeline](archive/correction-benchmark-pipeline.md) | Retired fixed eight-arm Smart scaffold; implementation and dedicated tests removed without a completed product binding or private run. |
| [Cleanup resilience and local evaluation design](archive/cleanup-resilience-evaluation.md) | Abandoned source-preserving corpus and benchmark path. No current evaluation model is authorized; renewed research requires a new approved purpose and contract. |
| [Cleanup benchmark protocol version 1](archive/cleanup-evaluation-benchmark-v1.json) | Historical machine-readable artifact from the abandoned source-preserving evaluation path. |
| [Cleanup benchmark protocol version 2](archive/cleanup-evaluation-benchmark-v2.json) | Historical machine-readable protocol from the retired benchmark and canary toolchain; non-operational. |
| [Cleanup evaluation corpus contract](archive/cleanup-evaluation-corpus-contract.md) | Historical contract retained for provenance after its benchmark consumers were removed; non-operational. |
| [Cleanup evaluation successor protocol](archive/cleanup-evaluation-successor-protocol.md) | Historical narrative protocol from the retired benchmark and canary toolchain; non-operational. |
| [Product roadmap](archive/roadmap.md) | `PRODUCT.md`, ADR-0002, and the current Personal Corrections execution guide. |
| [UX shape plan](archive/shape-plan.md) | `PRODUCT.md`; retained as historical UX evidence. |
| [Transcript fidelity specification](archive/transcript-fidelity-spec.md) | `PRODUCT.md`; retained as historical research evidence. |
| [First correction model and experiment matrix](archive/first-correction-model-and-experiment-matrix.md) | Automatic-strategy specification, map, and harness. |
| [Hosted AI delivery research](archive/hosted-ai-delivery-privacy-unit-economics.md) | Historical provider research based on the superseded single-model proof; revalidate all volatile facts before reuse. |
| [Handoff prompt template](archive/handoff-prompt-template.md) | Predates the GitHub/repository cutover and incorrectly assigns reusable project context to Mandrel. Use current repository guidance instead. |
| [Mandrel-to-GitHub migration plan](archive/mandrel-to-github-migration-plan.md) and [completion report](archive/mandrel-to-github-migration-report.md) | Completed migration record; current workflow authority is repository guidance and the agent documents above. |
