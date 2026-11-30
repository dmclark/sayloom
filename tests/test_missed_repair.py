import json
import sqlite3
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from local_text.app import create_app
from local_text.config import Settings


def candidate_request(before: str, after: str, prompt_version_id: int) -> dict[str, object]:
    return {
        "before_text": before,
        "after_text": after,
        "source_mode": "user_confirmed",
        "prompt_version_id": None,
        "correction_contract_version": "personal-correction-v2",
        "source_kind": "manual_prepared",
        "review_id": str(uuid4()),
        "passage_id": str(uuid4()),
        "draft_revision": 3,
        "prepared_id": str(uuid4()),
        "prepared_generation": 2,
        "confirmation_id": str(uuid4()),
    }


def test_manual_candidates_require_schema_not_prompt_and_bound_code_points(
    initialized_settings, monkeypatch,
):
    from local_text.prompt_store import SeedStateError

    def unavailable(*_args):
        raise SeedStateError("No active prompt")

    monkeypatch.setattr("local_text.app.PromptStore.active", unavailable)
    client = TestClient(create_app(initialized_settings))
    request = candidate_request("𐐀" * 100_000, "𐐀" * 100_000, 1)
    response = client.post("/api/personal-corrections/candidates", json=request)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    result = response.json()
    assert result["candidates"] == []
    for field in ("review_id", "passage_id", "draft_revision", "prepared_id",
                  "prepared_generation", "confirmation_id", "source_kind"):
        assert result[field] == request[field]
    assert "before_text" not in result and "after_text" not in result
    assert "selection_start" not in result and "selection_end" not in result
    assert result["expected_authorization_generation"] == 0
    for field, value in [
        ("before_text", "𐐀" * 100_001), ("after_text", "bad\ud800"),
        ("draft_revision", 2**63), ("prepared_generation", 2**63),
    ]:
        rejected = client.post(
            "/api/personal-corrections/candidates",
            content=json.dumps({**request, field: value}),
            headers={"Content-Type": "application/json"},
        )
        assert rejected.status_code == 422
        assert "𐐀" not in rejected.text and "bad" not in rejected.text
    with sqlite3.connect(initialized_settings.database_path) as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM personal_correction_profiles"
        ).fetchone() == (0,)


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (
            "Carry amber parcel",
            "Carry one amber parcel",
            ("addition", "", "one", 6, 6, 6, 9),
        ),
        (
            "Carry spare amber parcel",
            "Carry amber parcel",
            ("removal", "spare", "", 6, 11, 6, 6),
        ),
        (
            "Carry umber parcel",
            "Carry amber parcel",
            ("replacement", "umber", "amber", 6, 11, 6, 11),
        ),
        (
            "Um send report",
            "send report",
            ("removal", "Um", "", 0, 2, 0, 0),
        ),
        (
            "send report",
            "Um send report",
            ("addition", "", "Um", 0, 0, 0, 2),
        ),
    ],
)
def test_candidate_endpoint_reuses_ordered_lexical_review_contract(
    initialized_settings: Settings,
    before: str,
    after: str,
    expected: tuple[object, ...],
) -> None:
    client = TestClient(create_app(initialized_settings))
    prompt_id = client.get("/api/config").json()["active_prompt_version_id"]

    response = client.post(
        "/api/personal-corrections/candidates",
        json=candidate_request(before, after, prompt_id),
    )

    assert response.status_code == 200
    candidate = response.json()["candidates"][0]
    assert (
        candidate["operation"],
        candidate["original_span"]["text"],
        candidate["prepared_span"]["text"],
        candidate["original_span"]["start"],
        candidate["original_span"]["end"],
        candidate["prepared_span"]["start"],
        candidate["prepared_span"]["end"],
    ) == expected
    assert candidate["queue_position"] == 1


