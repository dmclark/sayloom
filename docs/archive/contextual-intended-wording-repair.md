# Contextual intended-wording repair in Sayloom: exploratory research

> **Historical exploratory research — 2026-10-09.** Retained for provenance,
> not a selected strategy, current product authority, or authorization for
> implementation, experiments, provider calls, or private-data reuse. Findings
> and open questions below reflect the research date, not current decisions.
> See [`PRODUCT.md`](../../PRODUCT.md) for current product authority and the
> [documentation map](../README.md) for lifecycle status.

Research date: 2026-10-09. Primary-source literature and official documentation; no experiments or implementation performed. This publication-safe version omits private dictated wording, its conversational interpretation, and machine-specific source-checkout details. The original private report remains separate and unchanged.

## Finding in brief

Contextual text repair is a credible research direction, not an established reliable method for this product. The useful strategy is to combine context-supported wording candidates with plausible recognition confusions, preserve already-correct text, and leave uncertainty unresolved or ask for confirmation. Research demonstrates both improvements and harmful overcorrection. Semantic plausibility alone does not establish intended wording.

## Scope and provenance

- Sayloom receives text, not audio. Do not assume audio, recognition confidence, N-best alternatives, or an ASR lattice are available.
- The whole current draft supplies context. Writing domain guides terminology; it does not expand correction authority. Outside context and user guidance are optional enhancements, not prerequisites.
- Broader speech-to-prose rewriting is deferred. Repair is not permission to paraphrase, improve arguments, invent facts, or perform commands mentioned in the draft.
- No repair algorithm, provider, evaluation method, threshold, or interaction design has been selected. The approaches below are options for discussion, not decisions.
- The original research used supplied constraints from a separate source checkout with an uncommitted product-requirements addition. No source-state files or runtime were needed or inspected. The publication checkout is not a reconstruction of that historical state.
- The original Markdown report was an ignored research artifact. This public historical version is not an authoritative specification or domain document.

## Limits of the private conversational evidence

The original report discussed an owner-confirmed conversational interpretation of imperfect recognition text. The private dictated wording and proposed interpretation are excluded from this publication; no replacement example or synthetic case is supplied.

The owner confirmed the proposed interpretation in that one conversational instance. This is not evidence of a repeatable automated repair method, a calibrated confidence estimate, an acoustic reconstruction, or permission to silently make similar substitutions elsewhere. The confirmation did not establish a verified clean version of every word in the utterance. Discussion evidence does not authorize benchmark, evaluation, or Personal Correction reuse.

An observable, reusable description of the strategy—not a claim about hidden model reasoning—is:

1. Consult recent conversation to identify the ongoing activity and relevant references.
2. Consider task vocabulary that makes an interpretation coherent in the supplied setting without treating coherence as proof of intent.
3. Consider possible recognition confusions in wording and word boundaries. Without audio, phonetic resemblance can only be estimated from text, not acoustically verified.
4. Compare the contextual interpretation with the literal text and other plausible readings. A literal reading may remain legitimate in a different context.
5. Surface uncertainty and obtain confirmation when the evidence does not warrant an unqualified interpretation.

For Sayloom, recent conversation is an example of optional outside context. The whole draft remains the baseline contextual input even when no conversation is available. Knowing a term's spelling can support a wording repair; knowing a workflow does not authorize executing it.

## Primary-source evidence

### 1. Contextual task vocabulary, phonetic similarity, and confirmation

Asano et al., **Contextual ASR Error Handling with LLMs Augmentation for Goal-Oriented Conversational AI**, COLING Industry 2025.

- Published paper: https://aclanthology.org/2025.coling-industry.32.pdf
- Publication record: https://aclanthology.org/2025.coling-industry.32/
- Readable author version: https://arxiv.org/html/2501.06129v1

The method uses dialogue state and task lists, re-ranks ASR N-best hypotheses using lexical/semantic similarity, and falls back to phonetic matching against context. GPT generates task variants offline; this is not unrestricted live LLM rewriting. Sections 3.1–3.3 include triggering restrictions and no-correction outcomes. Section 4.2 explicitly uses **“Did you mean <correction>?”** in deployment.

