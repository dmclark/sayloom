/* Volatile editor evidence. No alignment, substring relocation or durable drafts. */
(() => {
  "use strict";
  const chars = value => Array.from(value);
  const size = value => chars(value).length;
  const slice = (value, range) => chars(value).slice(range.start, range.end).join("");
  const range = (start, end) => ({ start, end });
  const touches = (a, b) => a.start <= b.end && b.start <= a.end;
  const overlaps = (a, b) => a.start === a.end || b.start === b.end
    ? touches(a, b) : a.start < b.end && b.start < a.end;
  const uuid = () => crypto.randomUUID();
  const sameBinding = (a, b) => b && Object.keys(a).every(key => a[key] === b[key]);
  const equal = (a, b) => a === b || (a !== null && b !== null
    && typeof a === "object" && typeof b === "object"
    && Array.isArray(a) === Array.isArray(b)
    && Object.keys(a).length === Object.keys(b).length
    && Object.keys(a).every(key => Object.hasOwn(b, key) && equal(a[key], b[key])));
  const sentencePreview = (text, change) => {
    const value = chars(text);
    const point = change.start;
    if (change.start === change.end && /[.?!\r\n]$/u.test(value.slice(0, point).join("").trimEnd())
      && value.slice(point).join("").trimStart()) return "";
    let start = point, end = point;
    while (start > 0 && !/[.?!\r\n]/u.test(value[start - 1])) start--;
    while (end < value.length && !/[.?!\r\n]/u.test(value[end])) end++;
    const sentence = value.slice(start, end + 1).join("").trim();
    // Retain bounded optional context, never a second historical passage per occurrence.
    return size(sentence) <= 500 ? sentence : null;
  };

  class PreparedEditor {
    constructor(original, binding, starting = original, generated = []) {
      this.original = original;
      this.starting = starting;
      this.text = starting;
      this.binding = { ...binding, review_id: uuid(), prepared_revision: 0 };
      this.splices = [];
      this.generated = generated.map(item => ({ ...item, id: uuid(), recognition: true }));
      this.generationRequestId = binding.base_kind === "generated" ? uuid() : null;
      if (!this.generated.length && original !== starting) {
        this.generated.push({ id: uuid(), source_range: range(0, size(original)),
          current_range: range(0, size(starting)) });
      }
      this.undo = [];
      this.redo = [];
      this.transactions = 0;
      this.limited = false;
      this.dirty = false;
      this.composition = null;
    }

    edit(start, end, inserted, { record = true, accepted = null } = {}) {
      if (!Number.isSafeInteger(this.binding.prepared_revision + 1)) return false;
      const removed = slice(this.text, range(start, end));
      // A captured replacement touches evidence even when its net text is equal.
      if (start === end && !inserted) return false;
      const delta = size(inserted) - (end - start);
      if (accepted) {
        // Capture the source before applying the alternative. Empty sides need
        // adjacent unchanged wording; never rediscover that wording by search.
        const prefix = slice(this.text, range(0, start));
        const suffix = slice(this.text, range(end, size(this.text)));
        const left = !removed || !inserted ? size(prefix.match(/\S+\s*$/u)?.[0] || "") : 0;
        const right = (!removed || !inserted) && !left
          ? size(suffix.match(/^\s*\S+/u)?.[0] || "") : 0;
        const sourceRange = range(start - left, end + right);
        const sourceText = slice(this.text, sourceRange);
        accepted = sourceText && size(sourceText) <= 200 && size(sourceText) + delta > 0
          ? { ...accepted, source_range: sourceRange, source_text: sourceText,
            source_revision: this.binding.prepared_revision, change_range: range(start, end),
            current_range: range(sourceRange.start, sourceRange.end + delta),
            occurrence_id: uuid(), observedSentence: sentencePreview(this.text, range(start, end)) } : null;
      }
      const affected = this.splices.filter(s => touches(s.current_range, range(start, end)));
      for (const splice of this.splices) {
        if (!splice.accepted) continue;
        if (touches(splice.accepted.current_range, range(start, end))) {
          splice.accepted = null; splice.mixed = true;
        } else if (splice.accepted.current_range.start > end) {
          splice.accepted.current_range = range(splice.accepted.current_range.start + delta,
            splice.accepted.current_range.end + delta);
        }
      }
      const project = (point, endBoundary = false) => {
        let shift = 0;
        for (const s of this.splices) {
          if (s.current_range.start <= point && point <= s.current_range.end) {
            return endBoundary ? s.source_range.end : s.source_range.start;
          }
          if (s.current_range.end <= point) {
            shift += (s.current_range.end - s.current_range.start)
              - (s.source_range.end - s.source_range.start);
          }
        }
        return point - shift;
      };
      if (accepted) {
        const startingRange = range(project(accepted.source_range.start),
          project(accepted.source_range.end, true));
        if (this.splices.some(s => touches(s.current_range, accepted.source_range))
          || slice(this.starting, startingRange) !== accepted.source_text) accepted = null;
        else accepted.starting_range = startingRange;
      }
      const sourceStart = Math.min(project(start), ...affected.map(s => s.source_range.start));
      const sourceEnd = Math.max(project(end, true), ...affected.map(s => s.source_range.end));
      const currentStart = Math.min(start, ...affected.map(s => s.current_range.start));
      const currentEnd = Math.max(end, ...affected.map(s => s.current_range.end)) + delta;
      this.text = slice(this.text, range(0, start)) + inserted
        + slice(this.text, range(end, size(this.text)));
      this.splices = this.splices.filter(s => !affected.includes(s)).map(s => ({ ...s,
        current_range: s.current_range.start > end
          ? range(s.current_range.start + delta, s.current_range.end + delta) : s.current_range,
      }));
      const one = affected.length === 1 ? affected[0] : null;
      if (affected.some(s => s.retired) || slice(this.starting, range(sourceStart, sourceEnd))
        !== slice(this.text, range(currentStart, currentEnd))) {
        this.splices.push({
          id: one?.id || uuid(), source_range: range(sourceStart, sourceEnd),
          current_range: range(currentStart, currentEnd),
          ancestor: record ? one?.ancestor || null : null,
          retired: affected.some(s => s.retired),
          accepted: accepted && !affected.length ? accepted : null,
          mixed: Boolean(one?.accepted || one?.mixed || affected.length > 1
            || this.generated.some(s => touches(s.current_range, range(sourceStart, sourceEnd)))),
        });
      }
      this.splices.sort((a, b) => a.source_range.start - b.source_range.start);
      this.binding = { ...this.binding, review_id: uuid(),
        prepared_revision: this.binding.prepared_revision + 1 };
      this.dirty = true;
      this.transactions += 1;
      if (record) {
        const edit = { start, removed, inserted };
        if (this.composition) this.composition.push(edit);
        else this.undo.push([edit]);
        this.redo.length = 0;
      }
      if (this.transactions > 256 || this.splices.length + this.generated.length > 64) {
        // Compact lost regions as unsaveable barriers. Their coordinates still
        // bound unaffected gaps, so independent evidence remains reviewable.
        this.limited = true;
        const changed = this.splices.find(s => s.current_range.start === currentStart);
        if (changed) { changed.retired = true; changed.ancestor = null; changed.accepted = null; }
        while (this.splices.length > Math.max(1, 64 - this.generated.length)) {
          let position = 0;
          for (let i = 1; i < this.splices.length - 1; i++) {
            if (this.splices[i + 1].current_range.start - this.splices[i].current_range.end
              < this.splices[position + 1].current_range.start - this.splices[position].current_range.end) position = i;
          }
          const [left, right] = this.splices.slice(position, position + 2);
          this.splices.splice(position, 2, { id: uuid(), retired: true, mixed: true,
            source_range: range(left.source_range.start, right.source_range.end),
            current_range: range(left.current_range.start, right.current_range.end),
            ancestor: null, accepted: null });
        }
        this.transactions = 0;
        this.undo.length = 0;
        this.redo.length = 0;
        if (this.composition) this.composition.length = 0;
      }
      while (this.generated.length > 1 && this.generated.length + this.splices.length > 64) {
        const [left, right] = this.generated.splice(0, 2);
        this.generated.unshift({ id: uuid(), retired: true,
          source_range: range(left.source_range.start, right.source_range.end),
          current_range: range(left.current_range.start, right.current_range.end) });
        this.limited = true;
      }
      return true;
    }

    history(redo) {
      const from = redo ? this.redo : this.undo;
      const to = redo ? this.undo : this.redo;
      const transaction = from.pop();
      if (!transaction) return null;
      let caret = null;
      for (const edit of redo ? transaction : [...transaction].reverse()) {
        const removed = redo ? edit.removed : edit.inserted;
        const inserted = redo ? edit.inserted : edit.removed;
        this.edit(edit.start, edit.start + size(removed), inserted, { record: false });
        caret = edit.start + size(inserted);
      }
      // Replayed edits cannot restore their authorization; disjoint links survive.
      to.push(transaction);
      return caret;
    }

    evidence() {
      if ([this.original, this.starting, this.text].some(t => size(t) > 100000)) {
        return null;
      }
      const manual = this.splices.map(s => s.accepted ? { ...s,
        source_layer: "accepted_source", source_revision: s.accepted.source_revision,
        source_range: s.accepted.change_range, provenance: "accepted_suggestion",
      } : { ...s, source_layer: "starting_prepared",
        source_revision: 0, provenance: s.mixed ? "mixed" : "manual" });
      const project = point => point + this.splices.filter(s => s.source_range.end <= point)
        .reduce((n, s) => n + s.current_range.end - s.current_range.start
          - s.source_range.end + s.source_range.start, 0);
      const generated = this.generated.map(s => ({ ...s, source_layer: "original",
        source_revision: this.binding.original_revision, provenance: "generated",
        current_range: range(project(s.current_range.start), project(s.current_range.end)),
      })).filter(s => !manual.some(m => touches(m.current_range, s.current_range)));
      const generatedBoundaries = this.generated.filter(s => !generated.some(g => g.id === s.id))
        .map(s => ({ source_range: s.source_range, current_range: s.current_range }));
      const changes = [...manual, ...generated].sort((a, b) =>
        a.current_range.start - b.current_range.start);
      if (changes.length + generatedBoundaries.length > 64) return null;
      const regions = changes.map((change, index) => {
        if (change.accepted) return {
          source_layer: change.source_layer, source_revision: change.source_revision,
          source_range: change.accepted.source_range, current_range: change.accepted.current_range,
          starting_range: change.accepted.starting_range,
          splices: [{ source_range: change.source_range, current_range: change.current_range }],
        };
        const source = change.source_layer === "original" ? this.original : this.starting;
        const leftPeer = changes[index - 1];
        const rightPeer = changes[index + 1];
        // Bounded context comes from coordinates, never a search for repeated words.
        const left = Math.min(200, change.source_range.start, change.current_range.start,
          leftPeer ? Math.floor((change.current_range.start - leftPeer.current_range.end) / 2) : 200);
        const right = Math.min(200, size(source) - change.source_range.end,
          size(this.text) - change.current_range.end,
          rightPeer ? Math.floor((rightPeer.current_range.start - change.current_range.end) / 2) : 200);
        return {
          source_layer: change.source_layer, source_revision: change.source_revision,
          source_range: range(change.source_range.start - left, change.source_range.end + right),
          current_range: range(change.current_range.start - left, change.current_range.end + right),
          splices: [{ source_range: change.source_range, current_range: change.current_range }],
        };
      });
      return { changes, payload: {
        correction_contract_version: "personal-correction-v3", binding: { ...this.binding },
        original_text: this.original, starting_prepared_text: this.starting,
        current_prepared_text: this.text, regions, generated_boundaries: generatedBoundaries,
        occurrences: changes.filter(c => c.accepted).map(c => ({
          occurrence_id: c.accepted.occurrence_id, source_layer: c.source_layer,
          source_revision: c.source_revision, source_range: c.accepted.source_range,
          current_range: c.accepted.current_range, provenance: c.provenance, intent: "recognition",
          finding_id: c.accepted.finding_id, alternative_id: c.accepted.alternative_id,
          accepted_source_text: c.accepted.source_text,
        })),
        requested_phrase_ranges: changes.flatMap((c, index) => c.accepted ? [{
          region_position: index + 1, queue_position: 1, source_range: c.accepted.source_range,
        }] : []),
      } };
    }
  }
  class PreparedReview {
    constructor({ editor, list, summary, note, highlights, onChange, onLocate, getEntries,
      onSaved, onConflict, renderExtras, getFindings = () => [] }) {
      Object.assign(this, { editor, list, summary, note, highlights, onChange, onLocate,
        getEntries, onSaved, onConflict, renderExtras, getFindings });
      this.model = null;
      this.rows = [];
      this.reviewState = new Map();
      this.active = false;
      this.latest = false;
      this.sequence = 0;
      this.hasNotice = false;
      this.pending = null;
      this.lastApprovalId = null;
      this.saveState = document.querySelector("#prepared-save-state");
      this.saveButton = document.querySelector("#save-corrections");
      this.retryButton = document.querySelector("#retry-corrections");
      this.saveButton.addEventListener("click", () => this.save());
      this.retryButton.addEventListener("click", () => this.save(true));
      this.sentencePanel = document.querySelector("#prepared-sentences");
      this.sentenceLoad = document.querySelector("#load-sentence-previews");
      this.sentenceState = document.querySelector("#sentence-review-state");
      this.sentenceFields = ["observed", "intended"].map(name => ({
        name, field: document.querySelector(`#${name}-sentence`),
        retain: document.querySelector(`#retain-${name}-sentence`), overLimit: false,
      }));
      const renewSentenceSelection = () => {
        this.pending = null;
        this.rows.forEach(row => { row.checked = false; });
        this.render();
      };
      for (const item of this.sentenceFields) {
        item.field.addEventListener("input", () => {
          item.overLimit = false; renewSentenceSelection();
        });
        item.retain.addEventListener("change", renewSentenceSelection);
      }
      this.sentenceLoad.addEventListener("click", () => {
        if (this.reviewSequence !== this.sequence) return;
        const row = this.rows.find(r => r.checked && this.eligible(r)) || this.rows[0];
        if (!row) return;
        const source = row.change.source_layer === "original" ? this.model.original : this.model.starting;
        const previews = [row.change.accepted ? row.change.accepted.observedSentence
          : sentencePreview(source, row.change_source_range),
          sentencePreview(this.model.text, row.change_current_range)];
        this.sentenceBinding = JSON.stringify(this.model.binding);
        this.sentenceFields.forEach((item, index) => {
          item.overLimit = previews[index] === null;
          item.field.value = previews[index] ?? "";
          item.field.disabled = false; item.retain.disabled = false;
          item.retain.checked = true;
        });
        renewSentenceSelection();
      });
      document.querySelector("#check-corrections").addEventListener("click", () => {
        this.pending = null;
        this.rows.forEach(row => { row.checked = this.eligible(row); }); this.render();
      });
      document.querySelector("#uncheck-corrections").addEventListener("click", () => {
        this.pending = null;
        this.rows.forEach(row => { row.checked = false; }); this.render();
      });
      editor.addEventListener("compositionstart", () => {
        if (this.model) this.model.composition = [];
      });
      editor.addEventListener("compositionend", () => {
        if (!this.model?.composition) return;
        if (this.model.composition.length) this.model.undo.push(this.model.composition);
        this.model.composition = null;
      });
      editor.addEventListener("beforeinput", event => {
        if (["historyUndo", "historyRedo"].includes(event.inputType)) {
          if (event.cancelable) {
            event.preventDefault(); this.history(event.inputType === "historyRedo");
          }
          return;
        }
        this.inputRange = range(size(editor.value.slice(0, editor.selectionStart)),
          size(editor.value.slice(0, editor.selectionEnd)));
        this.inputType = event.inputType;
      });
      editor.addEventListener("keydown", event => {
        if (!(event.metaKey || event.ctrlKey) || event.altKey || event.isComposing) return;
        const key = event.key.toLowerCase();
        if (key !== "z" && !(key === "y" && event.ctrlKey)) return;
        event.preventDefault(); this.history(key === "y" || event.shiftKey);
      });
      editor.addEventListener("input", event => {
        if (!this.model) return;
        if (["historyUndo", "historyRedo"].includes(event.inputType)) {
          editor.value = this.model.text;
          this.history(event.inputType === "historyRedo"); return;
        }
        const before = chars(this.model.text), after = chars(editor.value);
        const untracked = !this.inputRange;
        const untrackedEqual = untracked && this.model.text === editor.value;
        let start = 0, end = before.length, afterEnd = after.length;
        // Only a captured edit range permits preserving disjoint occurrence identity.
        let limit = this.inputRange?.start ?? 0;
        if (this.inputType?.endsWith("Backward")) {
          limit = Math.min(limit, size(editor.value.slice(0, editor.selectionStart)));
        }
        while (start < limit && start < after.length && before[start] === after[start]) start++;
        while (end > (this.inputRange?.end ?? before.length) && afterEnd > start
          && before[end - 1] === after[afterEnd - 1]) { end--; afterEnd--; }
        this.inputRange = null;
        const edit = range(start, end);
        this.invalidate(edit, afterEnd - start - (end - start));
        if (untracked) {
          // A whole-field fallback can derive fresh evidence, not prove saved ancestry.
          this.model.splices.forEach(s => { s.ancestor = null; s.accepted = null; });
          this.reviewState.clear();
          this.rows = [];
        }
        if (untrackedEqual) {
          this.model.splices.forEach(s => { s.retired = true; s.ancestor = null; s.accepted = null; });
          this.model.generated.forEach(s => { s.retired = true; });
          this.model.limited = true;
          this.model.binding = { ...this.model.binding, review_id: uuid(),
            prepared_revision: this.model.binding.prepared_revision + 1 };
        } else this.model.edit(start, end, after.slice(start, afterEnd).join(""));
        this.onChange(edit, afterEnd - start - (end - start));
        this.request();
      });
      editor.addEventListener("click", () => {
        if (editor.selectionStart !== editor.selectionEnd) return;
        const point = size(editor.value.slice(0, editor.selectionStart));
        const rows = this.reviewSequence === this.sequence ? this.rows : [];
        const row = [...rows, ...this.getFindings()].find(r => r.change_current_range
          && r.change_current_range.start <= point && point <= r.change_current_range.end);
        if (row) {
          this.selected = row.key; this.render();
          this.list.querySelector(`[data-key="${row.key}"]`)?.scrollIntoView({ block: "nearest" });
        }
      });
    }

    reset(model) {
      this.sequence++;
      this.model = model;
      this.rows = [];
      this.reviewState.clear();
      this.selected = null;
      this.pending = null;
      this.inputRange = null;
      this.sentenceBinding = null;
      this.sentencePanel.open = false;
      this.sentenceFields.forEach(item => {
        item.field.value = ""; item.field.disabled = true;
        item.retain.checked = false; item.retain.disabled = true; item.overLimit = false;
      });
      this.saveState.textContent = "";
      this.editor.value = model.text;
      this.request();
    }

    invalidate(edit, delta = 0) {
      this.sequence++;
      if (this.saving) this.saveState.textContent =
        `Earlier approval ${this.lastApprovalId} is no longer bound to this review. Inspect its outcome in saved approvals.`;
      this.pending = null;
      this.reviewState.forEach(row => {
        if (!edit || touches(edit, row.expanded_current_range)) {
          row.checked = false; row.reviewChanged = true; row.replacement = null;
          row.requested = null;
        } else if (row.expanded_current_range.start > edit.end) {
          // Keep the cache in current coordinates even while requests coalesce:
          // the next input must invalidate a touched shifted correction/anchor.
          for (const field of ["expanded_current_range", "change_current_range"]) {
            row[field] = range(row[field].start + delta, row[field].end + delta);
          }
        }
      });
    }

    loseReview() {
      this.pending = null;
      this.reviewState.forEach(row => {
        row.checked = false; row.reviewChanged = true; row.replacement = null;
        row.requested = null;
      });
      this.rows = [];
    }

    history(redo) {
      if (!this.model) return;
      this.invalidate();
      const caret = this.model.history(redo);
      if (caret === null) return;
      this.editor.value = this.model.text;
      const offset = slice(this.model.text, range(0, caret)).length;
      this.editor.setSelectionRange(offset, offset);
      this.onChange(null, 0);
      this.request();
    }

    async request() {
      this.latest = true;
      if (this.active) return;
      this.active = true;
      try {
        while (this.latest) {
          this.latest = false;
          const model = this.model, sequence = this.sequence;
          this.reviewSequence = null;
          this.updateSave();
          const evidence = model.evidence();
          if (!evidence) {
            this.loseReview();
            this.hasNotice = true;
            this.note.textContent = "Comparison limit: wording remains editable and copyable. Start a new passage for fresh save evidence.";
            this.render(); continue;
          }
          for (const [key, row] of this.reviewState) {
            if (!evidence.changes.some(c => c.id === row.change.id)) this.reviewState.delete(key);
          }
          const requested = this.rows.filter(r => r.requested).map(r => ({ ...r.requested,
            region_position: evidence.changes.findIndex(c => c.id === r.change.id) + 1,
          }));
          evidence.payload.requested_phrase_ranges = [
            ...evidence.payload.requested_phrase_ranges.filter(p =>
              !requested.some(r => r.region_position === p.region_position)), ...requested,
          ];
          this.note.textContent = "Reviewing changes locally; no provider call. Editing and copying remain available.";
          try {
            const response = await fetch("/api/personal-corrections/candidates", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify(evidence.payload),
            });
            const result = await response.json();
            if (model !== this.model || sequence !== this.sequence
              || (response.ok && !sameBinding(model.binding, result.binding))) continue;
            if (!response.ok) throw new Error("invalid_review");
            this.reviewSequence = sequence;
            this.rows = result.candidates.map(candidate => {
              const change = evidence.changes[candidate.region_position - 1];
              const key = `${change.id}-${candidate.queue_position}`;
              const old = this.reviewState.get(key);
              const same = old && !old.reviewChanged
                && JSON.stringify(old.mapping) === JSON.stringify(candidate.mapping);
              const recognition = Boolean(change.recognition || change.accepted);
              if (result.candidates.filter(c => c.region_position === candidate.region_position).length > 1) {
                const splice = model.splices.find(s => s.id === change.id);
                if (splice) splice.ancestor = null;
                change.ancestor = null;
              }
              const ancestor = change.ancestor;
              const target = ancestor && this.getEntries().find(e => e.id === ancestor.entry_id
                && e.revision === ancestor.saved_entry_revision);
              return { ...candidate, key, change,
                occurrenceId: change.accepted?.occurrence_id || old?.occurrenceId || uuid(),
                // Accept designated the suggestion, not its manually edited descendant.
                intent: old?.change.accepted && !change.accepted && old.intent === "recognition"
                  ? "unresolved" : old?.intent || (recognition ? "recognition" : "unresolved"),
                restriction: old?.restriction || "", requested: old?.requested,
                checked: same ? old.checked : recognition && change.provenance !== "generated"
                  && !old && !model.limited,
                reviewChanged: false,
                replacement: same ? old.replacement : null,
                targetId: same ? old.targetId : target?.id || "",
                detailsOpen: old?.detailsOpen || false,
                applicationInstanceId: result.application_instance_id,
                authorizationGeneration: result.expected_authorization_generation,
              };
            });
            for (const row of this.rows) this.reviewState.set(row.key, row);
            // Candidate identities are volatile too; do not keep an unbounded
            // history of split/merged queue positions after they disappear.
            const visible = new Set(this.rows.map(row => row.key));
            for (const [key, row] of this.reviewState) {
              if (!visible.has(key)) {
                row.checked = false; row.reviewChanged = true; row.replacement = null;
              }
            }
            while (this.reviewState.size > 64) {
              this.reviewState.delete(this.reviewState.keys().next().value);
              model.limited = true;
            }
            this.hasNotice = model.limited || result.comparison_status !== "complete";
            this.note.textContent = model.limited
              ? "Lineage limit: affected regions cannot be saved. Independent changes remain reviewable; all wording stays editable and copyable."
              : result.comparison_status === "complete"
              ? "Edit Prepared for immediate use. Only Save selected corrections remembers wording."
              : `${result.comparison_status}: ${result.unreviewed_regions.map(r => r.reason).join(", ")}. Unreviewed changes cannot be saved; editing and copying remain available.`;
            this.render();
          } catch {
            if (model !== this.model || sequence !== this.sequence) continue;
            this.loseReview();
            this.hasNotice = true;
            this.note.textContent = "Review unavailable. No save was attempted. Prepared remains editable and copyable.";
            this.render();
          }
        }
      } finally { this.active = false; }
    }

    eligible(row) {
      return !row.change.retired && !row.anchorDirty && row.saveable && row.mapping && row.intent === "recognition"
        && size(row.restriction) <= 500 && (!row.targetId || Boolean(row.replacement));
    }

    mappingFields(row) {
      const m = row.mapping;
      return {
        operation: m.operation, reusable_before_text: m.reusable_before_text,
        reusable_intended_text: m.reusable_intended_text,
        before_change_span: m.before_change_span, after_change_span: m.after_change_span,
        applicability_context: row.restriction.trim() ? row.restriction : null,
        replacement: row.replacement || null,
      };
    }

    mappings() {
      const groups = [];
      for (const row of this.rows.filter(r => r.checked && this.eligible(r))) {
        const change = row.change;
        const occurrence = {
          occurrence_id: row.occurrenceId, source_layer: change.source_layer,
          source_revision: change.source_revision, source_range: row.expanded_source_range,
          current_range: row.expanded_current_range, provenance: change.provenance,
          intent: "recognition", generation_request_id: this.model.generationRequestId,
          finding_id: change.accepted?.finding_id || null,
          alternative_id: change.accepted?.alternative_id || null,
        };
        const fields = this.mappingFields(row);
        const key = JSON.stringify(fields);
        let group = groups.find(g => g.key === key);
        if (!group) { group = { key, fields, occurrences: [] }; groups.push(group); }
        group.occurrences.push(occurrence);
      }
      return groups.map(g => ({ ...g.fields, occurrences: g.occurrences }));
    }

    render() {
      const scroll = this.list.scrollTop;
      this.list.textContent = "";
      this.summary.textContent = `${this.rows.length} correction${this.rows.length === 1 ? "" : "s"}`;
      const displayGroups = new Map();
      for (const row of this.rows) {
        const key = row.mapping ? JSON.stringify([this.mappingFields(row), row.intent,
          row.targetId, this.eligible(row)]) : row.key;
        if (!displayGroups.has(key)) displayGroups.set(key, []);
        displayGroups.get(key).push(row);
      }
      const destinations = new Map();
      const membership = new Map();
      for (const members of displayGroups.values()) members.forEach(row => membership.set(row.key, members));
      this.rows.forEach(row => {
        const members = membership.get(row.key);
        if (!destinations.has(row.key)) {
          let destination = this.list;
          if (members.length > 1) {
            const group = document.createElement("li"); group.className = "correction-group";
            const heading = document.createElement("p");
            heading.textContent = `${members.length} exact-equal occurrences · one reusable mapping`;
            destination = document.createElement("ol");
            group.append(heading, destination); this.list.append(group);
          }
          members.forEach(member => destinations.set(member.key, destination));
        }
        const item = document.createElement("li");
        item.className = "inspection-entry prepared-correction-row";
        item.dataset.key = row.key;
        item.dataset.tone = row.change.accepted ? "violet" : "blue";
        item.dataset.selected = String(this.selected === row.key);
        const check = document.createElement("input");
        check.type = "checkbox"; check.checked = row.checked && this.eligible(row);
        check.disabled = !this.eligible(row);
        check.setAttribute("aria-label", `Save ${row.mapping?.reusable_before_text || "unreviewed change"}`);
        check.addEventListener("change", () => { row.checked = check.checked; this.pending = null; this.render(); });
        const wording = document.createElement("button");
        wording.type = "button"; wording.className = "smart-repair-item";
        wording.disabled = this.reviewSequence !== this.sequence;
        wording.textContent = row.mapping
          ? `${row.mapping.reusable_before_text} → ${row.mapping.reusable_intended_text}`
          : `${row.operation || "Change"} · ${row.reason || "Recognition designation required"}`;
        wording.addEventListener("click", () => {
          if (this.reviewSequence !== this.sequence) return;
          this.selected = row.key; this.render(); this.onLocate(row.change_current_range);
        });
        const origin = document.createElement("span");
        origin.className = "smart-repair-item-meta";
        origin.textContent = row.change.accepted ? "Accepted suggestion"
          : row.change.provenance === "generated" ? "Generated change" : "Manual correction";
        const details = document.createElement("details");
        details.className = "correction-details";
        details.open = row.detailsOpen;
        details.addEventListener("toggle", () => {
          if (details.isConnected) row.detailsOpen = details.open;
        });
        const summary = document.createElement("summary");
        summary.textContent = "…"; summary.setAttribute("aria-label", "Correction details");
        summary.addEventListener("click", () => { row.detailsOpen = !details.open; });
        details.append(summary);
        const intent = document.createElement("select");
        intent.setAttribute("aria-label", "Correction intent");
        for (const [value, label] of [["unresolved", "Unresolved intent"],
          ["recognition", "Recognition repair"], ["style_only", "Style / rewriting only"]]) {
          const option = document.createElement("option"); option.value = value; option.textContent = label;
          intent.append(option);
        }
        intent.value = row.intent;
        intent.addEventListener("change", () => {
          row.intent = intent.value; row.checked = this.eligible(row);
          this.pending = null; this.render();
        });
        const restriction = document.createElement("textarea");
        restriction.setAttribute("aria-label", "Applicability restriction");
        restriction.value = row.restriction;
        restriction.addEventListener("input", () => {
          row.restriction = restriction.value;
          previewTarget(); resetApproval();
        });
        const explanation = document.createElement("p");
        explanation.textContent = row.mapping
          ? `${row.mapping.operation}; source ${row.change.source_layer} revision ${row.change.source_revision}; change spans ${JSON.stringify(row.mapping.before_change_span)} → ${JSON.stringify(row.mapping.after_change_span)}. ${row.explanation || ""}`
          : `${row.reason || "Not saveable"}. ${row.explanation || ""}`;
        details.append(intent, explanation, document.createTextNode("Applicability restriction (optional, 500 code points)"), restriction);
        const anchor = document.createElement("fieldset");
        const legend = document.createElement("legend"); legend.textContent = "Reusable source phrase range (code points)";
        const start = document.createElement("input"), end = document.createElement("input");
        for (const [input, label, value] of [[start, "Phrase start", row.expanded_source_range.start],
          [end, "Phrase end", row.expanded_source_range.end]]) {
          input.type = "number"; input.min = "0"; input.max = "100000"; input.value = value;
          input.setAttribute("aria-label", label);
          input.addEventListener("input", () => {
            row.anchorDirty = true; resetApproval();
          });
        }
        const review = document.createElement("button"); review.type = "button";
        review.textContent = "Review anchor";
        review.addEventListener("click", () => {
          const a = Number(start.value), b = Number(end.value);
          if (!Number.isSafeInteger(a) || !Number.isSafeInteger(b) || a < 0 || b < a || b > 100000) return;
          row.requested = { region_position: row.region_position, queue_position: row.queue_position,
            source_range: range(a, b) };
          row.checked = false; row.reviewChanged = true; this.pending = null; this.sequence++; this.request();
        });
        anchor.append(legend, start, end, review); details.append(anchor);
        const target = document.createElement("select");
        target.setAttribute("aria-label", "Replacement target");
        const fresh = document.createElement("option"); fresh.value = ""; fresh.textContent = "New / equivalent mapping (no replacement)";
        target.append(fresh);
        for (const entry of this.getEntries()) {
          if (entry.aliases?.length !== 1 || !entry.operation || !entry.reusable_before_text) continue;
          const option = document.createElement("option"); option.value = entry.id;
          option.textContent = `${entry.reusable_before_text} → ${entry.intended_term} · revision ${entry.revision}`;
          target.append(option);
        }
        target.value = row.targetId || "";
        const preview = document.createElement("p");
        const confirm = document.createElement("input"); confirm.type = "checkbox";
        confirm.setAttribute("aria-label", "Confirm named replacement");
        confirm.checked = Boolean(row.replacement);
        confirm.disabled = !row.targetId;
        const previewTarget = () => {
          const entry = this.getEntries().find(e => e.id === target.value);
          preview.textContent = entry && row.mapping
            ? `Replace only entry ${entry.id}, revision ${entry.revision}: ${entry.operation} ${entry.reusable_before_text} → ${entry.intended_term}; restriction ${entry.applicability_context || "none"}; enabled ${entry.enabled}. Proposed: ${row.mapping.operation} ${row.mapping.reusable_before_text} → ${row.mapping.reusable_intended_text}; restriction ${row.restriction || "none"}. Enabled state is preserved; old item remains active until success.`
            : "No existing saved item will be changed.";
          confirm.disabled = !entry || !row.mapping;
        };
        previewTarget();
        const resetApproval = () => {
          row.checked = false; row.replacement = null; this.pending = null;
          confirm.checked = false; check.checked = false;
          check.disabled = !this.eligible(row); this.updateSave();
        };
        const showTarget = () => {
          row.targetId = target.value;
          previewTarget(); resetApproval();
        };
        target.addEventListener("change", showTarget);
        confirm.addEventListener("change", () => {
          const entry = this.getEntries().find(e => e.id === target.value);
          row.checked = false; check.checked = false; this.pending = null;
          row.replacement = entry && confirm.checked ? {
            replace_entry_id: entry.id, expected_entry_revision: entry.revision,
            confirmed_old: { operation: entry.operation, reusable_before_text: entry.reusable_before_text,
              reusable_intended_text: entry.intended_term, applicability_context: entry.applicability_context,
              enabled: entry.enabled },
          } : null;
          check.disabled = !this.eligible(row);
          this.updateSave();
        });
        details.append(target, preview, confirm, document.createTextNode("Confirm this named replacement"));
        item.append(check, origin, wording, details); destinations.get(row.key).append(item);
      });
      this.list.scrollTop = scroll;
      this.updateSave();
      this.renderHighlights();
      this.renderExtras?.();
    }

    updateSave() {
      const mappings = this.mappings();
      this.sentencePanel.hidden = !this.rows.length;
      this.sentenceLoad.disabled = this.reviewSequence !== this.sequence || !this.rows.length;
      const retainedSentences = this.sentenceFields.filter(item => item.retain.checked);
      const staleSentences = retainedSentences.length
        && this.sentenceBinding !== JSON.stringify(this.model?.binding);
      const invalidSentences = retainedSentences.filter(item => item.overLimit
        || !item.field.value.trim() || size(item.field.value) > 500);
      this.sentenceState.textContent = staleSentences
        ? "Prepared changed. Reload sentence previews or remove them before saving."
        : invalidSentences.length ? "Each included sentence must contain 1–500 code points. An overlong preview is not truncated: enter a bounded version or remove it."
        : this.sentenceBinding ? "Review both sentences; uncheck either to remove it. Sentence changes require renewed correction selection."
        : "No sentences will be stored unless you load and include them.";
      const normalized = mappings.map(m => {
        const row = this.rows.find(r => r.occurrenceId === m.occurrences[0].occurrence_id);
        return JSON.stringify([m.operation, row.identity_key, m.applicability_context]);
      });
      const conflict = new Set(normalized).size !== normalized.length;
      this.saveButton.disabled = this.saving || this.reviewSequence !== this.sequence
        || mappings.length < 1 || mappings.length > 20
        || mappings.reduce((n, m) => n + m.occurrences.length, 0) > 64 || conflict
        || Boolean(staleSentences) || invalidSentences.length > 0;
      this.retryButton.hidden = !this.pending || this.saving;
      if (conflict) this.saveState.textContent = "Equivalent displayed mappings require an explicit choice: uncheck one representation before saving.";
      else if (mappings.length > 20) this.saveState.textContent = "Select at most 20 grouped mappings; nothing will be truncated.";
    }

    renderHighlights() {
      const mirror = this.highlights;
      mirror.textContent = "";
      const currentRows = this.reviewSequence === this.sequence ? this.rows : [];
      const rows = [...currentRows, ...this.getFindings()].filter(r => r.change_current_range);
      mirror.hidden = !rows.length;
      const text = chars(this.editor.value);
      const points = [...new Set([0, text.length, ...rows.flatMap(r =>
        [r.change_current_range.start, r.change_current_range.end])])].sort((a, b) => a - b);
      for (let i = 0; i < points.length; i++) {
        const point = points[i];
        const zero = rows.find(r => r.change_current_range.start === point && r.change_current_range.end === point);
        if (zero) {
          const mark = document.createElement("mark"); mark.className = "inspection-mark zero-width-change";
          mark.textContent = "│"; mark.dataset.tone = zero.tone || (zero.change.accepted ? "violet" : "blue"); mirror.append(mark);
        }
        if (i === points.length - 1) break;
        const row = rows.find(r => r.change_current_range.start <= point && r.change_current_range.end >= points[i + 1]);
        const segment = document.createElement(row ? "mark" : "span");
        segment.textContent = text.slice(point, points[i + 1]).join("");
        if (row) {
          segment.className = "inspection-mark"; segment.dataset.tone = row.tone || (row.change.accepted ? "violet" : "blue");
          segment.dataset.selected = String(row.key === this.selected);
        }
        mirror.append(segment);
      }
      mirror.append(document.createTextNode("\n"));
      mirror.style.width = `${this.editor.clientWidth}px`;
      mirror.scrollTop = this.editor.scrollTop; mirror.scrollLeft = this.editor.scrollLeft;
    }

    async save(retry = false) {
      if (this.saving || (!retry && this.saveButton.disabled)) return;
      if (!retry && this.pending) return this.save(true);
      const model = this.model;
      if (!retry) {
        const selected = this.rows.find(r => r.checked && this.eligible(r));
        this.pending = { model, binding: JSON.stringify(model.binding), payload: {
          approval_id: uuid(), correction_contract_version: "personal-correction-v3",
          source_mode: "user_confirmed", application_instance_id: selected.applicationInstanceId,
          expected_authorization_generation: selected.authorizationGeneration,
          binding: { ...model.binding }, original_text: model.original, mappings: this.mappings(),
          ...Object.fromEntries(this.sentenceFields.map(item => [
            `${item.name}_sentence`, item.retain.checked ? item.field.value : null,
          ])),
        } };
      }
      const frozen = this.pending;
      if (!frozen || frozen.model !== model || frozen.binding !== JSON.stringify(model.binding)) return;
      this.lastApprovalId = frozen.payload.approval_id;
      const body = JSON.stringify(frozen.payload);
      this.saving = true; this.updateSave();
      this.saveState.textContent = `Saving approval ${this.lastApprovalId}… Editing remains available.`;
      try {
        const response = await fetch("/api/personal-corrections/episodes", {
          method: "POST", headers: { "Content-Type": "application/json" }, body,
        });
        const receipt = await response.json();
        if (this.model !== model || frozen !== this.pending
          || frozen.binding !== JSON.stringify(model.binding)) return;
        if (!response.ok) {
          if (response.status === 409 || response.status === 422 || response.status === 413) {
            this.invalidate();
            this.saveState.textContent = "Save refused. Renew review and named replacement confirmation; inspect the approval UUID if its outcome is uncertain.";
            if (response.status === 409) await this.onConflict?.();
            if (this.model === model) this.request();
          } else this.saveState.textContent = `Save outcome unknown. Retry the exact payload or inspect approval ${this.lastApprovalId}; never replay automatically under a new UUID.`;
          return;
        }
        if (receipt.receipt_version !== "personal-correction-receipt-v3"
          || receipt.approval?.approval_id !== frozen.payload.approval_id
          || !sameBinding(frozen.payload.binding, receipt.approval.binding)
          || receipt.approval.application_instance_id !== frozen.payload.application_instance_id
          || receipt.approval.expected_authorization_generation !== frozen.payload.expected_authorization_generation
          || receipt.approval.observed_sentence !== frozen.payload.observed_sentence
          || receipt.approval.intended_sentence !== frozen.payload.intended_sentence
          || !equal(receipt.approval.mappings.map(({ ordinal, entry_id, alias_id,
            saved_entry_revision, ...fields }) => fields), frozen.payload.mappings)) {
          throw new Error("invalid_receipt");
        }
        for (const mapping of receipt.approval.mappings) {
          for (const occurrence of mapping.occurrences) {
            const row = this.rows.find(r => r.occurrenceId === occurrence.occurrence_id);
            if (!row) continue;
            const splice = model.splices.find(s => s.id === row.change.id);
            if (splice && this.rows.filter(r => r.change.id === splice.id).length === 1) {
              splice.ancestor = { approval_id: receipt.approval.approval_id,
                ordinal: mapping.ordinal, entry_id: mapping.entry_id,
                saved_entry_revision: mapping.saved_entry_revision };
            }
            row.checked = false;
          }
        }
        this.pending = null;
        this.onSaved?.(receipt);
        this.saveState.textContent = `Saved selected corrections. Approval ${this.lastApprovalId}. Original was retained exactly; Prepared is unchanged.`;
      } catch {
        if (this.model === model && frozen === this.pending
          && frozen.binding === JSON.stringify(model.binding)) {
          this.saveState.textContent = `Save outcome unknown. Retry the exact payload or inspect approval ${this.lastApprovalId}. Missing detail is not proof of noncommit.`;
        }
      } finally {
        this.saving = false;
        if (this.model === model && frozen.binding === JSON.stringify(model.binding)) this.render();
        else this.updateSave();
      }
    }
  }
  const api = { PreparedEditor, PreparedReview, size, slice, range, touches, overlaps };
  if (typeof module !== "undefined") module.exports = api;
  else window.PreparedEditing = api;
})();