def test_candidate_sentences_exclude_neighbors_without_truncating(
    initialized_settings: Settings,
) -> None:
    client = TestClient(create_app(initialized_settings))
    prompt_id = client.get("/api/config").json()["active_prompt_version_id"]
    long_word = "𐐀" * 501
    before = f"Neighbor before. Keep {long_word} teh. Neighbor after!"
    after = f"Neighbor before. Keep {long_word} the. Neighbor after!"

    response = client.post(
        "/api/personal-corrections/candidates",
        json=candidate_request(before, after, prompt_id),
    )

    assert response.status_code == 200
    result = response.json()
    assert result["observed_sentence"] == f"Keep {long_word} teh."
    assert result["intended_sentence"] == f"Keep {long_word} the."
    assert "Neighbor" not in result["observed_sentence"]
    assert len(result["observed_sentence"]) > 500


@pytest.mark.parametrize(
    ("before", "after", "expected_observed", "expected_intended"),
    [
        ("First. Remove me. Last.", "First. Last.", "Remove me.", ""),
        ("First. Last.", "First. Add me. Last.", "", "Add me."),
    ],
)
def test_candidate_whole_sentence_changes_do_not_prefill_neighbor(
    initialized_settings: Settings,
    before: str,
    after: str,
    expected_observed: str,
    expected_intended: str,
) -> None:
    client = TestClient(create_app(initialized_settings))
    prompt_id = client.get("/api/config").json()["active_prompt_version_id"]

    response = client.post(
        "/api/personal-corrections/candidates",
        json=candidate_request(before, after, prompt_id),
    )

    assert response.status_code == 200
    assert response.json()["observed_sentence"] == expected_observed
    assert response.json()["intended_sentence"] == expected_intended
    assert "Last." not in {
        response.json()["observed_sentence"],
        response.json()["intended_sentence"],
    }


def test_manual_candidate_does_not_depend_on_active_prompt(
    initialized_settings: Settings,
) -> None:
    client = TestClient(create_app(initialized_settings))
    original_prompt_id = client.get("/api/config").json()["active_prompt_version_id"]
    changed_prompt = client.post(
        "/api/prompts",
        json={
            "title": "Changed prompt",
            "system_text": "Changed synthetic instruction.",
            "activate": True,
        },
    ).json()

    response = client.post(
        "/api/personal-corrections/candidates",
        json=candidate_request("Send teh report", "Send the report", original_prompt_id),
    )

    assert changed_prompt["id"] != original_prompt_id
    assert response.status_code == 200
    assert response.json()["source_kind"] == "manual_prepared"


def test_candidate_failure_is_private_and_candidate_review_writes_nothing(
    initialized_settings: Settings,
) -> None:
    client = TestClient(create_app(initialized_settings))
    database_path = Path(initialized_settings.resolved_database_path)
    with sqlite3.connect(database_path) as connection:
        before = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in (
                "personal_correction_profiles",
                "personal_correction_entries",
                "personal_correction_aliases",
            )
        }

    invalid = candidate_request("Private teh text", "Private the text", 999_999)
    invalid["draft_revision"] = 2**63
    failed = client.post(
        "/api/personal-corrections/candidates",
        json=invalid,
    )

    assert failed.status_code == 422
    assert "Private" not in failed.text
    with sqlite3.connect(database_path) as connection:
        after = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in before
        }
    assert after == before


def test_browser_capture_contract_covers_binding_limits_staleness_and_no_save(
    initialized_settings: Settings,
) -> None:
    client = TestClient(create_app(initialized_settings))
    page = client.get("/").text
    script = client.get("/static/app.js").text

    assert 'id="original-text"' in page
    assert 'id="prepared-text"' in page and "readonly" in page
    assert 'id="open-missed-repair"' not in page
    assert 'id="review-personal-corrections"' in page
    assert '<section id="missed-repair-review"' in page
    assert 'id="missed-repair-dialog"' not in page
    review = page.split('id="missed-repair-review"', maxsplit=1)[1]
    assert review.index("Starting sentence") < review.index("Candidate mappings")
    assert review.index("Intended sentence") < review.index("Candidate mappings")
    assert review.index("Candidate mappings") < review.index("Applicability context")
    assert review.count("Remove from saved episode") == 2
    assert "Removed — will not be saved" in review
    assert 'id="missed-repair-context"' in page
    assert 'id="missed-repair-approval"' in page and "disabled" in page
    assert 'selected.checked = false' in script
    assert 'Array.from(field.value).length' in script
    assert 'length > 500' in script
    assert 'binding.preEdit' in script and 'binding.postEdit' in script
    assert 'binding.postRevision === draftRevision' in script
    assert 'missedRepairBinding = null;' in script
    assert 'fetch("/api/personal-corrections/candidates"' in script
    assert 'fetch("/api/personal-corrections/episodes"' in script
    assert "crypto.randomUUID()" in script
    assert 'binding.state = "saving"' in script
    assert 'binding.state = "saved"' in script
    assert "Retry Save selected" in script
    assert "Save selected" in page

    stale_reasons = (
        "Original changed",
        "cleanup was run again",
        "draft was cleared",
        "superseded by a new correction",
    )
    for reason in stale_reasons:
        assert reason in script