Important counter-evidence to an abstract-only reading: published Table 2 shows combined baseline versus proposed precision **0.56 → 0.37**, recall **0.18 → 0.54**, F1 **0.27 → 0.44**, and false-positive rate **0.01 → 0.04**. These are absolute proportions; the recall difference is 36 percentage points, not 36% relative. Table 4 mean WER worsens **0.015 → 0.020** (1.5% → 2.0%). The authors' objective is identifying the requested task, and a correction can count as correct by matching the task option, not only the transcript. Section 4.1.2 attributes **51% of false positives** to prioritizing narrow context. Correct requests to leave the system or become more specific could be incorrectly pulled toward expected tasks.

**Evidence strength:** direct published empirical support for contextual task recovery and a confirmation interaction; limited transfer to faithful open-ended draft repair. N-best availability, constrained task space, private data, and manual annotations matter. Observational user-rating results do not prove false positives harmless or establish an abstention threshold.

### 2. LLM post-correction and output constraints

Ma et al., **ASR Error Correction using Large Language Models**, author manuscript v2, 2025.

- https://arxiv.org/html/2409.09554v2
- https://arxiv.org/abs/2409.09554

Sections II–III compare supervised and zero-shot correction and unrestricted generation with N-best-constrained selection, closest-candidate mapping, and lattice constraints. The paper explicitly warns that unconstrained output can replace words with synonyms rather than faithful corrections. Section II-C says 1-best-only prompting may degrade performance. N-best hypotheses supply alternatives grounded in recognition, not merely additional conversational history. Section VI-E investigates possible benchmark contamination and reports indications for GPT-4 on some public corpora.

**Evidence strength:** direct comparative experiments across multiple datasets and ASR systems support post-correction feasibility and the utility of constraints. They do not validate draft-only correction in Sayloom. ASR-derived N-best/lattice methods cannot be imported as-is; LLM-generated alternatives are not equivalent to acoustically grounded ASR alternatives. Prompt instructions also are not hard decoding constraints.

### 3. Explicit learning not to change ambiguous inputs

Udagawa et al., **Robust ASR Error Correction with Conservative Data Filtering**, EMNLP Industry 2024.

- https://aclanthology.org/2024.emnlp-industry.20/
- https://arxiv.org/html/2407.13300v2

The authors filter training pairs by whether the target improves linguistic acceptability and is inferable from available evidence. Rather than simply discarding unsuitable pairs, they replace the target with the source, explicitly training no-change behavior. Section 3 cautions that edit distance is not a suitable standalone measure of inferability.

For Swallow-Mistral 7B across 21 internal Japanese benchmarks, Table 2 reports macro-average CER **11.84% original → 12.51% without filtering → 11.69% with combined filtering**. Changed-hypothesis frequency falls from **43.0% to 13.9%**. Combined filtering improves CER over the original on **15/21** test sets, not all of them. A second model shows similar conservative benefits, but the best filter varies.

**Evidence strength:** published empirical evidence for learned no-change behavior and overcorrection risk in out-of-domain deployment. Transfer is limited by Japanese-only experiments, internal data, supervised training, and source phonemes obtained from the ASR system. A model's linguistic acceptability score is not proof of user intent. Copying an input is an abstention mechanism, not calibrated confidence or a clarification UI.

### 4. More conversational context can hurt

Xu et al., **Large Language Models based ASR Error Correction for Child Conversations**, Interspeech 2025.

- https://www.isca-archive.org/interspeech_2025/xu25g_interspeech.pdf

Section 4.3 reports that including previous predicted utterances worsens WER relative to correction without context across their tested conditions. Error propagation is offered as a plausible explanation, not experimentally isolated causation. Training uses ground-truth preceding utterances while testing uses inferred ones, an important mismatch. Table 3 also contains an exception to the prose claim that three prior utterances always perform worse than one: non-fine-tuned Whisper overall WER is **38.06% with one versus 37.79% with three**. That exception does not establish a benefit over no context; it cautions against repeating the prose categorically.

**Evidence strength:** published, directly relevant negative evidence against assuming conversational context monotonically improves correction. Child/adult conversation datasets and this particular model/training setup are not Sayloom drafts.

### 5. Decoder-time contextual biasing is distinct from text repair

Google Cloud, **Improve transcription results with model adaptation**:

