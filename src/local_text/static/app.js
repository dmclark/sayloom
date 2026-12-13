(() => {
  "use strict";

  const CLEANUP_DEBOUNCE_MS = 700;
  const PUBLICATION_DEBOUNCE_MS = 150;
  const WORKSPACE_PREFERENCES_KEY = "local-text.workspace-preferences.v1";
  const DEFAULT_STACKED_SHARE = 55;
  const DEFAULT_SIDE_BY_SIDE_SHARE = 50;
  const MINIMUM_ORIGINAL_SHARE = 25;
  const MAXIMUM_ORIGINAL_SHARE = 75;
  const narrowWorkspace = window.matchMedia
    ? window.matchMedia("(max-width: 980px)")
    : { matches: false, addEventListener() {} };

  const elements = {
    original: document.querySelector("#original-text"),
    preparedHighlights: document.querySelector("#prepared-highlights"),
    preparedInspectionStatus: document.querySelector("#prepared-inspection-status"),
    prepared: document.querySelector("#prepared-text"),
    preparedOrigin: document.querySelector("#prepared-origin"),
    preparedDisplay: document.querySelector("#prepared-display"),
    draftPreparationMode: document.querySelector("#draft-preparation-mode"),
    defaultPreparationMode: document.querySelector("#default-preparation-mode"),
    modeSaveState: document.querySelector("#mode-save-state"),
    smartRepairReview: document.querySelector("#smart-repair-review"),
    smartRepairNote: document.querySelector("#smart-repair-note"),
    smartRepairSummary: document.querySelector("#smart-repair-summary"),
    smartRepairList: document.querySelector("#smart-repair-list"),
    clear: document.querySelector("#clear-text"),
    originalCount: document.querySelector("#original-count"),
    preparedCount: document.querySelector("#prepared-count"),
    outgoingKind: document.querySelector("#outgoing-kind"),
    copyOutgoing: document.querySelector("#copy-outgoing"),
    copyOutgoingState: document.querySelector("#copy-outgoing-state"),
    publication: document.querySelector("#publication-state"),
    cleanupRecovery: document.querySelector("#cleanup-recovery"),
    cleanupStatus: document.querySelector("#cleanup-status"),
    retryCleanup: document.querySelector("#retry-cleanup"),
    retryCleanupState: document.querySelector("#retry-cleanup-state"),
    cleanupResult: document.querySelector("#cleanup-result"),
    cleanupResultStatus: document.querySelector("#cleanup-result-status"),
    cleanupAttemptDetails: document.querySelector("#cleanup-attempt-details"),
    cleanupAttemptList: document.querySelector("#cleanup-attempt-list"),
    modelLabel: document.querySelector("#model-label"),
    cleanupDisclosure: document.querySelector("#cleanup-disclosure"),
    cleanupDisclosureSummary: document.querySelector("#cleanup-disclosure-summary"),
    cleanupRouteList: document.querySelector("#cleanup-route-list"),
    cleanupProcessingDisclosure: document.querySelector("#cleanup-processing-disclosure"),
    cleanupFallbackDisclosure: document.querySelector("#cleanup-fallback-disclosure"),
    cleanupCorpusDisclosure: document.querySelector("#cleanup-corpus-disclosure"),
    cleanupValidationDetail: document.querySelector("#cleanup-validation-detail"),
    workspaceShell: document.querySelector(".workspace-shell"),
    workspace: document.querySelector(".workspace"),
    workspaceResizer: document.querySelector("#workspace-resizer"),
    layoutStacked: document.querySelector("#layout-stacked"),
    layoutSideBySide: document.querySelector("#layout-side-by-side"),
    maximizePrepared: document.querySelector("#maximize-prepared"),
    maximizePreparedIcon: document.querySelector("#maximize-prepared span"),
    toggleSidebar: document.querySelector("#toggle-sidebar"),
    toggleSidebarIcon: document.querySelector("#toggle-sidebar span"),
    errorDialog: document.querySelector("#error-details-dialog"),
    errorLedger: document.querySelector("#error-details-ledger"),
    closeErrorDialog: document.querySelector("#close-error-details"),
    copyError: document.querySelector("#copy-error-details"),
    workspaceControls: document.querySelector("#workspace-controls"),
    workspaceOutgoing: document.querySelector("#workspace-outgoing"),
    navWorkspace: document.querySelector("#nav-workspace"),
    navSettings: document.querySelector("#nav-settings"),
    settingsManager: document.querySelector("#settings-manager"),
    personalCorrectionsToggle: document.querySelector("#personal-corrections-toggle"),
    personalCorrectionsState: document.querySelector("#personal-corrections-state"),
    personalCorrectionsEmpty: document.querySelector("#personal-corrections-empty"),
    personalCorrectionList: document.querySelector("#personal-correction-list"),
    personalCorrectionsReload: document.querySelector("#personal-corrections-reload"),
    deletionDialog: document.querySelector("#correction-deletion-dialog"),
    deletionTitle: document.querySelector("#correction-deletion-title"),
    deletionTarget: document.querySelector("#correction-deletion-target"),
    deletionCounts: document.querySelector("#correction-deletion-counts"),
    deletionUnderstood: document.querySelector("#correction-deletion-understood"),
    deletionState: document.querySelector("#correction-deletion-state"),
    deletionCancel: document.querySelector("#correction-deletion-cancel"),
    deletionConfirm: document.querySelector("#correction-deletion-confirm"),
    approvalsLatest: document.querySelector("#approvals-latest"),
    approvalsOlder: document.querySelector("#approvals-older"),
    approvalsState: document.querySelector("#approvals-state"),
    approvalsList: document.querySelector("#approvals-list"),
    approvalLookup: document.querySelector("#approval-lookup"),
    approvalUuid: document.querySelector("#approval-uuid"),
    approvalDetailState: document.querySelector("#approval-detail-state"),
    approvalDetail: document.querySelector("#approval-detail"),
    approvalClose: document.querySelector("#approval-close"),
    targetList: document.querySelector("#target-list"),
    targetAddItem: document.querySelector("#target-add-item"),
    newTarget: document.querySelector("#new-target"),
    targetDialog: document.querySelector("#target-dialog"),
    targetDetail: document.querySelector("#target-detail"),
    targetListBack: document.querySelector("#target-list-back"),
    targetDetailTitle: document.querySelector("#target-detail-title"),
    targetPrimaryState: document.querySelector("#target-primary-state"),
    targetSaveState: document.querySelector("#target-save-state"),
    targetPreset: document.querySelector("#target-preset"),
    targetDisplayName: document.querySelector("#target-display-name"),
    targetApplicationName: document.querySelector("#target-application-name"),
    targetBundleId: document.querySelector("#target-bundle-id"),
    targetIcon: document.querySelector("#target-icon"),
    targetStrategy: document.querySelector("#target-strategy"),
    targetPreview: document.querySelector("#target-preview"),
    targetInstallationState: document.querySelector("#target-installation-state"),
    targetAvailability: document.querySelector("#target-availability"),
    targetPermission: document.querySelector("#target-permission"),
    targetReadinessAction: document.querySelector("#target-readiness-action"),
    targetErrors: document.querySelector("#target-errors"),
    installTarget: document.querySelector("#install-target"),
    checkTarget: document.querySelector("#check-target"),
    toggleTargetEnabled: document.querySelector("#toggle-target-enabled"),
    removeTarget: document.querySelector("#remove-target"),
  };

  let status = "unchanged";
  let cleanupTimer = null;
  let publicationTimer = null;
  let copyFeedbackTimer = null;
  let publicationChain = Promise.resolve();
  let publicationSequence = 0;
  let activeRequest = null;
  let requestSequence = 0;
  let replaceAllPending = false;
  let originalEditRange = null;
  const originalUndo = [];
  const originalRedo = [];
  let replayingOriginalEdit = false;
  let originalComposition = null;
  let syntheticPastePending = false;
  let syntheticPasteTimer = null;
  let returnSelectionPending = false;
  let activeResizePointer = null;
  let layoutPreference = "stacked";
  let stackedShare = DEFAULT_STACKED_SHARE;
  let sideBySideShare = DEFAULT_SIDE_BY_SIDE_SHARE;
  let sidebarCollapsed = false;
  let maximizedPane = null;
  let defaultPreparationMode = "conservative";
  let draftPreparationMode = "conservative";
  let draftRevision = 0;
  let passageId = crypto.randomUUID();
  let preparedId = crypto.randomUUID();
  let draftModeOverridden = false;
  let currentOriginalText = elements.original.value;
  let smartRepairs = [];
  let selectedSmartRepair = null;
  let smartRepairResultCurrent = false;
  let findingsProcessingStatus = null;
  let inspectionSequence = 0;
  let preparedGeneration = 0;
  let personalCorrectionProfile = { enabled: false, entries: [] };
  let activePromptVersionId = null;
  let targetRecords = [];
  let selectedTargetId = null;
  let targetDirty = false;
  let targetDraftIsNew = false;
  let targetLocalError = null;
  const errors = { cleanup: null, publication: null };

  const { PreparedEditor, PreparedReview, size: codepointLength, range: textRange,
    touches: rangesTouch } = window.PreparedEditing;
  const preparedReview = new PreparedReview({
    editor: elements.prepared, list: elements.smartRepairList,
    summary: elements.smartRepairSummary, note: elements.smartRepairNote,
    highlights: elements.preparedHighlights,
    getEntries: () => personalCorrectionProfile.entries || [],
    getFindings: () => smartRepairs.filter(findingCanApply).map(finding => ({
      key: `finding-${finding.id}`, change_current_range: finding.prepared_span, tone: "amber",
    })),
    onConflict: () => loadPersonalCorrections(),
    onSaved: receipt => {
      const changed = personalCorrectionProfile.authorization_generation !== receipt.profile.authorization_generation;
      const entries = new Map(personalCorrectionProfile.entries.map(entry => [entry.id, entry]));
      receipt.corrections.forEach(entry => entries.set(entry.id, entry));
      personalCorrectionProfile = { ...personalCorrectionProfile, ...receipt.profile,
        application_instance_id: receipt.approval.application_instance_id, entries: [...entries.values()] };
      if (changed) { preparedReview.invalidate(); preparedReview.request(); }
    },
    renderExtras: () => renderPreparedFindings(),
    onLocate: span => {
      const characters = Array.from(elements.prepared.value);
      elements.prepared.focus({ preventScroll: true });
      elements.prepared.setSelectionRange(characters.slice(0, span.start).join("").length,
        characters.slice(0, span.end).join("").length);
    },
    onChange: (edit, delta) => {
      window.clearTimeout(cleanupTimer);
      abortActiveRequest();
      smartRepairs = smartRepairs.filter(finding => {
        if (finding.kind !== "finding" || !edit || rangesTouch(edit, finding.prepared_span)) return false;
        if (finding.prepared_span.start > edit.end) {
          finding.prepared_span = { ...finding.prepared_span,
            start: finding.prepared_span.start + delta, end: finding.prepared_span.end + delta };
        }
        finding.preparedText = elements.prepared.value;
        return true;
      });
      setStatus("prepared");
      schedulePublication();
    },
  });

  function seedPrepared(starting = elements.original.value, repairs = []) {
    const generated = starting !== elements.original.value;
    preparedReview.reset(new PreparedEditor(elements.original.value, {
      review_id: crypto.randomUUID(), passage_id: passageId, original_revision: draftRevision,
      prepared_id: preparedId, prepared_generation: preparedGeneration, prepared_revision: 0,
      base_kind: generated ? "generated" : "original_seed",
    }, starting, repairs.map(repair => ({
      source_range: textRange(repair.original_span.start, repair.original_span.end),
      current_range: textRange(repair.prepared_span.start, repair.prepared_span.end),
    }))));
    elements.prepared.value = starting;
    renderCountsAndSelection();
  }

  function confirmPreparedLoss() {
    return !preparedReview.model?.dirty || !document.querySelector("#warn-discard").checked
      || window.confirm("Discard Prepared edits? Cancel keeps editing with the exact current wording and selections.");
  }

  const targetPresets = {
    amp: ["Amp", "Amp", "com.google.Chrome.app.bpgpkfmeagdpdcenbogglipmfkalmple", "synthetic_paste"],
    iterm: ["iTerm", "iTerm", "com.googlecode.iterm2", "iterm_write"],
    supacode: ["Supacode", "Supacode", "app.supabit.supacode", "synthetic_paste"],
    "vs-code": ["VS Code", "Visual Studio Code", "com.microsoft.VSCode", "synthetic_paste"],
  };

  function setStatus(nextStatus) {
    status = nextStatus;
    if (["error", "timeout"].includes(status)) {
      smartRepairs.forEach((entry) => {
        if (entry.kind === "finding") entry.recheck = "not-rechecked";
      });
    }
    elements.outgoingKind.dataset.state = nextStatus;
    renderCountsAndSelection();
    renderSmartRepairReview();
  }

  function effectiveCorrectionMode() {
    return draftPreparationMode === "smart" ? "smart" : "conservative";
  }

  function clearCleanupAttempts() {
    elements.cleanupResult.hidden = true;
    elements.cleanupResultStatus.hidden = true;
    elements.cleanupResultStatus.textContent = "";
    elements.cleanupAttemptDetails.open = false;
    elements.cleanupAttemptList.textContent = "";
  }

  function renderCleanupAttempts(result) {
    const attempts = Array.isArray(result?.attempts)
      ? result.attempts.filter((attempt) => (
          typeof attempt?.provider === "string"
          && typeof attempt?.model === "string"
          && Number.isInteger(attempt?.route_index)
          && attempt.route_index >= 0
          && ["success", "failure"].includes(attempt?.outcome)
        ))
      : [];
    clearCleanupAttempts();
    if (!attempts.length) return;
    attempts.forEach((attempt) => {
      const item = document.createElement("li");
      const outcome = attempt.outcome === "success" ? "Succeeded" : "Failed";
      item.textContent = `Route ${attempt.route_index + 1}: ${attempt.provider} · ${attempt.model} — ${outcome}`;
      elements.cleanupAttemptList.append(item);
    });
    const backupSuccess = attempts.some(
      (attempt) => attempt.outcome === "success" && attempt.route_index > 0,
    );
    elements.cleanupResultStatus.hidden = !backupSuccess;
    elements.cleanupResultStatus.textContent = backupSuccess ? "Prepared with backup model" : "";
    elements.cleanupResult.hidden = false;
  }

  function validateSmartRepairs(repairs, originalText, preparedText) {
    if (!Array.isArray(repairs)) return false;
    const operations = new Set(["addition", "removal", "replacement"]);
    const originalCharacters = Array.from(originalText);
    const preparedCharacters = Array.from(preparedText);
    const codePointOffsets = (characters) => {
      const offsets = [0];
      characters.forEach((character) => offsets.push(offsets.at(-1) + character.length));
      return offsets;
    };
    const originalOffsets = codePointOffsets(originalCharacters);
    const preparedOffsets = codePointOffsets(preparedCharacters);
    const lexicalTokens = (text) => [...text.matchAll(/[\p{L}\p{N}\p{M}_]+(?:['’][\p{L}\p{N}\p{M}_]+)*['’]?/gu)]
      .map((match) => {
        const word = match[0].toLocaleLowerCase().replaceAll("’", "'");
        const forms = [word.replaceAll("'", "")];
        if (word.endsWith("'s")) forms.push(word.slice(0, -2).replaceAll("'", ""));
        return {
          start: match.index,
          end: match.index + match[0].length,
          canonical: forms.sort((left, right) => left.length - right.length || left.localeCompare(right))[0],
        };
      });
    const originalTokens = lexicalTokens(originalText);
    const preparedTokens = lexicalTokens(preparedText);
    const validSpan = (span, characters) => {
      return span
      && Number.isInteger(span.start)
      && Number.isInteger(span.end)
      && span.start >= 0
      && span.end >= span.start
      && span.end <= characters.length
      && typeof span.text === "string"
      // API spans count code points; DOM/string offsets count UTF-16 units.
      // Convert both boundaries and validate the UTF-16 slice independently.
      && (() => {
        const text = characters.join("");
        const start = characters.slice(0, span.start).join("").length;
        const end = characters.slice(0, span.end).join("").length;
        return Array.from(text.slice(0, start)).length === span.start
          && Array.from(text.slice(0, end)).length === span.end
          && text.slice(start, end) === span.text;
      })()
      && span.text === characters.slice(span.start, span.end).join("");
    };
    let previousOriginalEnd = 0;
    let previousPreparedEnd = 0;
    const validRepairs = repairs.every((repair, index) => {
      if (
        !repair || !operations.has(repair.operation)
        || repair.queue_position !== index + 1
        || typeof repair.context !== "string"
        || typeof repair.inspection_reason !== "string"
        || !validSpan(repair.original_span, originalCharacters)
        || !validSpan(repair.prepared_span, preparedCharacters)
      ) return false;
      const originalEmpty = repair.original_span.start === repair.original_span.end;
      const preparedEmpty = repair.prepared_span.start === repair.prepared_span.end;
      const ordered = repair.original_span.start >= previousOriginalEnd
        && repair.prepared_span.start >= previousPreparedEnd;
      previousOriginalEnd = repair.original_span.end;
      previousPreparedEnd = repair.prepared_span.end;
      return ordered && {
        addition: originalEmpty && !preparedEmpty,
        removal: !originalEmpty && preparedEmpty,
        replacement: !originalEmpty && !preparedEmpty,
      }[repair.operation];
    });
    if (!validRepairs) return false;
    const unaffected = (tokens, spans) => tokens
      .filter((token) => !spans.some(
        (span) => span.start < span.end && token.start >= span.start && token.end <= span.end,
      ))
      .map((token) => token.canonical);
    const utf16Spans = (key, offsets) => repairs.map((repair) => ({
      start: offsets[repair[key].start],
      end: offsets[repair[key].end],
    }));
    const originalUnaffected = unaffected(originalTokens, utf16Spans("original_span", originalOffsets));
    const preparedUnaffected = unaffected(preparedTokens, utf16Spans("prepared_span", preparedOffsets));
    return originalUnaffected.length === preparedUnaffected.length
      && originalUnaffected.every((token, index) => token === preparedUnaffected[index]);
  }

  function invalidateSmartRepairReview(recheck = "not-rechecked") {
    preparedGeneration += 1;
    preparedId = crypto.randomUUID();
    elements.prepared.dataset.generation = String(preparedGeneration);
    smartRepairResultCurrent = false;
    findingsProcessingStatus = null;
    smartRepairs.forEach((entry) => {
      if (entry.kind === "finding") entry.recheck = recheck;
    });
    elements.prepared.dataset.repairCount = "0";
    elements.prepared.setSelectionRange(0, 0);
    renderSmartRepairReview();
  }

  function inspectionLocation(entry) {
    if (entry.kind === "finding" && entry.recheck) return null;
    const original = entry.operation === "removal" || entry.field === "original";
    const editor = original ? elements.original : elements.prepared;
    const span = original
      ? (entry.field === "original" ? entry.applied_span : entry.original_span)
      : entry.prepared_span;
    if (
      entry.revision !== draftRevision
      || entry.originalText !== elements.original.value
      || (!original && (entry.generation !== preparedGeneration
        || entry.preparedText !== elements.prepared.value))
      || !span || span.start === span.end
      || Array.from(editor.value).slice(span.start, span.end).join("") !== span.text
    ) return null;
    return { editor, span };
  }

  function syncPreparedHighlights() {
    // Match the textarea's content width, including when a scrollbar appears.
    elements.preparedHighlights.style.width = `${elements.prepared.clientWidth}px`;
    elements.preparedHighlights.scrollTop = elements.prepared.scrollTop;
    elements.preparedHighlights.scrollLeft = elements.prepared.scrollLeft;
  }

  elements.prepared.addEventListener("scroll", syncPreparedHighlights);
  if (window.ResizeObserver) {
    new window.ResizeObserver(syncPreparedHighlights).observe(elements.prepared);
  }

  function renderPreparedHighlights() {
    preparedReview.renderHighlights();
  }

  // A click locates a marked entry; dragging/copying still uses the real textarea.
  elements.prepared.addEventListener("click", () => {
    if (maximizedPane === "prepared"
      || elements.prepared.selectionStart !== elements.prepared.selectionEnd) return;
    const offset = Array.from(elements.prepared.value.slice(0, elements.prepared.selectionStart)).length;
    const entry = smartRepairs.find((candidate) => {
      const location = inspectionLocation(candidate);
      return location?.editor === elements.prepared
        && location.span.start <= offset && offset < location.span.end;
    });
    if (entry) selectSmartRepair(entry.id);
  });

  // UI boundary only: no checker or provider is started by this event. Producers
  // must capture this revision before asynchronous work, not at response time.
  elements.original.dataset.revision = String(draftRevision);
  function ingestFindings(result, processingStatus = "partial") {
    if (!result || result.revision !== draftRevision
      || result.original_text !== elements.original.value
      || result.prepared_generation !== preparedGeneration
      || result.prepared_text !== elements.prepared.value
      || !["prepared", "unchanged"].includes(status)
      || !Array.isArray(result.findings) || result.findings.length > 5) return false;
    const characters = Array.from(result.original_text);
    const preparedCharacters = Array.from(result.prepared_text);
    // Preserve the single-suggestion boundary while accepting distinct alternatives.
    const findings = result.findings.map((finding) => ({
      ...finding,
      alternatives: finding?.alternatives
        ?? (finding?.suggestion === undefined ? [] : [finding.suggestion]),
    }));
    const valid = findings.every((finding) => {
      const span = finding?.original_span;
      const prepared = finding?.prepared_span;
      return span && Number.isInteger(span.start) && Number.isInteger(span.end)
        && span.start >= 0 && span.end > span.start && span.end <= characters.length
        && span.end - span.start <= 200
        && span.text === characters.slice(span.start, span.end).join("")
        && prepared && Number.isInteger(prepared.start) && Number.isInteger(prepared.end)
        && prepared.start >= 0 && prepared.end > prepared.start
        && prepared.end <= preparedCharacters.length
        && prepared.end - prepared.start <= 200
        && prepared.text === preparedCharacters.slice(prepared.start, prepared.end).join("")
        && typeof finding.reason === "string" && finding.reason.trim().length > 0
        && Array.from(finding.reason).length <= 160
        && Array.isArray(finding.alternatives)
        && finding.alternatives.length <= 3
        && finding.alternatives.every((option) => typeof option === "string"
          && Array.from(option).length <= 200)
        && new Set(finding.alternatives).size === finding.alternatives.length;
    });
    if (!valid) return false;
    smartRepairs = smartRepairs.filter((entry) => entry.kind !== "finding"
      || (processingStatus !== "complete" && !findings.some((finding) => (
        finding.original_span.start === entry.original_span.start
        && finding.original_span.end === entry.original_span.end
        && finding.original_span.text === entry.original_span.text
      ))));
    findings.forEach((finding) => {
      smartRepairs.push({
        kind: "finding", id: ++inspectionSequence,
        findingId: crypto.randomUUID(), alternativeIds: finding.alternatives.map(() => crypto.randomUUID()),
        original_span: { ...finding.original_span },
        prepared_span: { ...finding.prepared_span }, field: "prepared",
        preparedText: result.prepared_text, generation: result.prepared_generation,
        tone: smartRepairs.filter((entry) => entry.kind === "finding").length % 2 ? "violet" : "amber",
        inspection_reason: finding.reason, alternatives: [...finding.alternatives],
        context: "", revision: draftRevision, originalText: result.original_text,
      });
    });
    renderSmartRepairReview();
    return true;
  }

  elements.original.addEventListener("inspection-findings", (event) => {
    ingestFindings(event.detail);
  });

  function renderSmartRepairReview() {
    elements.smartRepairReview.hidden = false;
    elements.workspace.classList.add("has-smart-repair-review");
    preparedReview.render();
  }

  function findingCanApply(finding) {
    const span = finding.prepared_span;
    return finding.kind === "finding" && !finding.recheck
      && finding.revision === draftRevision && finding.generation === preparedGeneration
      && Array.from(elements.prepared.value).slice(span.start, span.end).join("") === span.text;
  }

  function renderPreparedFindings() {
    smartRepairs.filter(f => f.kind === "finding").forEach(finding => {
      const row = document.createElement("li");
      row.className = "inspection-entry prepared-finding-row";
      row.dataset.key = `finding-${finding.id}`;
      row.dataset.selected = String(preparedReview.selected === row.dataset.key);
      row.dataset.tone = "amber";
      const check = document.createElement("input"); check.type = "checkbox"; check.disabled = true;
      check.setAttribute("aria-label", "Unresolved finding cannot be saved");
      const wording = document.createElement("button"); wording.className = "smart-repair-item";
      wording.textContent = `Finding · ${finding.prepared_span.text}`;
      wording.addEventListener("click", () => {
        if (!findingCanApply(finding)) return;
        preparedReview.selected = row.dataset.key;
        preparedReview.render();
        preparedReview.onLocate(finding.prepared_span);
      });
      const details = document.createElement("details");
      const summary = document.createElement("summary"); summary.textContent = "…";
      summary.setAttribute("aria-label", "Finding details");
      details.append(summary, document.createTextNode(finding.inspection_reason));
      row.append(check, wording, details);
      finding.alternatives.forEach((alternative, index) => {
        const accept = document.createElement("button"); accept.className = "button button-quiet";
        accept.textContent = `Accept: ${alternative || "remove"}`;
        accept.disabled = !findingCanApply(finding);
        accept.addEventListener("click", () => applyFinding(finding.id, index));
        row.append(accept);
      });
      elements.smartRepairList.append(row);
    });
  }

  function applyFinding(id, alternativeIndex) {
    const finding = smartRepairs.find((entry) => entry.id === id);
    if (!finding || !findingCanApply(finding)
      || !Number.isInteger(alternativeIndex)) return;
    const option = finding.alternatives[alternativeIndex];
    if (typeof option !== "string") return;
    const span = finding.prepared_span;
    preparedReview.invalidate(textRange(span.start, span.end), codepointLength(option) - (span.end - span.start));
    preparedReview.model.edit(span.start, span.end, option, { accepted: {
      finding_id: finding.findingId, alternative_id: finding.alternativeIds[alternativeIndex],
    } });
    elements.prepared.value = preparedReview.model.text;
    preparedReview.onChange(textRange(span.start, span.end), codepointLength(option) - (span.end - span.start));
    preparedReview.request();
  }

  function selectSmartRepair(queuePosition) {
    const repair = smartRepairs.find((candidate) => candidate.id === queuePosition);
    if (!repair) return;
    selectedSmartRepair = queuePosition;
    renderSmartRepairReview();
    const location = inspectionLocation(repair);
    if (location) preparedReview.onLocate(location.span);
  }

  function showSmartRepairResult(repairs) {
    repairs.forEach((repair) => smartRepairs.push({
      ...repair, id: ++inspectionSequence, kind: "repair", field: "prepared",
      tone: "blue",
      revision: draftRevision, originalText: elements.original.value,
      preparedText: elements.prepared.value, generation: preparedGeneration,
    }));
    smartRepairResultCurrent = true;
    elements.prepared.dataset.repairCount = String(repairs.length);
    renderSmartRepairReview();
  }

  function validPersonalCorrectionText(value, maximum) {
    const length = Array.from(value).length;
    return Boolean(value.trim()) && length <= maximum
      && !/[\p{Cc}\p{Cs}]/u.test(value);
  }

  function renderCorrectionMode() {
    elements.defaultPreparationMode.value = defaultPreparationMode;
    elements.draftPreparationMode.value = draftPreparationMode;
    renderSmartRepairReview();
  }

  function readWorkspacePreferences() {
    try {
      const saved = JSON.parse(window.localStorage?.getItem(WORKSPACE_PREFERENCES_KEY) || "{}");
      if (["stacked", "side-by-side"].includes(saved.layout)) layoutPreference = saved.layout;
      if (Number.isFinite(saved.stackedShare)) stackedShare = saved.stackedShare;
      if (Number.isFinite(saved.sideBySideShare)) sideBySideShare = saved.sideBySideShare;
      sidebarCollapsed = saved.sidebarCollapsed === true;
    } catch (_error) {
      // Browser storage can be unavailable; interface preferences are optional.
    }
  }

  function saveWorkspacePreferences() {
    try {
      window.localStorage?.setItem(WORKSPACE_PREFERENCES_KEY, JSON.stringify({
        layout: layoutPreference,
        stackedShare,
        sideBySideShare,
        sidebarCollapsed,
      }));
    } catch (_error) {
      // Keep the workspace usable when browser storage is blocked.
    }
  }

  function effectiveLayout() {
    return narrowWorkspace.matches ? "stacked" : layoutPreference;
  }

  function setWorkspaceShare(value, persist = false) {
    const originalShare = Math.min(
      MAXIMUM_ORIGINAL_SHARE,
      Math.max(MINIMUM_ORIGINAL_SHARE, Math.round(value)),
    );
    if (effectiveLayout() === "side-by-side") sideBySideShare = originalShare;
    else stackedShare = originalShare;
    elements.workspace.style.setProperty("--original-share", `${originalShare}fr`);
    elements.workspace.style.setProperty("--prepared-share", `${100 - originalShare}fr`);
    elements.workspaceResizer.setAttribute("aria-valuenow", String(originalShare));
    elements.workspaceResizer.setAttribute(
      "aria-valuetext",
      `Original ${originalShare} percent, Prepared ${100 - originalShare} percent`,
    );
    if (persist) saveWorkspacePreferences();
  }

  function renderWorkspaceLayout() {
    const layout = effectiveLayout();
    const sideBySide = layout === "side-by-side";
    elements.workspace.classList.toggle("is-side-by-side", sideBySide);
    elements.layoutStacked.setAttribute("aria-pressed", String(!sideBySide));
    elements.layoutSideBySide.setAttribute("aria-pressed", String(sideBySide));
    elements.layoutSideBySide.disabled = narrowWorkspace.matches;
    elements.layoutSideBySide.title = narrowWorkspace.matches
      ? "Side-by-side layout is available on wider viewports"
      : "";
    elements.workspaceResizer.setAttribute("aria-orientation", sideBySide ? "vertical" : "horizontal");
    setWorkspaceShare(sideBySide ? sideBySideShare : stackedShare);
  }

  function setLayoutPreference(layout) {
    layoutPreference = layout;
    maximizedPane = null;
    renderMaximizedPane();
    renderWorkspaceLayout();
    saveWorkspacePreferences();
  }

  function renderSidebar() {
    elements.workspaceShell.classList.toggle("is-sidebar-collapsed", sidebarCollapsed);
    elements.toggleSidebar.setAttribute("aria-expanded", String(!sidebarCollapsed));
    elements.toggleSidebar.setAttribute(
      "aria-label",
      sidebarCollapsed ? "Expand navigation" : "Collapse navigation",
    );
    elements.toggleSidebarIcon.textContent = sidebarCollapsed ? "›" : "‹";
  }

  function renderMaximizedPane() {
    elements.workspace.classList.toggle("is-prepared-maximized", maximizedPane === "prepared");
    const maximized = maximizedPane === "prepared";
    elements.maximizePrepared.setAttribute("aria-pressed", String(maximized));
    elements.maximizePrepared.setAttribute(
      "aria-label", `${maximized ? "Restore" : "Maximize"} Prepared pane`,
    );
    elements.maximizePreparedIcon.textContent = maximized ? "Restore" : "Maximize";
    renderPreparedHighlights();
  }

  function toggleMaximizedPane(pane) {
    maximizedPane = maximizedPane === pane ? null : pane;
    if (maximizedPane === "prepared") {
      elements.maximizePrepared.focus({ preventScroll: true });
      elements.prepared.setSelectionRange(0, 0);
      window.requestAnimationFrame(() => {
        // Chromium can restore a textarea selection when the grid is relaid out.
        if (maximizedPane === "prepared") elements.prepared.setSelectionRange(0, 0);
      });
    }
    renderMaximizedPane();
  }

  function resizeFromPointer(event) {
    const bounds = elements.workspace.getBoundingClientRect();
    const share = effectiveLayout() === "side-by-side"
      ? ((event.clientX - bounds.left) / bounds.width) * 100
      : ((event.clientY - bounds.top) / bounds.height) * 100;
    setWorkspaceShare(share);
  }

  function preparedIsCurrent() {
    return preparedReview.model?.original === elements.original.value;
  }

  function manualPreparationProtected() {
    return Boolean(preparedReview.model?.dirty);
  }

  function fallbackLabel() {
    return elements.prepared.value ? "Using Prepared" : "Prepared is empty";
  }

  function selectedOutgoingState() {
    const originalText = elements.original.value;
    const preparedText = elements.prepared.value;
    const outgoingText = preparedText;
    const outgoingKind = outgoingText ? "prepared" : "empty";

    return {
      cleanup_enabled: draftPreparationMode !== "off",
      original_text: originalText,
      prepared_text: preparedText,
      outgoing_text: outgoingText,
      outgoing_kind: outgoingKind,
      status,
      correction_mode: effectiveCorrectionMode(),
    };
  }

  function renderCountsAndSelection() {
    elements.originalCount.textContent = String(elements.original.value.length);
    elements.preparedCount.textContent = String(elements.prepared.value.length);
    elements.outgoingKind.textContent = fallbackLabel();
    elements.copyOutgoing.disabled = !selectedOutgoingState().outgoing_text;
    elements.preparedOrigin.textContent = preparedIsCurrent()
      ? preparedReview.model.dirty ? "Owner edited" : preparedReview.model.binding.base_kind === "generated" ? "Generated" : "Whole Original seed"
      : "No current Prepared";
  }

  function setPublicationState(nextState, label) {
    elements.publication.dataset.state = nextState;
    elements.publication.lastElementChild.textContent = label;
    elements.publication.hidden = nextState !== "error";
  }

  function renderCleanupConfiguration(configuration) {
    const routes = Array.isArray(configuration?.routes) ? configuration.routes : [];
    const disclosure = configuration?.disclosure || {};
    const providerNames = { gemini: "Gemini", openai: "OpenAI", openrouter: "OpenRouter" };
    elements.cleanupDisclosure.dataset.status = configuration?.status || "unavailable";
    elements.cleanupDisclosureSummary.textContent = typeof disclosure.summary === "string"
      ? disclosure.summary
      : "Cleanup provider is not configured";
    elements.cleanupRouteList.textContent = "";
    routes.forEach((route) => {
      if (typeof route?.provider !== "string" || typeof route?.model !== "string") return;
      const item = document.createElement("li");
      const provider = providerNames[route.provider] || route.provider;
      item.textContent = `${provider} · ${route.model}`;
      elements.cleanupRouteList.append(item);
    });
    elements.cleanupRouteList.hidden = routes.length === 0;
    elements.cleanupProcessingDisclosure.textContent = disclosure.processing || "";
    elements.cleanupFallbackDisclosure.textContent = disclosure.fallback || "";
    elements.cleanupCorpusDisclosure.textContent = disclosure.corpus || "";
    const validationError = configuration?.validation_error;
    elements.cleanupValidationDetail.hidden = typeof validationError !== "string";
    elements.cleanupValidationDetail.textContent = typeof validationError === "string"
      ? `Configuration status: ${validationError.replaceAll("_", " ")}.`
      : "";

    elements.modelLabel.textContent = routes.length
      ? routes.map((route) => providerNames[route.provider] || route.provider).join(" → ")
      : configuration?.status === "invalid"
        ? "Cleanup configuration invalid"
        : "Cleanup configuration needed";
  }

  function errorFields(error) {
    return [
      ["Operation", error.operation],
      ["Local time", error.localTime],
      ["Model", error.model === null ? "Not available" : error.model],
      ["HTTP status", error.httpStatus === null ? "Not available" : String(error.httpStatus)],
      ["Code", error.code],
      ["Sanitized message", error.message],
      ["Recovery action", error.retryAction],
    ];
  }

  function errorTrigger(kind) {
    return kind === "cleanup" ? elements.cleanupStatus : elements.publication;
  }

  function makeError({ operation, summary, model = null, httpStatus = null, code, message, retryAction }) {
    return {
      operation,
      summary,
      localTime: new Date().toLocaleString(),
      model,
      httpStatus,
      code,
      message,
      retryAction,
    };
  }

  function setError(kind, error) {
    errors[kind] = error;
    const trigger = errorTrigger(kind);
    if (kind === "cleanup") {
      elements.cleanupRecovery.hidden = error === null;
      elements.retryCleanup.hidden = error === null;
      elements.retryCleanupState.textContent = "";
    } else trigger.disabled = error === null;
    trigger.classList.toggle("has-error-details", error !== null);
    if (error === null) {
      trigger.removeAttribute("aria-label");
      if (elements.errorDialog.open && elements.errorDialog.dataset.kind === kind) {
        elements.errorDialog.close();
      }
      return;
    }
    const statusText = kind === "cleanup" ? "Cleanup unavailable" : trigger.textContent.trim();
    if (kind === "cleanup") trigger.textContent = statusText;
    trigger.setAttribute("aria-label", `${statusText}. View ${kind} error details`);
  }

  function setCleanupError(error) {
    setError("cleanup", error);
  }

  function setPublicationError(error) {
    setError("publication", error);
  }

  function openErrorDetails(kind) {
    const error = errors[kind];
    if (!error) return;
    elements.errorDialog.dataset.kind = kind;
    elements.errorLedger.textContent = "";
    errorFields(error).forEach(([label, value]) => {
      const term = document.createElement("dt");
      const description = document.createElement("dd");
      term.textContent = label;
      description.textContent = value;
      elements.errorLedger.append(term, description);
    });
    elements.copyError.textContent = "Copy details";
    elements.errorDialog.showModal();
  }

  async function copyError() {
    const error = errors[elements.errorDialog.dataset.kind];
    if (!error) return;
    const text = errorFields(error).map(([label, value]) => `${label}: ${value}`).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      elements.copyError.textContent = "Copied";
    } catch (_error) {
      elements.copyError.textContent = "Copy unavailable";
    }
    window.setTimeout(() => { elements.copyError.textContent = "Copy details"; }, 1_500);
  }

  function showCopyFeedback(buttonLabel, announcement) {
    window.clearTimeout(copyFeedbackTimer);
    elements.copyOutgoing.textContent = buttonLabel;
    elements.copyOutgoingState.textContent = announcement;
    copyFeedbackTimer = window.setTimeout(() => {
      elements.copyOutgoing.textContent = "Copy";
      elements.copyOutgoingState.textContent = "";
      copyFeedbackTimer = null;
    }, 1_500);
  }

  async function copyOutgoing() {
    if (!selectedOutgoingState().outgoing_text) return;
    try {
      await navigator.clipboard.writeText(selectedOutgoingState().outgoing_text);
      showCopyFeedback("Copied", "Outgoing copied.");
    } catch (error) {
      showCopyFeedback(
        "Copy unavailable",
        error?.message || "Outgoing could not be copied.",
      );
    }
  }

  async function safeHttpError(response, operation) {
    let detail = null;
    try {
      const payload = await response.json();
      if (
        payload && typeof payload.detail === "object"
        && typeof payload.detail.code === "string"
      ) detail = payload.detail;
    } catch (_error) {
      detail = null;
    }
    return makeError({
      operation,
      summary: `${operation} was rejected by the server.`,
      httpStatus: response.status,
      code: detail?.code || "server_rejection",
      message: typeof detail?.message === "string" ? detail.message : "No additional safe detail is available.",
      retryAction: typeof detail?.retry_action === "string" ? detail.retry_action : "Retry the operation.",
    });
  }

  function networkError(operation) {
    return makeError({
      operation,
      summary: `${operation} could not reach the local service.`,
      code: "network_unavailable",
      message: "The browser could not connect to the local API.",
      retryAction: "Check the local service, then retry.",
    });
  }

  function malformedResponseError(operation, httpStatus) {
    return makeError({
      operation,
      summary: `${operation} returned an unreadable response.`,
      httpStatus,
      code: "malformed_response",
      message: "The response did not match the expected safe API contract.",
      retryAction: "Retry the operation. If it continues, restart through the controlled workflow.",
    });
  }

  async function readJson(response, operation) {
    try {
      return await response.json();
    } catch (_error) {
      throw malformedResponseError(operation, response.status);
    }
  }

  function schedulePublication() {
    renderCountsAndSelection();
    setPublicationError(null);
    setPublicationState("pending", "Publishing…");
    publicationSequence += 1;
    window.clearTimeout(publicationTimer);
    publicationTimer = window.setTimeout(publishNow, PUBLICATION_DEBOUNCE_MS);
  }

  function publishNow() {
    window.clearTimeout(publicationTimer);
    publicationTimer = null;
    renderCountsAndSelection();
    setPublicationError(null);
    const snapshot = selectedOutgoingState();
    const sequence = ++publicationSequence;
    publicationChain = publicationChain.then(async () => {
      try {
        const response = await fetch("/api/outgoing-state", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(snapshot),
        });
        if (!response.ok) {
          const error = await safeHttpError(response, "Outgoing publication");
          if (sequence === publicationSequence) {
            setPublicationState("error", "State unavailable");
            setPublicationError(error);
          }
          return;
        }
        const result = await readJson(response, "Outgoing publication");
        if (!result || typeof result.revision !== "number") {
          if (sequence === publicationSequence) {
            setPublicationState("error", "State unavailable");
            setPublicationError(malformedResponseError("Outgoing publication", response.status));
          }
          return;
        }
        if (sequence === publicationSequence) {
          setPublicationError(null);
          setPublicationState("ready", "State published");
        }
      } catch (error) {
        if (sequence === publicationSequence) {
          setPublicationState("error", "State unavailable");
          setPublicationError(error?.code ? error : networkError("Outgoing publication"));
        }
      }
    });
    return publicationChain;
  }

  function clearPublishedState() {
    setPublicationError(null);
    const sequence = ++publicationSequence;
    publicationChain = publicationChain.then(async () => {
      try {
        const response = await fetch("/api/outgoing-state", { method: "DELETE" });
        if (!response.ok) {
          const error = await safeHttpError(response, "Outgoing clear");
          if (sequence === publicationSequence) {
            setPublicationState("error", "Clear not published");
            setPublicationError(error);
          }
          return;
        }
        const result = await readJson(response, "Outgoing clear");
        if (!result || typeof result.revision !== "number") {
          if (sequence === publicationSequence) {
            setPublicationState("error", "Clear not published");
            setPublicationError(malformedResponseError("Outgoing clear", response.status));
          }
          return;
        }
        if (sequence === publicationSequence) {
          setPublicationError(null);
          setPublicationState("ready", "State cleared");
        }
      } catch (error) {
        if (sequence === publicationSequence) {
          setPublicationState("error", "Clear not published");
          setPublicationError(error?.code ? error : networkError("Outgoing clear"));
        }
      }
    });
    return publicationChain;
  }

  function abortActiveRequest() {
    if (!activeRequest) return false;
    activeRequest.abort();
    activeRequest = null;
    requestSequence += 1;
    return true;
  }

  function restoreOriginalSelection(selection) {
    if (!selection.wasFocused) return;
    elements.original.focus({ preventScroll: true });
    const end = Math.min(selection.end, elements.original.value.length);
    elements.original.setSelectionRange(Math.min(selection.start, end), end);
  }

  function retryCleanup() {
    const explanation = manualPreparationProtected()
      ? "Retry blocked: your open or confirmed manual correction is protected. Edit Original to prepare new wording."
      : !errors.cleanup || !["error", "timeout"].includes(status)
        || draftPreparationMode === "off" || !elements.original.value.trim()
        ? "Retry is available only after preparation fails with preparation enabled."
        : "";
    elements.retryCleanupState.textContent = explanation;
    if (explanation) return;
    return runCleanup();
  }

  async function runCleanup() {
    if (manualPreparationProtected()) return;
    window.clearTimeout(cleanupTimer);
    cleanupTimer = null;
    abortActiveRequest();
    setCleanupError(null);
    clearCleanupAttempts();
    invalidateSmartRepairReview("pending");

    const originalText = elements.original.value;
    const requestDraftRevision = draftRevision;
    const correctionMode = effectiveCorrectionMode();
    if (!originalText.trim()) {
      seedPrepared(originalText);
      setStatus("unchanged");
      schedulePublication();
      return;
    }
    if (draftPreparationMode === "off") {
      seedPrepared();
      setStatus("disabled");
      schedulePublication();
      return;
    }
    const sequence = ++requestSequence;
    const controller = new AbortController();
    const selection = {
      wasFocused: document.activeElement === elements.original,
      start: elements.original.selectionStart,
      end: elements.original.selectionEnd,
    };
    activeRequest = controller;
    setStatus("cleaning");
    schedulePublication();

    try {
      const response = await fetch("/api/cleanup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          original_text: originalText,
          enabled: true,
          correction_mode: correctionMode,
          ...(Number.isInteger(activePromptVersionId)
            ? { prompt_version_id: activePromptVersionId }
            : {}),
        }),
        signal: controller.signal,
      });
      if (!response.ok) {
        const error = await safeHttpError(response, "Cleanup");
        if (
          sequence !== requestSequence
          || requestDraftRevision !== draftRevision
          || originalText !== elements.original.value
          || correctionMode !== effectiveCorrectionMode()
        ) return;
        seedPrepared(originalText);
        setStatus("error");
        setCleanupError(error);
        restoreOriginalSelection(selection);
        return;
      }
      const result = await readJson(response, "Cleanup");
      if (
        sequence !== requestSequence
        || requestDraftRevision !== draftRevision
        || originalText !== elements.original.value
        || correctionMode !== effectiveCorrectionMode()
      ) return;
      if (
        !result || typeof result.prepared_text !== "string"
        || !["prepared", "unchanged", "empty_input", "disabled", "timeout", "provider_error"].includes(result.status)
        || (correctionMode === "smart" && !validateSmartRepairs(
          result.lexical_repairs, originalText, result.prepared_text,
        ))
      ) {
        seedPrepared(originalText);
        setStatus("error");
        setCleanupError(malformedResponseError("Cleanup", response.status));
        restoreOriginalSelection(selection);
        return;
      }

      seedPrepared(["prepared", "unchanged"].includes(result.status) ? result.prepared_text : originalText,
        Array.isArray(result.lexical_repairs) ? result.lexical_repairs : []);
      renderCleanupAttempts(result);
      const statusMap = {
        prepared: "prepared",
        unchanged: "unchanged",
        empty_input: "unchanged",
        disabled: "disabled",
        timeout: "timeout",
        provider_error: "error",
      };
      setStatus(statusMap[result.status]);
      if (
        correctionMode === "smart"
        && ["prepared", "unchanged"].includes(result.status)
      ) showSmartRepairResult(result.lexical_repairs);
      if (["prepared", "unchanged"].includes(result.status)) {
        // Only bind after the existing request/revision/mode guards accept Prepared.
        // Incomplete checks cannot resolve omitted older findings.
        smartRepairs.forEach((entry) => {
          if (entry.kind === "finding") entry.recheck = "not-rechecked";
        });
        findingsProcessingStatus = ["complete", "partial", "unavailable"].includes(result.findings_status)
          ? result.findings_status : "unavailable";
        if (findingsProcessingStatus !== "unavailable" && !ingestFindings({
          original_text: originalText, revision: requestDraftRevision,
          prepared_text: result.prepared_text, prepared_generation: preparedGeneration,
          findings: result.findings,
        }, findingsProcessingStatus)) findingsProcessingStatus = "unavailable";
        renderSmartRepairReview();
      }
      if (result.status === "timeout" || result.status === "provider_error") {
        const safe = result.error;
        setCleanupError(makeError({
          operation: "Cleanup",
          summary: result.status === "timeout"
            ? "Cleanup timed out; Outgoing is using Original."
            : "Cleanup failed; Outgoing is using Original.",
          model: typeof result.model === "string" ? result.model : null,
          httpStatus: Number.isInteger(safe?.http_status) ? safe.http_status : null,
          code: typeof safe?.code === "string" ? safe.code : "cleanup_unavailable",
          message: typeof safe?.message === "string"
            ? safe.message
            : "No additional safe detail is available.",
          retryAction: typeof safe?.retry_action === "string"
            ? safe.retry_action
            : "Retry cleanup or continue with Original.",
        }));
      } else {
        setCleanupError(null);
      }
      restoreOriginalSelection(selection);
    } catch (error) {
      if (
        sequence !== requestSequence
        || requestDraftRevision !== draftRevision
        || originalText !== elements.original.value
        || correctionMode !== effectiveCorrectionMode()
      ) return;
      seedPrepared(originalText);
      setStatus("error");
      if (error.name !== "AbortError") {
        setCleanupError(error?.code ? error : networkError("Cleanup"));
      }
      restoreOriginalSelection(selection);
    } finally {
      if (sequence === requestSequence) {
        activeRequest = null;
        schedulePublication();
      }
    }
  }

  function scheduleCleanup() {
    window.clearTimeout(cleanupTimer);
    cleanupTimer = null;
    if (manualPreparationProtected()) return;
    setCleanupError(null);
    clearCleanupAttempts();
    invalidateSmartRepairReview(draftPreparationMode === "off" ? "not-rechecked" : "pending");
    if (draftPreparationMode === "off") {
      seedPrepared();
      setStatus("disabled");
      schedulePublication();
      return;
    }
    abortActiveRequest();
    setStatus("waiting");
    schedulePublication();
    cleanupTimer = window.setTimeout(
      runCleanup,
      CLEANUP_DEBOUNCE_MS,
    );
  }

  function originalIsFullySelected() {
    return elements.original.value.length > 0
      && elements.original.selectionStart === 0
      && elements.original.selectionEnd === elements.original.value.length;
  }

  function originalTextEdit() {
    const before = Array.from(currentOriginalText);
    const after = Array.from(elements.original.value);
    let start = 0;
    // Input alone supplies text, not occurrence identity. Without a captured range,
    // record a whole-text replacement so this edit and Undo/Redo cannot guess survivors.
    let prefixLimit = originalEditRange?.start ?? 0;
    if (originalEditRange?.inputType?.endsWith("Backward")) {
      // The post-edit caret identifies the deleted prefix even for repeated words.
      prefixLimit = Math.min(prefixLimit,
        Array.from(elements.original.value.slice(0, elements.original.selectionStart)).length);
    }
    while (start < prefixLimit && start < after.length && before[start] === after[start]) start += 1;
    let end = before.length;
    let afterEnd = after.length;
    const suffixLimit = originalEditRange?.end ?? before.length;
    while (end > suffixLimit && afterEnd > start && before[end - 1] === after[afterEnd - 1]) {
      end -= 1;
      afterEnd -= 1;
    }
    return {
      start, removed: before.slice(start, end).join(""), inserted: after.slice(start, afterEnd).join(""),
      beforeSelection: originalEditRange?.selection || [
        before.slice(0, start).join("").length, before.slice(0, end).join("").length,
      ],
      afterSelection: [elements.original.selectionStart, elements.original.selectionEnd],
    };
  }

  function updateFindingOccurrences(edit) {
    const { start } = edit;
    const end = start + Array.from(edit.removed).length;
    const delta = Array.from(edit.inserted).length - Array.from(edit.removed).length;
    smartRepairs = smartRepairs.filter((entry) => {
      if (entry.kind !== "finding") return true;
      const span = entry.original_span;
      // Track the exact occurrence, never search for matching wording elsewhere.
      if (span.end <= start) return true;
      if (span.start < end) return false;
      entry.original_span = { ...span, start: span.start + delta, end: span.end + delta };
      return true;
    });
  }

  function replayOriginalHistory(redo) {
    if (!confirmPreparedLoss()) return;
    const from = redo ? originalRedo : originalUndo;
    const to = redo ? originalUndo : originalRedo;
    originalComposition = null;
    replaceAllPending = false;
    originalEditRange = null;
    const transaction = from.pop();
    if (!transaction) return;
    // Only text edits live in this volatile history, never Inspection entries or bindings.
    replayingOriginalEdit = true;
    try {
      const edits = redo ? transaction : [...transaction].reverse();
      for (const edit of edits) {
        const removed = redo ? edit.removed : edit.inserted;
        const inserted = redo ? edit.inserted : edit.removed;
        const characters = Array.from(elements.original.value);
        const end = edit.start + Array.from(removed).length;
        originalEditRange = { start: edit.start, end };
        elements.original.value = characters.slice(0, edit.start).join("")
          + inserted + characters.slice(end).join("");
        handleOriginalInput({ isTrusted: false });
      }
      to.push(transaction);
      const selection = redo ? transaction.at(-1).afterSelection : transaction[0].beforeSelection;
      elements.original.setSelectionRange(...selection);
    } finally {
      replayingOriginalEdit = false;
      originalEditRange = null;
    }
  }

  function handleOriginalInput(event) {
    if (["historyUndo", "historyRedo"].includes(event.inputType)) {
      // Some input paths cannot cancel beforeinput. Discard the untracked native result
      // and replay our exact transaction instead, without treating it as a new edit.
      elements.original.value = currentOriginalText;
      replayOriginalHistory(event.inputType === "historyRedo");
      return;
    }
    const replacedAll = replaceAllPending;
    const originalChanged = elements.original.value !== currentOriginalText
      || (originalEditRange !== null && originalEditRange.end > originalEditRange.start)
      || (originalEditRange === null && Boolean(event.inputType?.startsWith("insert")));
    if (originalChanged || replacedAll) {
      const edit = originalTextEdit();
      if (!replacedAll) updateFindingOccurrences(edit);
      if (!replayingOriginalEdit) {
        if (originalComposition !== null) {
          if (!originalComposition.length) originalUndo.push(originalComposition);
          originalComposition.push(edit);
        } else originalUndo.push([edit]);
        originalRedo.length = 0;
      }
    }
    originalEditRange = null;
    if (originalChanged || replacedAll) {
      draftRevision += 1;
      if (replacedAll) passageId = crypto.randomUUID();
      elements.original.dataset.revision = String(draftRevision);
    }
    if (replacedAll) {
      draftPreparationMode = defaultPreparationMode;
      draftModeOverridden = false;
      elements.prepared.value = "";
      smartRepairs = [];
      selectedSmartRepair = null;
      invalidateSmartRepairReview();
    } else if (!currentOriginalText && elements.original.value && !draftModeOverridden) {
      draftPreparationMode = defaultPreparationMode;
    }
    replaceAllPending = false;
    currentOriginalText = elements.original.value;
    if (originalChanged || replacedAll) {
      smartRepairs = [];
      invalidateSmartRepairReview();
      seedPrepared();
    }
    renderCorrectionMode();
    const followsSyntheticPaste = syntheticPastePending && event.isTrusted;
    if (followsSyntheticPaste) {
      window.clearTimeout(syntheticPasteTimer);
      syntheticPastePending = false;
      const caret = elements.original.selectionEnd;
      window.requestAnimationFrame(() => {
        elements.original.focus({ preventScroll: true });
        elements.original.setSelectionRange(caret, caret);
      });
    }
    scheduleCleanup();
  }

  // Compatibility path for dictation tools that precede trusted input with a synthetic paste.
  elements.original.addEventListener("beforeinput", (event) => {
    if (["historyUndo", "historyRedo"].includes(event.inputType)) {
      if (event.cancelable !== false) {
        event.preventDefault();
        replayOriginalHistory(event.inputType === "historyRedo");
      }
      return;
    }
    replaceAllPending = originalIsFullySelected() && event.inputType?.startsWith("insert");
    if (!replaceAllPending && !confirmPreparedLoss()) {
      event.preventDefault();
      return;
    }
    originalEditRange = {
      start: Array.from(elements.original.value.slice(0, elements.original.selectionStart)).length,
      end: Array.from(elements.original.value.slice(0, elements.original.selectionEnd)).length,
      inputType: event.inputType,
      selection: [elements.original.selectionStart, elements.original.selectionEnd],
    };
  });
  elements.original.addEventListener("keydown", (event) => {
    if (!(event.metaKey || event.ctrlKey) || event.altKey || event.isComposing) return;
    const key = event.key.toLowerCase();
    if (key !== "z" && !(key === "y" && event.ctrlKey && !event.metaKey)) return;
    event.preventDefault();
    replayOriginalHistory(key === "y" || event.shiftKey);
  });
  elements.original.addEventListener("compositionstart", () => { originalComposition = []; });
  elements.original.addEventListener("compositionend", () => { originalComposition = null; });
  elements.original.addEventListener("paste", (event) => {
    replaceAllPending = originalIsFullySelected();
    if (!event.isTrusted) {
      syntheticPastePending = true;
      window.clearTimeout(syntheticPasteTimer);
      syntheticPasteTimer = window.setTimeout(() => {
        syntheticPastePending = false;
      }, 1_000);
    }
  });
  elements.original.addEventListener("input", handleOriginalInput);

  function applyDraftPreparationMode(nextMode) {
    if (!confirmPreparedLoss()) {
      elements.draftPreparationMode.value = draftPreparationMode;
      return;
    }
    draftPreparationMode = nextMode;
    elements.draftPreparationMode.value = nextMode;
    draftModeOverridden = true;
    renderCorrectionMode();
    draftRevision += 1;
    elements.original.dataset.revision = String(draftRevision);
    invalidateSmartRepairReview();
    seedPrepared();
    elements.prepared.dataset.repairCount = "0";
    if (draftPreparationMode === "off") {
      window.clearTimeout(cleanupTimer);
      abortActiveRequest();
      setCleanupError(null);
      setStatus("disabled");
      publishNow();
    } else {
      runCleanup();
    }
  }

  elements.draftPreparationMode.addEventListener("change", () => {
    applyDraftPreparationMode(elements.draftPreparationMode.value);
  });

  elements.defaultPreparationMode.addEventListener("change", async () => {
    const previousMode = defaultPreparationMode;
    const nextMode = elements.defaultPreparationMode.value;
    elements.defaultPreparationMode.disabled = true;
    elements.modeSaveState.textContent = "Saving preparation default…";
    try {
      const response = await fetch("/api/preferences/preparation-default", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ preparation_default: nextMode }),
      });
      if (!response.ok) throw await safeHttpError(response, "Preparation default");
      const result = await readJson(response, "Preparation default");
      if (!result || result.preparation_default !== nextMode) {
        throw malformedResponseError("Preparation default", response.status);
      }
      defaultPreparationMode = nextMode;
      elements.modeSaveState.textContent = `${titleCaseState(nextMode)} saved for the next Original.`;
      renderCorrectionMode();
    } catch (error) {
      defaultPreparationMode = previousMode;
      elements.modeSaveState.textContent = `${error.message} ${error.retryAction}`;
      renderCorrectionMode();
    } finally {
      elements.defaultPreparationMode.disabled = false;
    }
  });

  elements.layoutStacked.addEventListener("click", () => setLayoutPreference("stacked"));
  elements.layoutSideBySide.addEventListener("click", () => {
    if (!narrowWorkspace.matches) setLayoutPreference("side-by-side");
  });
  elements.maximizePrepared.addEventListener("click", () => toggleMaximizedPane("prepared"));
  elements.toggleSidebar.addEventListener("click", () => {
    sidebarCollapsed = !sidebarCollapsed;
    renderSidebar();
    saveWorkspacePreferences();
  });
  elements.retryCleanup.addEventListener("click", retryCleanup);
  elements.copyOutgoing.addEventListener("click", copyOutgoing);
  elements.clear.addEventListener("click", () => {
    if (!confirmPreparedLoss()) return;
    passageId = crypto.randomUUID();
    window.clearTimeout(cleanupTimer);
    window.clearTimeout(publicationTimer);
    abortActiveRequest();
    replaceAllPending = false;
    draftPreparationMode = defaultPreparationMode;
    draftRevision += 1;
    elements.original.dataset.revision = String(draftRevision);
    draftModeOverridden = false;
    currentOriginalText = "";
    originalEditRange = null;
    originalUndo.length = 0;
    originalRedo.length = 0;
    originalComposition = null;
    smartRepairs = [];
    selectedSmartRepair = null;
    invalidateSmartRepairReview();
    elements.original.value = "";
    seedPrepared("");
    elements.prepared.dataset.repairCount = "0";
    setCleanupError(null);
    clearCleanupAttempts();
    setStatus("unchanged");
    renderCorrectionMode();
    renderCountsAndSelection();
    clearPublishedState();
    elements.original.focus();
  });

  elements.cleanupStatus.addEventListener("click", () => openErrorDetails("cleanup"));
  elements.publication.addEventListener("click", () => openErrorDetails("publication"));
  elements.closeErrorDialog.addEventListener("click", () => elements.errorDialog.close());
  elements.errorDialog.addEventListener("click", (event) => {
    if (event.target === elements.errorDialog) elements.errorDialog.close();
  });
  elements.errorDialog.addEventListener("close", () => {
    elements.errorDialog.dataset.kind = "";
  });
  elements.copyError.addEventListener("click", copyError);

  elements.workspaceResizer.addEventListener("pointerdown", (event) => {
    activeResizePointer = event.pointerId;
    elements.workspaceResizer.setPointerCapture(event.pointerId);
    elements.workspaceResizer.classList.add("is-resizing");
    resizeFromPointer(event);
  });
  elements.workspaceResizer.addEventListener("pointermove", (event) => {
    if (event.pointerId === activeResizePointer) resizeFromPointer(event);
  });
  function finishResize(event) {
    if (event.pointerId !== activeResizePointer) return;
    activeResizePointer = null;
    elements.workspaceResizer.classList.remove("is-resizing");
    saveWorkspacePreferences();
  }
  elements.workspaceResizer.addEventListener("pointerup", finishResize);
  elements.workspaceResizer.addEventListener("pointercancel", finishResize);
  elements.workspaceResizer.addEventListener("dblclick", () => {
    setWorkspaceShare(
      effectiveLayout() === "side-by-side" ? DEFAULT_SIDE_BY_SIDE_SHARE : DEFAULT_STACKED_SHARE,
      true,
    );
  });
  elements.workspaceResizer.addEventListener("keydown", (event) => {
    const currentShare = Number(elements.workspaceResizer.getAttribute("aria-valuenow"));
    const sideBySide = effectiveLayout() === "side-by-side";
    const nextShare = {
      ArrowUp: sideBySide ? undefined : currentShare - 2,
      ArrowDown: sideBySide ? undefined : currentShare + 2,
      ArrowLeft: sideBySide ? currentShare - 2 : undefined,
      ArrowRight: sideBySide ? currentShare + 2 : undefined,
      Home: MINIMUM_ORIGINAL_SHARE,
      End: MAXIMUM_ORIGINAL_SHARE,
    }[event.key];
    if (nextShare === undefined) return;
    event.preventDefault();
    setWorkspaceShare(nextShare, true);
  });

  narrowWorkspace.addEventListener("change", renderWorkspaceLayout);

  function titleCaseState(value) {
    return String(value || "not_verified")
      .replaceAll("_", " ")
      .replace(/^./, (letter) => letter.toUpperCase());
  }

  function targetDefinitionFromForm() {
    return {
      display_name: elements.targetDisplayName.value,
      application_name: elements.targetApplicationName.value,
      application_bundle_id: elements.targetBundleId.value,
      icon: elements.targetIcon.value,
      send_strategy: elements.targetStrategy.value,
    };
  }

  function renderTargetErrors(target) {
    elements.targetErrors.textContent = "";
    const operationErrors = [...(target?.errors || [])];
    if (targetLocalError) operationErrors.push(targetLocalError);
    elements.targetErrors.hidden = operationErrors.length === 0;
    operationErrors.forEach((error) => {
      const record = document.createElement("article");
      const heading = document.createElement("strong");
      const message = document.createElement("p");
      const recovery = document.createElement("p");
      heading.textContent = `${titleCaseState(error.operation)} failed · ${error.code}`;
      message.textContent = error.message;
      recovery.textContent = error.retry_action;
      record.append(heading, message, recovery);
      elements.targetErrors.append(record);
    });
  }

  function personalCorrectionField(labelText, value, multiline = false) {
    const label = document.createElement("label");
    const field = document.createElement(multiline ? "textarea" : "input");
    label.append(document.createTextNode(labelText));
    field.value = value || "";
    field.readOnly = true;
    label.append(field);
    return { label, field };
  }

  function renderPersonalCorrections() {
    const { enabled, entries } = personalCorrectionProfile;
    elements.personalCorrectionsToggle.textContent = enabled
      ? "Disable Personal corrections"
      : "Enable Personal corrections";
    elements.personalCorrectionsToggle.disabled = entries.length === 0;
    elements.personalCorrectionsState.textContent = enabled
      ? "Enabled for this local profile."
      : entries.length
        ? "Disabled globally. Saved corrections are retained."
        : "No saved corrections. First reviewed Save creates the profile. Contextual reuse is not active.";
    elements.personalCorrectionsEmpty.hidden = entries.length > 0;
    elements.personalCorrectionList.textContent = "";
    entries.forEach((entry) => {
      const form = document.createElement("article");
      form.dataset.entryId = entry.id;
      const header = document.createElement("header");
      const title = document.createElement("h4");
      const enabledLabel = document.createElement("label");
      const enabledInput = document.createElement("input");
      const fields = document.createElement("div");
      const term = personalCorrectionField("Reusable intended phrase", entry.intended_term);
      const aliases = document.createElement("section");
      const aliasTitle = document.createElement("h5");
      aliasTitle.textContent = "Reusable before phrases";
      aliases.append(aliasTitle);
      entry.aliases.forEach((alias) => {
        const row = document.createElement("div");
        row.className = "personal-correction-alias";
        row.dataset.aliasId = alias.id;
        const phrase = document.createElement("span");
        phrase.textContent = alias.observed_alias;
        const remove = document.createElement("button");
        remove.className = "button button-quiet";
        remove.type = "button";
        remove.textContent = "Remove alias…";
        remove.addEventListener("click", () => previewCorrectionDeletion(entry, alias));
        row.append(phrase, remove);
        if (alias.ambiguous) {
          const warning = document.createElement("span");
          warning.className = "personal-correction-alias-warning";
          warning.textContent = "This alias also appears under another intended term.";
          row.append(warning);
        }
        aliases.append(row);
      });
      if (!entry.aliases.length) aliases.append("No aliases remain.");
      const context = personalCorrectionField(
        "Applicability context", entry.applicability_context || "", true,
      );
      const footer = document.createElement("footer");
      const state = document.createElement("span");
      form.className = `personal-correction-card${entry.enabled ? "" : " is-disabled"}`;
      title.textContent = entry.intended_term;
      enabledLabel.className = "personal-correction-enabled";
      enabledInput.type = "checkbox";
      enabledInput.checked = entry.enabled;
      enabledInput.disabled = true;
      enabledLabel.append(enabledInput, document.createTextNode("Enabled"));
      header.append(title, enabledLabel);
      fields.className = "personal-correction-fields";
      fields.append(term.label, aliases, context.label);
      state.textContent = `${entry.operation || "Legacy operation not recorded"} · Revision ${entry.revision} · ${entry.enabled ? "Enabled" : "Disabled; evidence retained"}`;
      state.setAttribute("role", "status");
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "button button-quiet";
      remove.textContent = "Delete correction…";
      remove.addEventListener("click", () => previewCorrectionDeletion(entry));
      footer.append(state, remove);
      const metadata = document.createElement("details");
      metadata.className = "personal-correction-metadata";
      const summary = document.createElement("summary");
      summary.textContent = "Identifiers and timestamps";
      metadata.append(summary);
      approvalText(metadata, "Current saved fields", entry);
      const history = document.createElement("details");
      history.className = "personal-correction-history";
      const historyTitle = document.createElement("summary");
      historyTitle.textContent = "Linked approvals and event history";
      history.append(historyTitle);
      history.addEventListener("toggle", () => {
        if (history.open && history.childElementCount === 1) loadCorrectionHistory(entry, history);
      });
      form.append(header, fields, footer, metadata, history);
      elements.personalCorrectionList.append(form);
    });
  }

  let correctionLoadRequest = 0;
  let deletionRequest = 0;
  let deletionSelection = null;
  let deletionPending = false;

  async function loadCorrectionHistory(entry, container) {
    const state = document.createElement("p");
    state.setAttribute("role", "status");
    state.textContent = "Reading history…";
    container.append(state);
    try {
      const response = await fetch(`/api/personal-corrections/entries/${entry.id}/history`, { cache: "no-store" });
      if (!response.ok) throw new Error("unavailable");
      const history = await readJson(response, "Correction history");
      if (!container.isConnected) return;
      if (history?.entry_id !== entry.id || !Array.isArray(history.episodes)
        || !Array.isArray(history.events) || history.episodes.length > 20 || history.events.length > 20) {
        throw new Error("invalid history");
      }
      state.textContent = `${history.episode_count} linked approvals · ${history.event_count} events. Showing the latest 20 of each at most. Historical evidence is separate from current wording; legacy fields may be absent.`;
      history.episodes.forEach((episode) => {
        const inspect = document.createElement("button");
        inspect.className = "button button-quiet";
        inspect.type = "button";
        inspect.textContent = `${episode.created_at} · ${episode.correction_contract_version} · Inspect approval`;
        inspect.addEventListener("click", () => {
          inspectApproval(episode.approval_id);
          elements.approvalDetailState.scrollIntoView({ block: "start" });
        });
        container.append(inspect);
      });
      approvalText(container, "Content-minimized events", history.events);
    } catch {
      if (container.isConnected) state.textContent = "History could not be read. Reload corrections to retry; no save outcome can be inferred.";
    }
  }

  function closeCorrectionDeletion() {
    ++deletionRequest;
    deletionSelection = null;
    elements.deletionUnderstood.checked = false;
    elements.deletionConfirm.disabled = true;
    elements.deletionTarget.textContent = "";
    elements.deletionCounts.textContent = "";
    elements.deletionState.textContent = "";
    if (elements.deletionDialog.open) elements.deletionDialog.close();
  }

  async function previewCorrectionDeletion(entry, alias = null) {
    if (deletionPending) return;
    closeCorrectionDeletion();
    const request = deletionRequest;
    const path = `/api/personal-corrections/entries/${entry.id}`
      + (alias ? `/aliases/${alias.id}` : "");
    const conditions = {
      expected_revision: entry.revision,
      expected_authorization_generation: personalCorrectionProfile.authorization_generation,
    };
    elements.deletionTitle.textContent = alias ? "Remove this alias?" : "Delete this correction?";
    elements.deletionTarget.textContent = alias ? alias.observed_alias : entry.intended_term;
    elements.deletionState.textContent = "Reading the shared-evidence deletion preview…";
    elements.deletionDialog.showModal();
    elements.deletionCancel.focus();
    try {
      const response = await fetch(path + "/deletion-preview", {
        method: "POST", headers: { "Content-Type": "application/json" },
        cache: "no-store", body: JSON.stringify(conditions),
      });
      const preview = response.ok ? await readJson(response, "Deletion preview") : null;
      if (request !== deletionRequest) return;
      if (!response.ok) {
        elements.deletionState.textContent = response.status === 409 || response.status === 404
          ? "This correction changed or is unavailable. Cancel and reload corrections, then review a new preview. Nothing was deleted."
          : "Deletion preview could not be read. Nothing was deleted. Cancel and reload corrections to retry.";
        return;
      }
      const counts = [preview?.affected_episode_count, preview?.affected_mapping_count,
        preview?.affected_event_count, preview?.surviving_entry_count];
      if (preview?.target?.entry_id !== entry.id || preview.target.alias_id !== (alias?.id || null)
        || preview.expected_revision !== conditions.expected_revision
        || preview.expected_authorization_generation !== conditions.expected_authorization_generation
        || preview.scope !== "current_state_live_database"
        || !/^[0-9a-f]{64}$/.test(preview.graph_fingerprint)
        || !counts.every(value => Number.isSafeInteger(value) && value >= 0)) {
        throw new Error("invalid preview");
      }
      deletionSelection = { path, conditions: { ...conditions, graph_fingerprint: preview.graph_fingerprint } };
      elements.deletionCounts.textContent = `${counts[0]} entire shared approvals · ${counts[1]} mappings · ${counts[2]} events will be removed. ${counts[3]} surviving corrections keep their wording but lose this shared evidence.`;
      elements.deletionState.textContent = "Review the consequences, then explicitly confirm. Cancellation changes nothing.";
      elements.deletionConfirm.disabled = !elements.deletionUnderstood.checked;
    } catch {
      if (request === deletionRequest) elements.deletionState.textContent = "Deletion preview could not be read. Nothing was deleted. Cancel and reload corrections to retry.";
    }
  }

  elements.deletionCancel.addEventListener("click", closeCorrectionDeletion);
  elements.deletionDialog.addEventListener("cancel", (event) => {
    if (deletionPending) event.preventDefault();
    else closeCorrectionDeletion();
  });
  elements.deletionUnderstood.addEventListener("change", () => {
    elements.deletionConfirm.disabled = !deletionSelection || !elements.deletionUnderstood.checked;
  });
  elements.deletionConfirm.addEventListener("click", async () => {
    if (!deletionSelection || !elements.deletionUnderstood.checked) return;
    const { path, conditions } = deletionSelection;
    deletionSelection = null; // A confirmation is single-use, even if its acknowledgement is lost.
    deletionPending = true;
    elements.deletionConfirm.disabled = true;
    elements.deletionCancel.disabled = true;
    elements.deletionUnderstood.disabled = true;
    elements.deletionState.textContent = "Deleting from this state…";
    ++correctionLoadRequest;
    elements.personalCorrectionList.replaceChildren();
    ++approvalPageRequest;
    closeApprovalDetail();
    elements.approvalsList.replaceChildren();
    let message;
    try {
      const response = await fetch(path, {
        method: "DELETE", headers: { "Content-Type": "application/json" },
        cache: "no-store", body: JSON.stringify(conditions),
      });
      message = response.ok ? "Deletion completed in this state's live database. Other states, user exports and older protected backups were not deleted."
        : response.status === 409 ? "Deletion refused because the correction or shared evidence changed. Nothing was overwritten. Review a fresh preview before deleting."
          : "Deletion outcome is unknown. Reload current corrections and inspect approval detail; do not automatically retry or resubmit an old approval.";
    } catch {
      message = "Deletion outcome is unknown. Reload current corrections and inspect approval detail; do not automatically retry or resubmit an old approval.";
    }
    closeCorrectionDeletion();
    deletionPending = false;
    elements.deletionCancel.disabled = false;
    elements.deletionUnderstood.disabled = false;
    // Retire all old management/history DOM before re-reading after a possible commit.
    personalCorrectionProfile = { ...personalCorrectionProfile, entries: [] };
    ++correctionLoadRequest;
    elements.personalCorrectionList.replaceChildren();
    preparedReview.invalidate();
    preparedReview.request();
    if (!elements.settingsManager.hidden) {
      try { await loadPersonalCorrections(); } catch { message += " Current corrections could not be reloaded."; }
      loadApprovalPage();
    }
    elements.personalCorrectionsState.textContent = message;
  });

  async function loadPersonalCorrections() {
    const request = ++correctionLoadRequest;
    const response = await fetch("/api/personal-corrections", { cache: "no-store" });
    if (!response.ok) throw await safeHttpError(response, "Personal corrections loading");
    const profile = await readJson(response, "Personal corrections loading");
    if (!profile || typeof profile.enabled !== "boolean" || !Array.isArray(profile.entries)) {
      throw malformedResponseError("Personal corrections loading", response.status);
    }
    if (request !== correctionLoadRequest) return;
    closeCorrectionDeletion();
    const changed = personalCorrectionProfile.application_instance_id
      && (profile.application_instance_id !== personalCorrectionProfile.application_instance_id
        || profile.authorization_generation !== personalCorrectionProfile.authorization_generation);
    personalCorrectionProfile = profile;
    if (changed) { preparedReview.invalidate(); preparedReview.request(); }
    renderPersonalCorrections();
  }

  // Recovery owns only this read-only surface. It never updates the live profile,
  // review binding, saved-item lineage, or any editor/output state.
  let approvalPageRequest = 0;
  let approvalDetailRequest = 0;
  let nextApprovalCursor = null;

  function closeApprovalDetail() {
    ++approvalDetailRequest;
    elements.approvalDetail.replaceChildren();
    elements.approvalDetailState.textContent = "";
    elements.approvalClose.hidden = true;
  }

  function approvalText(container, label, value) {
    const structured = value !== null && typeof value === "object";
    const heading = document.createElement(structured ? "summary" : "h5");
    heading.textContent = label;
    const text = document.createElement("pre");
    text.textContent = value === undefined ? "Unavailable in this historical receipt."
      : value === null ? "Not recorded."
        : typeof value === "object" ? JSON.stringify(value, null, 2) : String(value);
    if (structured) {
      const details = document.createElement("details");
      details.append(heading, text);
      container.append(details);
    } else container.append(heading, text);
  }

  function renderApprovalDetail(receipt) {
    const approval = receipt.approval;
    const historical = document.createElement("article");
    const title = document.createElement("h4");
    title.textContent = "Historical approval — immutable saved evidence";
    historical.append(title);
    const { original_text, mappings, observed_sentence, intended_sentence, ...metadata } = approval;
    approvalText(historical, "Receipt and source binding", {
      receipt_version: receipt.receipt_version ?? "v2 receipt (unversioned envelope)", ...metadata,
    });
    if (!approval.binding) approvalText(historical, "Prepared binding", undefined);
    approvalText(historical, "Retained Original (exact whitespace)", original_text);
    approvalText(historical, "Optional observed sentence", observed_sentence);
    approvalText(historical, "Optional intended sentence", intended_sentence);
    mappings.forEach((mapping) => {
      const section = document.createElement("section");
      const heading = document.createElement("h4");
      heading.textContent = `Mapping ${mapping.ordinal} · ${mapping.operation}`;
      section.append(heading);
      approvalText(section, "Reusable before phrase", mapping.reusable_before_text);
      approvalText(section, "Reusable intended phrase", mapping.reusable_intended_text);
      approvalText(section, "Exact restriction", Object.hasOwn(mapping, "applicability_context")
        ? mapping.applicability_context : approval.applicability_context);
      approvalText(section, "Saved entry revision", mapping.saved_entry_revision);
      if (!mapping.before_change_span || !mapping.after_change_span) {
        approvalText(section, "Change spans", undefined);
      }
      approvalText(section, "Source / provenance", mapping.occurrences);
      const { reusable_before_text, reusable_intended_text, occurrences, ...evidence } = mapping;
      approvalText(section, "Recorded operation, spans and identifiers", evidence);
      historical.append(section);
    });
    const current = document.createElement("article");
    const currentTitle = document.createElement("h4");
    currentTitle.textContent = "Current state at inspection — not historical approval";
    current.append(currentTitle);
    const explanation = document.createElement("p");
    explanation.textContent = "Current entries may be revised or disabled. Saved revisions above never come from current entries. Inspection does not re-enable or revise anything.";
    current.append(explanation);
    if (receipt.profile) {
      const state = document.createElement("p");
      state.textContent = `Current profile: ${receipt.profile.enabled ? "enabled" : "disabled"}.`;
      current.append(state);
    }
    (receipt.corrections || []).forEach((entry) => {
      const state = document.createElement("p");
      state.textContent = `Current entry ${entry.id}: revision ${entry.revision}, ${entry.enabled ? "enabled" : "disabled"}.`;
      current.append(state);
    });
    approvalText(current, "Current profile", receipt.profile);
    approvalText(current, "Current corrections", receipt.corrections);
    elements.approvalDetail.replaceChildren(historical, current);
  }

  async function inspectApproval(id) {
    closeApprovalDetail();
    elements.approvalUuid.value = id;
    if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(id)) {
      elements.approvalDetailState.textContent = "Enter a canonical lowercase approval UUID.";
      return;
    }
    const request = approvalDetailRequest;
    elements.approvalClose.hidden = false;
    elements.approvalDetailState.textContent = "Reading selected approval…";
    try {
      const response = await fetch(`/api/personal-corrections/episodes/${id}`, { cache: "no-store" });
      if (request !== approvalDetailRequest) return;
      if (!response.ok) {
        elements.approvalDetailState.textContent = response.status === 404
          ? "Approval unavailable in this database. It may have been deleted; this does not prove no save occurred. Do not replay with a fresh UUID."
          : "Approval could not be read. Save outcome remains unknown. Retry inspection, not saving.";
        return;
      }
      const receipt = await readJson(response, "Approval inspection");
      if (request !== approvalDetailRequest) return;
      if (receipt?.approval?.approval_id !== id || !Array.isArray(receipt.approval.mappings)) {
        throw new Error("invalid receipt");
      }
      renderApprovalDetail(receipt);
      elements.approvalDetailState.textContent = "Committed approval found. This is inspection only; no draft or saved-item link was restored.";
    } catch {
      if (request !== approvalDetailRequest) return;
      elements.approvalDetailState.textContent = "Approval could not be read. Save outcome remains unknown. Retry inspection, not saving.";
    }
  }

  async function loadApprovalPage(cursor = null) {
    const request = ++approvalPageRequest;
    closeApprovalDetail();
    nextApprovalCursor = null;
    elements.approvalsOlder.disabled = true;
    elements.approvalsList.replaceChildren();
    elements.approvalsState.textContent = "Reading approval summaries…";
    try {
      const query = new URLSearchParams({ limit: "20" });
      if (cursor !== null) query.set("cursor", cursor);
      const response = await fetch(`/api/personal-corrections/episodes?${query}`, { cache: "no-store" });
      if (!response.ok) throw new Error("unavailable");
      const page = await readJson(response, "Recent approvals");
      if (request !== approvalPageRequest) return;
      if (!Array.isArray(page?.episodes) || page.episodes.length > 20
        || !(page.next_cursor === null || typeof page.next_cursor === "string")) {
        throw new Error("invalid page");
      }
      elements.approvalsList.replaceChildren(...page.episodes.map((summary) => {
        const item = document.createElement("li");
        const button = document.createElement("button");
        button.type = "button";
        button.className = "button button-quiet";
        button.textContent = `${summary.created_at} · ${summary.approval_id} · ${summary.correction_contract_version} · ${summary.mapping_count} mappings · Original ${summary.snapshot_available ? "retained" : "unavailable"}`;
        button.addEventListener("click", () => inspectApproval(summary.approval_id));
        item.append(button);
        return item;
      }));
      nextApprovalCursor = page.next_cursor;
      elements.approvalsOlder.disabled = nextApprovalCursor === null;
      elements.approvalsState.textContent = page.episodes.length
        ? "Up to 20 summaries per page, newest first. Select one to retrieve private wording."
        : "No approvals on this page. Absence does not prove that an uncertain save never committed. Refresh latest or inspect a known UUID.";
    } catch {
      if (request !== approvalPageRequest) return;
      elements.approvalsState.textContent = "Approval summaries could not be read. Retry Latest approvals; no save outcome can be inferred.";
    }
  }

  elements.approvalsLatest.addEventListener("click", () => loadApprovalPage());
  elements.approvalsOlder.addEventListener("click", () => {
    if (nextApprovalCursor !== null) loadApprovalPage(nextApprovalCursor);
  });
  elements.approvalLookup.addEventListener("submit", (event) => {
    event.preventDefault();
    inspectApproval(elements.approvalUuid.value);
  });
  elements.approvalClose.addEventListener("click", closeApprovalDetail);
  elements.approvalUuid.addEventListener("input", closeApprovalDetail);
  document.querySelector("#inspect-prepared-approvals").addEventListener("click", () => {
    elements.approvalUuid.value = preparedReview.lastApprovalId || "";
    showDestination("settings");
    document.querySelector("#approval-inspection").scrollIntoView({ block: "start" });
  });

  function renderTargetList() {
    elements.targetList.textContent = "";
    if (targetRecords.length === 0) {
      const empty = document.createElement("p");
      empty.className = "target-list-empty";
      empty.textContent = "No targets are configured. Create one from a common preset or manually.";
      elements.targetList.append(empty);
    }
    targetRecords.forEach((target) => {
      const item = document.createElement("div");
      const row = document.createElement("button");
      const identity = document.createElement("span");
      const state = document.createElement("span");
      item.className = "target-grid-item";
      item.setAttribute("role", "listitem");
      row.type = "button";
      row.className = "target-row";
      row.dataset.targetId = target.id;
      row.setAttribute("aria-label", `Edit ${target.display_name}, ${titleCaseState(target.state)}`);
      identity.textContent = `${target.icon} ${target.display_name}`;
      state.textContent = `${target.application_name} · ${titleCaseState(target.state)}`;
      row.append(identity, state);
      row.addEventListener("click", () => selectTarget(target.id));
      item.append(row);
      elements.targetList.append(item);
    });
    elements.targetList.append(elements.targetAddItem);
  }

  function populateTargetForm(target) {
    selectedTargetId = target?.id || null;
    targetDraftIsNew = !target;
    targetLocalError = null;
    elements.targetDetailTitle.textContent = target?.display_name || "New target";
    elements.targetDisplayName.value = target?.display_name || "";
    elements.targetApplicationName.value = target?.application_name || "";
    elements.targetBundleId.value = target?.application_bundle_id || "";
    elements.targetIcon.value = target?.icon || "🧵";
    elements.targetStrategy.value = target?.send_strategy || "synthetic_paste";
    elements.targetPreset.value = "manual";
    elements.targetPreview.value = target?.preview || "Save definition to generate a command preview.";
    elements.targetPrimaryState.textContent = titleCaseState(target?.state || "not_installed");
    elements.targetInstallationState.textContent = titleCaseState(target?.installation || "not_installed");
    elements.targetAvailability.textContent = titleCaseState(target?.availability || "not_verified");
    elements.targetPermission.textContent = titleCaseState(target?.permission || "not_verified");
    elements.targetReadinessAction.textContent = target
      ? `${target.availability_action} ${target.permission_action}`
      : "Save the definition before checking readiness.";
    elements.installTarget.disabled = !target || !target.enabled;
    elements.installTarget.textContent = !target || target.installation === "not_installed"
      ? "Install command"
      : "Regenerate command";
    elements.toggleTargetEnabled.disabled = !target;
    elements.toggleTargetEnabled.textContent = target?.enabled === false
      ? "Enable target"
      : "Disable target";
    elements.removeTarget.disabled = !target;
    targetDirty = false;
    elements.targetSaveState.textContent = target ? "Saved" : "Not saved";
    renderTargetErrors(target);
    renderTargetList();
    if (!elements.targetDialog.open) elements.targetDialog.showModal();
  }

  function confirmDiscardTargetDraft() {
    return !targetDirty || window.confirm("Discard unsaved target definition changes?");
  }

  function selectTarget(targetId) {
    if (!confirmDiscardTargetDraft()) return;
    const target = targetRecords.find((candidate) => candidate.id === targetId);
    if (target) populateTargetForm(target);
  }

  async function loadTargets(preferredId = selectedTargetId) {
    const response = await fetch("/api/targets");
    if (!response.ok) throw await safeHttpError(response, "Target loading");
    const result = await readJson(response, "Target loading");
    if (!result || !Array.isArray(result.targets)) {
      throw malformedResponseError("Target loading", response.status);
    }
    targetRecords = result.targets;
    const selected = targetRecords.find((target) => target.id === preferredId)
      || null;
    renderTargetList();
    if (selected) populateTargetForm(selected);
  }

  async function targetRequest(operation, url, options = {}) {
    targetLocalError = null;
    const response = await fetch(url, options);
    if (!response.ok) {
      const error = await safeHttpError(response, operation);
      targetLocalError = {
        operation,
        code: error.code,
        message: error.message,
        retry_action: error.retryAction,
      };
      renderTargetErrors(targetRecords.find((target) => target.id === selectedTargetId));
      throw error;
    }
    if (response.status === 204) return null;
    return readJson(response, operation);
  }

  function showDestination(destination) {
    const settingsVisible = destination === "settings";
    const workspaceVisible = !settingsVisible;
    elements.workspace.hidden = !workspaceVisible;
    elements.workspaceControls.hidden = !workspaceVisible;
    elements.workspaceOutgoing.hidden = !workspaceVisible;
    elements.settingsManager.hidden = !settingsVisible;
    elements.navWorkspace.classList.toggle("is-active", workspaceVisible);
    elements.navSettings.classList.toggle("is-active", settingsVisible);
    elements.navWorkspace.toggleAttribute("aria-current", workspaceVisible);
    elements.navSettings.toggleAttribute("aria-current", settingsVisible);
    if (!settingsVisible && elements.targetDialog.open) elements.targetDialog.close();
    if (!settingsVisible) {
      closeCorrectionDeletion();
      ++correctionLoadRequest;
      elements.personalCorrectionList.replaceChildren();
      ++approvalPageRequest;
      closeApprovalDetail();
    }
    if (settingsVisible) {
      loadApprovalPage();
      loadPersonalCorrections().catch(() => {
        elements.personalCorrectionsState.textContent = "Personal corrections could not be loaded.";
      });
    }
    if (settingsVisible && targetRecords.length === 0) {
      loadTargets().catch((error) => {
        targetLocalError = {
          operation: "target loading",
          code: error.code || "network_unavailable",
          message: error.message || "Targets could not be loaded.",
          retry_action: error.retryAction || "Retry loading targets.",
        };
        renderTargetErrors(null);
      });
    }
  }

  elements.navWorkspace.addEventListener("click", () => {
    if (!confirmDiscardTargetDraft()) return;
    targetDirty = false;
    showDestination("workspace");
  });
  elements.navSettings.addEventListener("click", () => showDestination("settings"));
  elements.personalCorrectionsReload.addEventListener("click", async () => {
    closeCorrectionDeletion();
    try { await loadPersonalCorrections(); }
    catch { elements.personalCorrectionsState.textContent = "Personal corrections could not be reloaded. Retry when ready."; }
  });
  elements.personalCorrectionsToggle.addEventListener("click", async () => {
    elements.personalCorrectionsToggle.disabled = true;
    elements.personalCorrectionsState.textContent = "Saving…";
    try {
      const response = await fetch("/api/personal-corrections/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          enabled: !personalCorrectionProfile.enabled,
          expected_authorization_generation: personalCorrectionProfile.authorization_generation,
        }),
      });
      if (!response.ok) throw await safeHttpError(response, "Personal corrections profile");
      personalCorrectionProfile = {
        ...personalCorrectionProfile,
        ...await readJson(response, "Personal corrections profile"),
      };
      preparedReview.invalidate();
      preparedReview.request();
      renderPersonalCorrections();
    } catch (_error) {
      elements.personalCorrectionsState.textContent = "Profile change failed. Retry when ready.";
    } finally {
      elements.personalCorrectionsToggle.disabled = false;
    }
  });
  elements.newTarget.addEventListener("click", () => {
    if (confirmDiscardTargetDraft()) populateTargetForm(null);
  });
  elements.targetListBack.addEventListener("click", () => {
    if (!confirmDiscardTargetDraft()) return;
    targetDirty = false;
    elements.targetDialog.close();
  });
  elements.targetDialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    if (!confirmDiscardTargetDraft()) return;
    targetDirty = false;
    elements.targetDialog.close();
  });
  elements.targetDialog.addEventListener("click", (event) => {
    if (event.target !== elements.targetDialog || !confirmDiscardTargetDraft()) return;
    targetDirty = false;
    elements.targetDialog.close();
  });
  elements.targetPreset.addEventListener("change", () => {
    const preset = targetPresets[elements.targetPreset.value];
    if (!preset) return;
    [
      elements.targetDisplayName.value,
      elements.targetApplicationName.value,
      elements.targetBundleId.value,
      elements.targetStrategy.value,
    ] = preset;
    targetDirty = true;
    elements.targetSaveState.textContent = "Unsaved changes";
  });
  [
    elements.targetDisplayName,
    elements.targetApplicationName,
    elements.targetBundleId,
    elements.targetIcon,
    elements.targetStrategy,
  ].forEach((field) => field.addEventListener("input", () => {
    targetDirty = true;
    elements.targetSaveState.textContent = "Unsaved changes";
  }));
  elements.targetDetail.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!elements.targetDetail.reportValidity()) return;
    elements.targetSaveState.textContent = "Saving…";
    const url = targetDraftIsNew ? "/api/targets" : `/api/targets/${selectedTargetId}`;
    try {
      const saved = await targetRequest("save definition", url, {
        method: targetDraftIsNew ? "POST" : "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(targetDefinitionFromForm()),
      });
      selectedTargetId = saved.id;
      await loadTargets(saved.id);
    } catch (_error) {
      elements.targetSaveState.textContent = "Save failed";
    }
  });
  elements.installTarget.addEventListener("click", async () => {
    if (targetDirty) {
      elements.targetSaveState.textContent = "Save changes before installing";
      return;
    }
    elements.installTarget.disabled = true;
    elements.installTarget.textContent = "Installing…";
    try {
      await targetRequest("install", `/api/targets/${selectedTargetId}/install`, { method: "POST" });
      await loadTargets(selectedTargetId);
    } catch (_error) {
      elements.installTarget.disabled = false;
      elements.installTarget.textContent = "Retry installation";
    }
  });
  elements.checkTarget.addEventListener("click", () => loadTargets(selectedTargetId));
  elements.toggleTargetEnabled.addEventListener("click", async () => {
    const target = targetRecords.find((candidate) => candidate.id === selectedTargetId);
    if (!target || !confirmDiscardTargetDraft()) return;
    const operation = target.enabled ? "disable" : "enable";
    const consequence = target.enabled
      ? "Disable this target? Its recognized Sayloom-owned command will be removed. Outgoing will not change."
      : "Enable this target? It will remain uninstalled until you explicitly install it.";
    if (!window.confirm(consequence)) return;
    try {
      await targetRequest(operation, `/api/targets/${target.id}/${operation}`, { method: "POST" });
      await loadTargets(target.id);
    } catch (_error) { /* Persistent target error is rendered above. */ }
  });
  elements.removeTarget.addEventListener("click", async () => {
    const target = targetRecords.find((candidate) => candidate.id === selectedTargetId);
    if (!target || !confirmDiscardTargetDraft()) return;
    if (!window.confirm(
      `Remove ${target.display_name}? Its recognized Sayloom-owned command and definition will be deleted. Outgoing will not change.`,
    )) return;
    try {
      await targetRequest("remove", `/api/targets/${target.id}`, { method: "DELETE" });
      selectedTargetId = null;
      targetDirty = false;
      elements.targetDialog.close();
      await loadTargets();
    } catch (_error) { /* Persistent target error is rendered above. */ }
  });

  document.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      event.preventDefault();
      retryCleanup();
    }
  });

  window.addEventListener("blur", () => {
    returnSelectionPending = true;
  });
  window.addEventListener("beforeunload", (event) => {
    if (!targetDirty && !(preparedReview.model?.dirty && document.querySelector("#warn-discard").checked)) return;
    event.preventDefault();
    event.returnValue = "";
  });
  window.addEventListener("focus", () => {
    if (!returnSelectionPending || !elements.original.value) return;
    returnSelectionPending = false;
    window.requestAnimationFrame(() => {
      elements.original.focus({ preventScroll: true });
      elements.original.setSelectionRange(0, elements.original.value.length);
    });
  });

  async function initialize() {
    try {
      readWorkspacePreferences();
      renderSidebar();
      renderMaximizedPane();
      renderWorkspaceLayout();
      const [configResponse] = await Promise.all([
        fetch("/api/config"),
        clearPublishedState(),
      ]);
      if (!configResponse.ok) throw await safeHttpError(configResponse, "Workspace configuration");
      const config = await readJson(configResponse, "Workspace configuration");

      defaultPreparationMode = ["off", "conservative", "smart"].includes(config.preparation_default)
        ? config.preparation_default
        : "conservative";
      activePromptVersionId = Number.isInteger(config.active_prompt_version_id)
        ? config.active_prompt_version_id
        : null;
      draftPreparationMode = defaultPreparationMode;
      draftModeOverridden = false;
      currentOriginalText = elements.original.value;
      elements.modeSaveState.textContent = `${titleCaseState(defaultPreparationMode)} is the saved default.`;
      renderCorrectionMode();
      renderCleanupConfiguration(config.cleanup_configuration);

      invalidateSmartRepairReview();
      seedPrepared();
      loadPersonalCorrections().catch(() => {});
      setStatus(draftPreparationMode === "off" ? "disabled" : "unchanged");
      renderCountsAndSelection();
      if (!elements.original.value) elements.original.focus({ preventScroll: true });
    } catch (error) {
      const safe = error?.code ? error : networkError("Workspace configuration");
      setStatus("error");
      setCleanupError(safe);
    }
  }

  initialize();
})();
