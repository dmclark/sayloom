import json
import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from local_text.app import create_app
from local_text.cleanup import missed_repair_sentences
from local_text.config import Settings


def candidate_request(before: str, after: str) -> dict[str, object]:
    return {
        "correction_contract_version": "personal-correction-v3",
        "binding": {
            "review_id": str(uuid4()),
            "passage_id": str(uuid4()),
            "original_revision": 0,
            "prepared_id": str(uuid4()),
            "prepared_generation": 2,
            "prepared_revision": 3,
            "base_kind": "original_seed",
        },
        "original_text": before,
        "starting_prepared_text": before,
        "current_prepared_text": after,
        "regions": [
            {
                "source_layer": "starting_prepared",
                "source_revision": 0,
                "source_range": {"start": 0, "end": len(before)},
                "current_range": {"start": 0, "end": len(after)},
            }
        ],
    }


def test_manual_candidates_require_schema_not_prompt_and_bound_code_points(
    initialized_settings,
    monkeypatch,
):
    from local_text.prompt_store import SeedStateError

    def unavailable(*_args):
        raise SeedStateError("No active prompt")

    monkeypatch.setattr("local_text.app.PromptStore.active", unavailable)
    client = TestClient(create_app(initialized_settings))
    request = candidate_request("𐐀" * 100_000, "𐐀" * 100_000)
    request["regions"] = []  # No local alignment is needed for this unchanged control.
    response = client.post("/api/personal-corrections/candidates", json=request)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    result = response.json()
    assert result["candidates"] == []
    assert result["binding"] == request["binding"]
    assert not {"original_text", "starting_prepared_text", "current_prepared_text"} & result.keys()
    assert result["expected_authorization_generation"] == 0
    for field, value in [
        ("original_text", "𐐀" * 100_001),
        ("current_prepared_text", "bad\ud800"),
        ("binding", {**request["binding"], "prepared_revision": 2**53}),
        ("binding", {**request["binding"], "prepared_generation": 2**53}),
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
        ("Carry amber parcel", "Carry one amber parcel", ("addition", "", "one", 6, 6, 6, 9)),
        ("Carry spare amber parcel", "Carry amber parcel", ("removal", "spare", "", 6, 11, 6, 6)),
        (
            "Carry umber parcel",
            "Carry amber parcel",
            ("replacement", "umber", "amber", 6, 11, 6, 11),
        ),
        ("Um send report", "send report", ("removal", "Um", "", 0, 2, 0, 0)),
        ("send report", "Um send report", ("addition", "", "Um", 0, 0, 0, 2)),
    ],
)
def test_candidate_endpoint_reuses_ordered_lexical_review_contract(
    initialized_settings: Settings,
    before: str,
    after: str,
    expected: tuple[object, ...],
) -> None:
    client = TestClient(create_app(initialized_settings))
    response = client.post(
        "/api/personal-corrections/candidates",
        json=candidate_request(before, after),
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


def test_sentence_helper_excludes_neighbors_without_truncating() -> None:
    long_word = "𐐀" * 501
    before = f"Neighbor before. Keep {long_word} teh. Neighbor after!"
    after = f"Neighbor before. Keep {long_word} the. Neighbor after!"
    observed, intended = missed_repair_sentences(before, after)
    assert observed == f"Keep {long_word} teh."
    assert intended == f"Keep {long_word} the."
    assert "Neighbor" not in observed
    assert len(observed) > 500


@pytest.mark.parametrize(
    ("before", "after", "expected_observed", "expected_intended"),
    [
        ("First. Remove me. Last.", "First. Last.", "Remove me.", ""),
        ("First. Last.", "First. Add me. Last.", "", "Add me."),
    ],
)
def test_sentence_helper_whole_sentence_changes_do_not_prefill_neighbor(
    before: str,
    after: str,
    expected_observed: str,
    expected_intended: str,
) -> None:
    observed, intended = missed_repair_sentences(before, after)
    assert observed == expected_observed
    assert intended == expected_intended
    assert "Last." not in {observed, intended}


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
        json=candidate_request("Send teh report", "Send the report"),
    )
    assert changed_prompt["id"] != original_prompt_id
    assert response.status_code == 200
    assert response.json()["binding"]["base_kind"] == "original_seed"
    assert "prompt_version_id" not in response.json()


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
    invalid = candidate_request("Private teh text", "Private the text")
    invalid["binding"]["prepared_revision"] = 2**53
    failed = client.post("/api/personal-corrections/candidates", json=invalid)
    assert failed.status_code == 422
    assert "Private" not in failed.text
    with sqlite3.connect(database_path) as connection:
        after = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in before
        }
    assert after == before


# The retired v2 confirmation/optional-review browser assertions are covered by
# tests/browser/prepared_editing.py through the directly editable v3 workflow.
