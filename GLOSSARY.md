# Sayloom glossary

Sayloom prepares imperfect text while preserving the user's authority over intended meaning. This
glossary names the product artifacts, correction boundaries, evidence tracks, and delivery
milestones.

## Language

**Context**:
The surrounding wording, conversation, and circumstances that help make sense of what someone means.
_Avoid_: Writing domain, selected writing category

**Writing domain**:
A user-selected category describing what the text is for, such as development instructions, a
personal message, or general text. It may be associated with suitable prompts or common vocabulary;
Domain is its short UI label.
_Avoid_: Context, task context

**Original**:
The editable source text supplied to Sayloom.
_Avoid_: Raw text, input copy

**Intended text**:
Wording that the user who produced Original confirms or rewrites to express what they meant. It is
the authority for correction evaluation: one canonical wording may have additional user-confirmed
acceptable variants, and neither a model nor an evaluator may substitute its judgment.
_Avoid_: Ground-truth transcript, inferred intent

**Spoken wording**:
The words and phrases actually spoken, distinct from inferred meaning or later preferred wording.
Final recognition text, a suggestion or a user edit alone is not independent speech verification.
_Avoid_: Fluent paraphrase, inferred intent, automatically verified transcript

**Issue finding**:
A highlighted passage that may deserve inspection, with an explanation and optionally a suggested
alternative. It identifies a possibility, not a confirmed error or verified speech.
_Avoid_: Confirmed repair, automatic correction, verified error

**Suggestion**:
A passage-supported alternative for suspected recognition wording, offered as a hypothesis for the
user to apply or reject rather than an automatic replacement or verified spoken wording.
_Avoid_: Confirmed repair, replacement rule, verified speech

**Activity history**:
A private record distinguishing passage input, generated results, findings, suggestions, user actions and
final wording with relevant settings and timing; it is neither speech verification nor reuse authorization.
_Avoid_: Correction memory, Personal Correction, training corpus

**Cleanup**:
The account-independent, proven correction baseline. A Cleanup version freezes determinate
eligibility and abstention rules for presentation fixes, spelling, and contextually obvious,
effectively unambiguous misrecognitions.
_Avoid_: Presentation-only cleanup, Smart frontier, generic rewriting

**Automatic preparation**:
The single always-on policy for least-change spelling and passage-supported recognition repair,
with abstention when meanings compete and stronger caution for consequential wording. Relevant
explicitly saved mappings are contextual evidence, never replacement commands.
_Avoid_: Polishing, verified speech, unconditional replacement

**Conservative preparation**:
The superseded source-preserving Cleanup stage. It changes capitalization, punctuation,
apostrophes, and whitespace while preserving every lexical word.
_Avoid_: Permanent correction mode, complete Cleanup contract

**Smart correction**:
The earlier selectable frontier for contextual or user-dependent repair, followed by Cleanup.
The single Automatic preparation policy supersedes that policy choice for the current increment.
_Avoid_: Cleanup, rewrite, transcript recovery

**Prepared**:
The current wording for immediate use: generated Prepared when available, otherwise a whole-Original
copy, directly editable by the user. Generated wording, manual corrections and accepted suggestions
remain distinguishable; the approved workflow makes Prepared also Outgoing.
_Avoid_: Cleaned text, output

**Outgoing**:
The exact current Prepared wording available for explicit copying or delivery in the approved
workflow, not a third editor or a separate Original/Prepared source choice.
_Avoid_: Automatically sent text, separately edited output

**Correction method**:
A bounded way for Smart to propose or abstain from frontier repairs. An Automatic correction
strategy selects among multiple correction methods; Cleanup follows frontier repair and is not a
competing correction method.
_Avoid_: Automatic correction strategy, Cleanup

**Automatic correction strategy**:
The complete Smart arrangement that automatically selects among frontier correction methods before
Cleanup produces Prepared.
_Avoid_: Single correction method, manual method selection

**Repair**:
A reviewable lexical addition, removal, or replacement. A repair may be proposed by Smart or
explicitly supplied by the user after either Cleanup or Smart misses intended wording.
_Avoid_: Accepted correction, evaluation evidence

**Recognition repair**:
A proposed correction of wording that recognition rendered differently from what the user intended,
using surrounding context to support word or phrase replacements, additions, or removals.
Correctly spelled words can be recognition errors; unusual wording alone does not establish an error.
_Avoid_: Spelling-only correction, generic rewriting, verified transcript recovery

**Personal Correction**:
A user-reviewed before → intended mapping explicitly saved for later contextual reuse in
preparation and inspection-first assistance.
It may describe a replacement or an anchored addition/removal; it is evidence of the user's
intended wording, not an unconditional replacement rule or research authorization.
_Avoid_: Automatically learned correction, training example, confirmed model output

**Correction trigger**:
The approved before wording that makes a saved Personal Correction a candidate for contextual
reuse. An addition/removal uses a phrase with enough unchanged wording to anchor the change;
the trigger's presence alone does not establish that the correction fits.
_Avoid_: Replacement command, empty alias, applicability restriction

**Anchor**:
Unchanged adjacent wording included to keep an addition/removal's reusable before and intended
phrases nonempty; it is not the edit's location or evidence of contextual applicability.
_Avoid_: Occurrence identity, semantic applicability, optimal context

**Private correction profile**:
Explicitly enabled, user-owned mappings that may inform Automatic preparation and inspection-first
assistance. Disabling the profile suspends reuse without deleting saved corrections.
_Avoid_: Cleanup dependency, memory, training data

**Correction memory**:
Retained knowledge derived through an explicit, separately approved saving interaction. In the
Personal Corrections loop, saved mappings and linked occurrence history provide this knowledge;
ordinary use implies no learning authorization. Only approved reusable mappings inform preparation;
linked occurrence history grants no provider-reuse permission.
_Avoid_: Private correction profile, implicit learning

**Cleanup evaluation**:
Qualification and regression evidence for one frozen, account-independent Cleanup version.
_Avoid_: Smart discovery, historical source-preserving benchmark

**Smart evaluation**:
Discovery and acceptance evidence for one frozen Smart frontier version. It measures both the
frontier's incremental value over Cleanup and the complete Smart-to-Cleanup result against Intended
text.
_Avoid_: Cleanup qualification, unversioned experimentation

**Participant package**:
Historical term for the retired user-controlled external Evidence Collection storage. No live
package implementation, administration, configuration, or runtime behavior remains. Historical
references do not authorize renewed collection or evaluation.
_Avoid_: Current product state, active collection, application state

**Evaluation view**:
A task-specific frozen projection of approved evidence. Cleanup and Smart views may reference the
same observation with different eligibility, targets, and metrics while sharing one global related-
case partition assignment.
_Avoid_: Duplicate collection, interchangeable benchmark

**Current product**:
The product stage that turns Original into Prepared through Conservative preparation, the current
incomplete Cleanup implementation.

**Smart MVP candidate**:
The product stage with a frozen Cleanup baseline, Smart frontier correction, reviewable repairs, and
an explicitly enabled Private correction profile, before the approved private Smart evaluation
passes.

**Evidence-backed Smart MVP**:
A Smart MVP candidate that has passed the separately approved private Cleanup and Smart evaluations.

**Locally proven Smart product**:
The later product stage that has passed the local self-pilot, including any optional Correction
memory scope approved for that stage.

**Partner-demo ready**:
A Locally proven Smart product that has completed the partner-demo readiness stage.