def test_browser_optional_review_uses_frozen_editor_text_and_preserves_prepared_on_failure(
    initialized_settings: Settings,
) -> None:
    script = TestClient(create_app(initialized_settings)).get("/static/app.js").text
    harness = r"""
const vm = require("vm");
const assert = require("node:assert/strict");
class Element {
  constructor() {
    this.value = ""; this.checked = true; this.disabled = false; this.hidden = false;
    this.open = false; this.dataset = {}; this.options = [{ textContent: "" }];
    this.children = []; this.listeners = {}; this.textContent = ""; this.attributes = {};
    this.style = { setProperty() {} };
    this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } };
    this.lastElementChild = { textContent: "" }; this.selectionStart = 0; this.selectionEnd = 0;
  }
  addEventListener(type, callback) { (this.listeners[type] ||= []).push(callback); }
  async dispatch(type, event = {}) {
    event.target ||= this; event.preventDefault ||= () => {};
    for (const callback of this.listeners[type] || []) await callback(event);
  }
  append(...children) { this.children.push(...children); }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] || (name === "aria-valuenow" ? "55" : null); }
  removeAttribute(name) { delete this.attributes[name]; }
  toggleAttribute() {}
  setPointerCapture() {}
  setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; }
  getBoundingClientRect() { return { top: 0, left: 0, height: 100, width: 100 }; }
  focus() { document.activeElement = this; }
  showModal() { this.open = true; }
  close() { this.open = false; }
  querySelector() { return new Element(); }
  querySelectorAll() { return []; }
  reportValidity() { return true; }
  reset() {}
}
const elements = {};
const document = {
  activeElement: null,
  querySelector(selector) { return elements[selector] ||= new Element(); },
  createElement() { return new Element(); },
  addEventListener() {},
};
const requests = [];
const timers = new Map();
let timerSequence = 0;
let cleanupFailure = false;
let candidateFailure = false;
let candidateStale = false;
const response = (body, ok = true, status = 200) => ({ ok, status, json: async () => body });
const fetch = async (url, options = {}) => {
  const body = options.body ? JSON.parse(options.body) : null;
  requests.push({ url, method: options.method || "GET", body });
  if (url === "/api/config") return response({
    preparation_default: "off", active_prompt_version_id: 7,
    cleanup_configuration: { status: "unavailable", routes: [], disclosure: {} },
  });
  if (url === "/api/outgoing-state") return response({ revision: requests.length });
  if (url === "/api/cleanup") {
    if (cleanupFailure) return response({ detail: {
      code: "cleanup_failure", message: "Preparation failed.", retry_action: "Retry.",
    } }, false, 503);
    return response({
      prepared_text: body.original_text, status: "unchanged", provider: "test", model: "test",
      correction_mode: body.correction_mode, lexical_repairs: [], attempts: [],
    });
  }
  if (url === "/api/personal-corrections/candidates") {
    if (candidateStale) return response({ detail: {
      code: "stale_personal_correction_result", message: "The result is stale.",
      retry_action: "Run correction again.",
    } }, false, 409);
    if (candidateFailure) return response({ detail: {
      code: "candidate_failure", message: "Candidate generation failed.", retry_action: "Retry.",
    } }, false, 503);
    const beforeReplacement = body.before_text.indexOf("umber");
    const afterReplacement = body.after_text.indexOf("amber");
    const beforeAddition = body.before_text.indexOf(". After");
    const afterAddition = body.after_text.indexOf("now");
    return response({
      ...body,
      application_instance_id: "00000000-0000-4000-8000-000000000002",
      expected_authorization_generation: 0,
      candidates: [
        { operation: "replacement",
          identity_key: ["umber", "amber"],
          original_span: { start: beforeReplacement, end: beforeReplacement + 5, text: "umber" },
          prepared_span: { start: afterReplacement, end: afterReplacement + 5, text: "amber" },
          context: "Carry amber parcel now.", queue_position: 1,
          inspection_reason: "Prepared replaces wording; verify meaning." },
        { operation: "addition",
          identity_key: ["", "now"],
          original_span: { start: beforeAddition, end: beforeAddition, text: "" },
          prepared_span: { start: afterAddition, end: afterAddition + 3, text: "now" },
          context: "Carry amber parcel now.", queue_position: 2,
          inspection_reason: "Prepared adds wording; verify meaning." },
      ],
      observed_sentence: "x".repeat(501), intended_sentence: "Carry amber parcel now.",
      applicability_context: null,
    });
  }
  throw new Error(`Unexpected request: ${url}`);
};
const window = {
  clearTimeout(id) { timers.delete(id); },
  setTimeout(callback, delay) {
    const id = ++timerSequence; timers.set(id, { callback, delay }); return id;
  },
  requestAnimationFrame(callback) { callback(); },
  addEventListener() {}, confirm() { return true; },
};
const navigator = { clipboard: { async writeText() {} } };
const crypto = { randomUUID() { return "00000000-0000-4000-8000-000000000001"; } };
const context = { document, window, navigator, fetch, crypto, AbortController, Promise, console };
async function settle() { await new Promise((resolve) => setImmediate(resolve)); }
async function confirmReview(text) {
  await elements["#correct-prepared"].dispatch("click");
  elements["#intended-prepared"].value = text;
  elements["#review-personal-corrections"].checked = true;
  await elements["#prepared-correction-form"].dispatch("submit"); await settle();
}
(async () => {
  vm.runInNewContext(require('node:fs').readFileSync(0, 'utf8'), context);
  await settle(); await settle();
  const original = elements["#original-text"];
  original.value = "Before. Carry umber parcel. After.";
  await original.dispatch("input", { isTrusted: true });
  elements["#draft-preparation-mode"].value = "conservative";
  await elements["#draft-preparation-mode"].dispatch("change"); await settle();
  const cleanupCount = () => requests.filter((item) => item.url === "/api/cleanup").length;
  assert.equal(cleanupCount(), 1);
  assert.equal(elements["#retry-cleanup"].hidden, true);
  await elements["#retry-cleanup"].dispatch("click"); await settle();
  assert.equal(cleanupCount(), 1, "successful preparation does not permit routine regeneration");
  await elements["#correct-prepared"].dispatch("click");
  elements["#intended-prepared"].value = "Unconfirmed editor wording";
  await elements["#retry-cleanup"].dispatch("click"); await settle();
  assert.equal(cleanupCount(), 1, "Retry must not discard an open manual correction");
  assert.equal(elements["#prepared-correction-form"].hidden, false);
  assert.equal(elements["#intended-prepared"].value, "Unconfirmed editor wording");
  assert.match(elements["#prepared-correction-state"].textContent, /Retry blocked/);
  await elements["#cancel-prepared-correction"].dispatch("click");
  await confirmReview("Before. Carry amber parcel now. After.");
  const candidateRequest = requests.filter((item) => item.url.endsWith("/candidates")).at(-1).body;
  const overLimit = elements["#missed-repair-review-state"].dataset.state;
  await elements["#retain-observed-sentence"].dispatch("click");
  const afterRemoval = elements["#missed-repair-review-state"].dataset.state;
  const selectedByDefault = elements["#missed-repair-candidate-list"].children
    .map((item) => item.children[0].checked);
  await elements["#select-original"].dispatch("click");
  await elements["#copy-outgoing"].dispatch("click");
  await elements["#retry-cleanup"].dispatch("click"); await settle();
  assert.equal(cleanupCount(), 1, "Retry must preserve confirmed Prepared and its review");
  assert.equal(elements["#prepared-text"].value, "Before. Carry amber parcel now. After.");
  assert.equal(elements["#missed-repair-review-state"].dataset.state, afterRemoval);
  original.value += " More.";
  await original.dispatch("input", { isTrusted: true });
  const stale = elements["#missed-repair-review-state"].dataset.state;

  await elements["#dismiss-missed-repair"].dispatch("click");
  original.value = "Before. Carry umber parcel. After.";
  await original.dispatch("input", { isTrusted: true });
  // Normal edits prepare via debounce. Only a failed preparation permits Retry.
  cleanupFailure = true;
  const pendingPreparation = [...timers.entries()].find(([, timer]) => timer.delay === 700);
  assert.ok(pendingPreparation, "Original edit must schedule normal preparation");
  timers.delete(pendingPreparation[0]);
  await pendingPreparation[1].callback(); await settle();
  assert.equal(cleanupCount(), 2);
  assert.equal(elements["#retry-cleanup"].hidden, false);
  cleanupFailure = false;
  await elements["#retry-cleanup"].dispatch("click"); await settle();
  assert.equal(cleanupCount(), 3);
  assert.equal(elements["#prepared-text"].value, original.value);
  assert.equal(elements["#retry-cleanup"].hidden, true);
  assert.equal(requests.filter((item) => item.url === "/api/cleanup").at(-1).body.correction_mode,
    "conservative");
  candidateFailure = true;
  await confirmReview("Before. Carry amber parcel now. After.");
  const failureState = elements["#missed-repair-review-state"].dataset.state;
  const preparedAfterFailure = elements["#prepared-text"].value;
  await elements["#dismiss-missed-repair"].dispatch("click");
  candidateFailure = false;
  candidateStale = true;
  await confirmReview("Before. Carry amber parcel later. After.");
  const promptChangeState = elements["#missed-repair-review-state"].dataset.state;
  const personalWrites = requests.filter((item) =>
    item.url.startsWith("/api/personal-corrections/")
    && item.url !== "/api/personal-corrections/candidates");
  process.stdout.write(JSON.stringify({
    candidateRequest,
    overLimit, afterRemoval, selectedByDefault, stale, failureState, preparedAfterFailure,
    promptChangeState,
    cleanupPromptVersionIds: requests
      .filter((item) => item.url === "/api/cleanup")
      .map((item) => item.body.prompt_version_id),
    personalWrites: personalWrites.length,
  }));
})().catch((error) => { process.stderr.write(error.stack); process.exit(1); });
"""
    result = subprocess.run(
        ["node", "-e", harness], input=script, check=True, capture_output=True, text=True
    )
    observed = json.loads(result.stdout)
    binding = observed["candidateRequest"]
    assert binding["source_kind"] == "manual_prepared"
    assert binding["correction_contract_version"] == "personal-correction-v2"
    for key in ("passage_id", "review_id", "prepared_id", "confirmation_id"):
        assert binding.pop(key) == "00000000-0000-4000-8000-000000000001"
    assert binding.pop("draft_revision") >= 1
    assert binding.pop("prepared_generation") >= 1
    binding.pop("source_kind")

    assert observed == {
        "candidateRequest": {
            "before_text": "Before. Carry umber parcel. After.",
            "after_text": "Before. Carry amber parcel now. After.",
            "source_mode": "user_confirmed",
            "prompt_version_id": None,
            "correction_contract_version": "personal-correction-v2",
        },
        "overLimit": "error",
        "afterRemoval": "ready",
        "selectedByDefault": [False, False],
        "stale": "stale",
        "failureState": "error",
        "preparedAfterFailure": "Before. Carry amber parcel now. After.",
        "promptChangeState": "stale",
        "cleanupPromptVersionIds": [7, 7, 7],
        "personalWrites": 0,
    }