- https://cloud.google.com/speech-to-text/docs/adaptation-model

Official documentation describes phrase sets, custom vocabulary/classes, and boosts that increase the likelihood of particular transcriptions while recognizing audio. Under “Set boost values,” it warns that stronger boosts can reduce false negatives but increase false positives: phrases appear in the transcript even when absent from audio.

**Evidence strength:** authoritative evidence of the API's intended behavior and documented risk, not an independent accuracy benchmark. For Sayloom this is a useful distinction and warning, not a directly usable repair path or a provider recommendation. Upstream ASR biasing would require a different integration boundary.

## Viable text-compatible approaches to discuss

| Approach | Why it could fit | Principal limitations |
|---|---|---|
| Conservative draft-conditioned LLM post-correction | Operates on the received text and whole draft; can consider multiword confusions and optional domain terminology without a mandatory personal corpus. | Fluent reinterpretation, synonym substitution, model/prompt variability, and lack of acoustic evidence. “Only repair errors” is not an enforceable guarantee. Direct Sayloom evidence is absent. |
| Context-backed candidate/span repair with lexical and text-derived phonetic support | Candidate terms can come from the whole draft and optional domain/user context; pronunciation plausibility can help distinguish repair from merely topically attractive rewriting. | Grapheme-to-phoneme estimates do not recover spoken audio. Narrow context can suppress legitimate new wording. Multiword confusions, omissions, names, accents, and multiple pronunciations complicate matching. Similarity is not intent. |
| Selective repair with explicit original/no-change outcome and optional confirmation | Keeps uncertainty visible; both the owner example and contextual deployment illustrate proposing an interpretation rather than assuming it. Conservative training literature supports learning when not to edit. | Confidence calibration remains unresolved. Extra model passes or self-reported confidence are not independent proof. Confirmation adds friction; unchanged output can conceal missed errors. No interaction or threshold is selected. |
| Supervised correction with conservative no-change examples | Could learn recurring real error patterns and explicit preservation behavior if suitable authorized pairs become available. | Requires representative data and privacy-safe provenance; unconfirmed synthetic “intended” targets can teach invention. Domain and upstream-ASR drift remain risks. Not a prerequisite for initial investigation. |

These are overlapping design dimensions, not mutually exclusive packages. Constrained ASR N-best selection is well motivated in the literature but unavailable under the supplied text-only contract unless upstream inputs change. A hard glossary substitution table is narrower than the desired contextual smartness and can overcorrect legitimate literal wording.

## Abstention, authority, and unresolved questions

Possible safeguards—not selected product requirements—include retaining the original as a candidate, limiting proposed edits to evidence-supported spans, preserving names/numbers/negations unless the repair itself is supported, and leaving competing plausible readings unchanged or asking a targeted question. These mitigate risk but do not prove correctness. Domain familiarity and optional user instructions must not become authority to invent missing content or rewrite prose.

The confirmed example has unusually helpful conversational/task evidence. No inspected source establishes reliable recovery of that particular phrase from the draft alone. We lack Sayloom-specific results, an accepted error/ambiguity boundary, and evidence that a model's confidence distinguishes supported repair from coherent invention. Audio-grounded evidence in several papers is stronger than Sayloom's text input permits. Published gains use different objectives (task identification, WER, CER, linguistic acceptability), so their figures cannot be combined into a product reliability claim.

Potential next discussion: what should happen when context strongly suggests an interpretation but the literal text remains valid—preserve, propose, or request confirmation? Which contextual evidence supports a wording repair without expanding its authority? How should missing optional context affect behavior? These questions can narrow later investigation; this report chooses neither an algorithm nor an evaluation method.

## Research and delivery record

The original October 9 research was performed directly in its research thread, without delegation or creating another thread. Sources were read from author papers, conference publication records/PDFs, and official documentation. The contextual paper's published numerical tables were checked rather than relying on its optimistic abstract. A local PDF-extraction attempt lacked `pdftotext`; its temporary directory was removed, and the published PDF was inspected through the page-reading tool instead. No application tests were appropriate for that research-only artifact. That research did not change authoritative docs, code, tickets, provider settings, Git history, or runtime state. Later documentation publication does not constitute new research or validation of current provider or product behavior.
