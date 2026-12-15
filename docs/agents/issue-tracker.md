# Issue Tracker

Actionable work for this repository is tracked as GitHub Issues in the public
`dmclark/sayloom` repository.

## Workflow

- Create actionable work as GitHub Issues in the public `dmclark/sayloom`
  repository.
- Use the private user-owned [**Sayloom** Project](https://github.com/users/dmclark/projects/1) for workflow fields. Use repository labels only for routing signals.
- Keep durable current facts and processes in canonical repository documents
  and qualifying consequential decisions in ADRs.
- Treat Mandrel project `voiceitt-bridge` as unchanged, read-only provenance.
  Never create or update Sayloom records there.
- Do not dual-write work or durable knowledge to Mandrel.

## Selection, delivery and product grouping

- Read Focus for the small ordered selection queue: one Current focus and at most two ordered Recommended next outcomes. Attention owns selection; blank means unselected. Order follow-ons explicitly on their issues/dependency fields and manually within Focus. Completing a prerequisite does not select or start another item.
- Status owns delivery, not permission: Inbox needs triage, Ready has a bounded next deliverable, In Progress means separately authorized work has actually started, Blocked has a named unmet prerequisite to selected delivery, Deferred remains owner-retained but unselected, and Done records bounded closure. Clear Next step and Attention on Done. Deferred work has no immediate Next step.
- Next step names the next concrete deliverable; Priority does not override Attention. Plan steps is optional explanatory text, not a membership gate. Reviewed parallel needs explicit paired deliverables, shared-file/contract/state/verification limits, a coordination owner, an integration condition and dated evidence; it does not add queue capacity.
- Roadmap groups by Product area: Prepare and inspect intended wording; Save, manage and reuse Personal Corrections; Inspect and control private activity history; Copy, deliver and run Sayloom reliably. Assign one primary area and link cross-area obligations in the issue. Include selected delivered milestones alongside remaining/deferred work; keep retired programmes accessible in Archive/All issues without an area.
- Outcome records closure reasons: Shipped is bounded engineering/document/decision delivery, Superseded is a replaced contract, Won't Fix is no longer planned, and Duplicate is another record for the same work. Retiring work does not pass its historical checklist or establish installed acceptance. The legacy Automatic correction prototype option remains historical only.

## Keep current records consistent

- When recording selection, delivery or supersession, reconcile the affected current issue summary, evidence, surviving-requirement destinations, dependencies and Project fields in the same task. Replace contradictory current summaries and preserve clearly labeled historical text, comments, checkboxes and WIP.
- Before closing obsolete work, establish and link the current destination of each surviving requirement. Hold only the affected closure when a destination is missing. Administrative closeouts are not artificial implementation dependencies. Keep engineering completion, publication, installed acceptance and activation separately qualified.
- Refresh target issues/comments, native relations, Project fields/configuration and the repository baseline before applying an approved package. Preserve intervening edits; hold and redraft conflicting targets rather than overwrite them.
- Keep unpublished ticket references symbolic until ticket publication is separately approved. Do not create remote placeholders or Project draft items merely to display a selection. Exact cleanup, ticket publication and implementation/delivery/activation retain their separate applicable approval boundaries. No recurring automation or automatic promotion is selected.
