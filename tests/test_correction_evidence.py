"""Synthetic intended-text mechanics, not speech/effectiveness benchmarks."""

import copy
from uuid import uuid4

import pytest
from pydantic import ValidationError

from local_text.correction_alignment import (
    ComparisonBudget,
    ComparisonLimit,
    comparison_work,
    correction_alignment,
)
from local_text.correction_evidence import (
    CorrectionEvidence,
    CorrectionOccurrence,
    derive_evidence,
    validate_occurrence_mapping,
)
from local_text.personal_corrections import (
    ApprovalSpan,
    CandidateExpansion,
    ReviewedMapping,
    reviewed_candidates,
)


def span(start, end):
    return {"start": start, "end": end}


def evidence(before="🧭 send parcel; umber", after="🧭 send blue parcel; amber"):
    return {
        "binding": {
            "review_id": str(uuid4()),
            "passage_id": str(uuid4()),
            "prepared_id": str(uuid4()),
            "original_revision": 3,
            "prepared_generation": 2,
            "prepared_revision": 1,
            "base_kind": "original_seed",
        },
        "original_text": before,
        "starting_prepared_text": before,
        "current_prepared_text": after,
        "regions": [
            {
                "source_layer": "starting_prepared",
                "source_revision": 0,
                "source_range": span(0, len(before)),
                "current_range": span(0, len(after)),
                "splices": [
                    {"source_range": span(7, 7), "current_range": span(7, 12)},
                    {"source_range": span(15, 20), "current_range": span(20, 25)},
                ],
            }
        ],
        "occurrences": [
            {
                "occurrence_id": str(uuid4()),
                "source_layer": "starting_prepared",
                "source_revision": 0,
                "source_range": span(2, 7),
                "current_range": span(2, 12),
                "provenance": "manual",
                "intent": "recognition",
            },
            {
                "occurrence_id": str(uuid4()),
                "source_layer": "starting_prepared",
                "source_revision": 0,
                "source_range": span(15, 20),
                "current_range": span(20, 25),
                "provenance": "manual",
                "intent": "recognition",
            },
        ],
    }


def derive(payload):
    return derive_evidence(CorrectionEvidence.model_validate(payload))


def test_exact_independent_locations_and_codepoints_not_utf16():
    payload = evidence()
    result = derive(payload)
    assert result["comparison_status"] == "complete"
    addition, replacement = result["candidates"]
    assert addition["mapping"]["reusable_before_text"] == "send "
    assert addition["mapping"]["reusable_intended_text"] == "send blue "
    assert addition["expanded_source_range"] == span(2, 7)
    assert addition["expanded_current_range"] == span(2, 12)
    assert replacement["expanded_source_range"] == span(15, 20)
    assert replacement["expanded_current_range"] == span(20, 25)
    assert [r["occurrences"][0]["occurrence_id"] for r in result["candidates"]] == [
        o["occurrence_id"] for o in payload["occurrences"]
    ]
    assert all(r["saveable"] for r in result["candidates"])
    # Both lexical passes (3×4 each), then both phrase passes (1×2 and 1×1).
    with comparison_work() as budget:
        derive(payload)
        assert budget.cells == 30


@pytest.mark.parametrize("tokens,accepted", [(256, True), (257, False)])
def test_token_and_pass_cell_boundary(tokens, accepted):
    text = " ".join(f"w{i}" for i in range(tokens))
    with comparison_work() as budget:
        if accepted:
            assert correction_alignment(text, text)[2] == ()
            assert budget.cells == 131_072  # two full 65,536-cell passes
        else:
            with pytest.raises(ComparisonLimit):
                correction_alignment(text, text)
            assert budget.cells == 0


@pytest.mark.parametrize("size,accepted", [(2048, True), (2049, False)])
def test_codepoint_boundary_guards_before_tokenization(size, accepted, monkeypatch):
    if accepted:
        with comparison_work() as budget:
            correction_alignment("𐐀" * size, "amber")
            assert budget.cells == 2
    else:

        def forbidden(*args):
            raise AssertionError("over-limit region must not even tokenize")

        monkeypatch.setattr("local_text.correction_alignment._lexical_tokens", forbidden)
        with pytest.raises(ComparisonLimit):
            correction_alignment("𐐀" * size, "amber")


def test_aggregate_boundary_counts_reverse_and_stops_before_excess_work():
    text = "a " * 256
    with comparison_work() as budget:
        for _ in range(16):
            correction_alignment(text, text)
        assert budget.cells == 2_097_152
        with pytest.raises(ComparisonLimit):
            correction_alignment("amber", "umber")
        assert budget.cells == 2_097_152
    # The forward pass can fit while the reverse pass cannot; no false success.
    with comparison_work() as budget:
        budget.cells = 2_097_151
        with pytest.raises(ComparisonLimit):
            correction_alignment("amber", "umber")
        assert budget.cells == 2_097_152
    # Requests are independent, not a process-global monotonically used budget.
    with comparison_work() as budget:
        correction_alignment("amber", "umber")
        assert budget.cells == 2
    over_pass = ComparisonBudget()
    with pytest.raises(ComparisonLimit):
        over_pass.claim(256, 257)
    assert over_pass.cells == 0


def test_phrase_validation_uses_the_same_request_budget():
    payload = evidence()
    with comparison_work() as budget:
        budget.cells = 2_097_152 - 27  # alignment fits, both phrase validations do not
        result = derive(payload)
        assert result["comparison_status"] == "limit"
        assert result["candidates"] == []
        assert any(f["reason"] == "comparison_limit" for f in result["unreviewed_regions"])
        assert budget.cells <= 2_097_152


@pytest.mark.parametrize("mutation", ["source_revision", "utf16", "gap", "suffix", "order", "zero"])
def test_malformed_evidence_never_authorizes_or_relocates(mutation):
    payload = evidence()
    region = payload["regions"][0]
    if mutation == "source_revision":
        region["source_revision"] = 1
    elif mutation == "utf16":
        payload["occurrences"][0]["source_range"] = span(3, 8)
    elif mutation == "gap":
        region["splices"][0]["source_range"] = span(6, 6)
    elif mutation == "suffix":
        region["splices"].pop()
    elif mutation == "order":
        region["splices"].reverse()
    else:
        region["splices"].insert(1, copy.deepcopy(region["splices"][0]))
    result = derive(payload)
    assert result["comparison_status"] == "ambiguous"
    assert not any(row["saveable"] for row in result["candidates"])
    assert all(f["reason"] == "ambiguous_location" for f in result["unreviewed_regions"])


@pytest.mark.parametrize("intent", ["style_only", "unresolved"])
def test_intent_is_not_mechanical_authority_and_style_is_excluded(intent):
    payload = evidence()
    payload["occurrences"][0]["intent"] = intent
    result = derive(payload)
    addition, replacement = result["candidates"]
    assert addition["saveable"] is False
    assert replacement["saveable"] is True
    mapping = ReviewedMapping.model_construct(
        operation="replacement",
        reusable_before_text="parcel",
        reusable_intended_text="blue parcel",
        before_change_span=ApprovalSpan(**span(0, 6)),
        after_change_span=ApprovalSpan(**span(0, 11)),
    )
    with pytest.raises(ValidationError):
        validate_occurrence_mapping(
            mapping, CorrectionOccurrence.model_validate(payload["occurrences"][0])
        )


def test_repeated_second_occurrence_stays_at_declared_location():
    before, after = "🧭 umber and umber", "🧭 umber and amber"
    payload = evidence(before, after)
    payload["regions"][0].update(
        source_range=span(12, 17),
        current_range=span(12, 17),
        splices=[{"source_range": span(12, 17), "current_range": span(12, 17)}],
    )
    payload["occurrences"] = [
        {**payload["occurrences"][0], "source_range": span(12, 17), "current_range": span(12, 17)}
    ]
    (row,) = derive(payload)["candidates"]
    assert row["saveable"] is True
    assert row["expanded_source_range"] == span(12, 17)
    payload["regions"][0]["source_range"] = span(2, 7)
    payload["regions"][0]["splices"][0]["source_range"] = span(2, 7)
    payload["occurrences"][0]["source_range"] = span(2, 7)
    assert derive(payload)["comparison_status"] == "ambiguous"


def test_accepted_source_is_bounded_exact_and_checked_not_an_action_claim():
    payload = evidence("other", "🧭 send blue ")
    # Later accepted history is bounded evidence, not the supplied starting layer.
    payload["binding"]["prepared_revision"] = 2
    payload["regions"] = [
        {
            "source_layer": "accepted_source",
            "source_revision": 1,
            "source_range": span(2, 7),
            "current_range": span(2, 12),
            "splices": [{"source_range": span(7, 7), "current_range": span(7, 12)}],
        }
    ]
    payload["occurrences"] = [
        {
            **payload["occurrences"][0],
            "source_layer": "accepted_source",
            "source_revision": 1,
            "provenance": "accepted_suggestion",
            "accepted_source_text": "send ",
            "finding_id": str(uuid4()),
            "alternative_id": str(uuid4()),
        }
    ]
    (row,) = derive(payload)["candidates"]
    assert row["saveable"] is True
    assert row["expanded_source_range"] == span(2, 7)
    assert row["expanded_current_range"] == span(2, 12)
    payload["occurrences"][0]["accepted_source_text"] = "sent "
    assert derive(payload)["comparison_status"] == "ambiguous"


@pytest.mark.parametrize("field", ["regions", "occurrences", "splices", "requested_phrase_ranges"])
def test_evidence_lists_allow_64_and_reject_65_before_derivation(field):
    payload = evidence()
    if field == "splices":
        target = payload["regions"][0]
    else:
        target = payload
    if field == "requested_phrase_ranges":
        target[field] = [
            {"region_position": 1, "queue_position": i + 1, "source_range": span(2, 7)}
            for i in range(64)
        ]
    else:
        target[field] = [copy.deepcopy(target[field][0]) for _ in range(64)]
        if field == "occurrences":
            for o in target[field]:
                o["occurrence_id"] = str(uuid4())
        if field == "regions":
            for region in target[field]:
                region["splices"] = []
    CorrectionEvidence.model_validate(payload)
    target[field].append(copy.deepcopy(target[field][0]))
    with pytest.raises(ValidationError):
        CorrectionEvidence.model_validate(payload)


def test_individually_valid_regions_exhaust_aggregate_without_losing_earlier_repairs():
    before_region = " ".join(f"w{i}" for i in range(256)) + "."
    after_region = before_region.replace("w127", "amber")
    before, after = " ".join([before_region] * 17), " ".join([after_region] * 17)
    payload = evidence(before, after)
    payload["regions"] = []
    payload["occurrences"] = []
    for i in range(17):
        s, c = i * (len(before_region) + 1), i * (len(after_region) + 1)
        changed = before_region.index("w127")
        payload["regions"].append(
            {
                "source_layer": "starting_prepared",
                "source_revision": 0,
                "source_range": span(s, s + len(before_region)),
                "current_range": span(c, c + len(after_region)),
                "splices": [
                    {
                        "source_range": span(s + changed, s + changed + 4),
                        "current_range": span(c + changed, c + changed + 5),
                    }
                ],
            }
        )
    result = derive(payload)
    assert result["comparison_status"] == "partial"
    assert len([r for r in result["candidates"] if r["saveable"]]) == 15
    assert result["unreviewed_regions"] == [
        {"region_position": 16, "reason": "comparison_limit"},
        {"region_position": 17, "reason": "comparison_limit"},
    ]


def test_unchanged_is_real_complete_empty_not_a_limit_fallback():
    payload = evidence("amber parcel", "amber parcel")
    payload["regions"][0]["splices"] = []
    payload["occurrences"] = []
    assert derive(payload) == {
        "comparison_status": "complete",
        "candidates": [],
        "unreviewed_regions": [],
    }
    payload["regions"] = []
    payload["current_prepared_text"] = "umber parcel"
    assert derive(payload)["comparison_status"] == "ambiguous"


@pytest.mark.parametrize("before,after", [("go go", "go"), ("a b", "b a")])
def test_repeated_or_moved_alignment_is_explicitly_ambiguous(before, after):
    payload = evidence(before, after)
    payload["regions"][0]["splices"] = []
    payload["occurrences"] = []
    result = derive(payload)
    assert result["comparison_status"] == "ambiguous"
    assert not any(r["saveable"] for r in result["candidates"])


def test_unselected_neighbor_and_zero_width_boundary_block_expansion():
    rows = reviewed_candidates(
        "red parcel",
        "blue parcel now",
        source="red parcel",
        source_offset=0,
        original_selection=True,
        expansions=[
            # This replacement's expanded anchor touches an unselected addition at its end.
            CandidateExpansion(queue_position=1, source_start=0, source_end=10),
        ],
    )
    assert rows[0]["saveable"] is False
    assert "another change" in rows[0]["explanation"]


def test_generated_and_manual_second_repeated_phrase_keep_separate_layers():
    payload = evidence("umber and umber", "amber and ochre")
    payload["binding"]["base_kind"] = "generated"
    payload["starting_prepared_text"] = "amber and umber"
    payload["regions"] = [
        {
            "source_layer": "original",
            "source_revision": 3,
            "source_range": span(0, 5),
            "current_range": span(0, 5),
        },
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(10, 15),
            "current_range": span(10, 15),
            "splices": [{"source_range": span(10, 15), "current_range": span(10, 15)}],
        },
    ]
    payload["occurrences"] = [
        {
            **payload["occurrences"][0],
            "source_layer": "original",
            "source_revision": 3,
            "provenance": "generated",
            "source_range": span(0, 5),
            "current_range": span(0, 5),
        },
        {**payload["occurrences"][1], "source_range": span(10, 15), "current_range": span(10, 15)},
    ]
    result = derive(payload)
    assert result["comparison_status"] == "complete"
    generated, manual = result["candidates"]
    assert generated["mapping"]["reusable_intended_text"] == "amber"
    assert generated["occurrences"][0]["source_layer"] == "original"
    assert manual["mapping"]["reusable_intended_text"] == "ochre"
    assert manual["occurrences"][0]["source_layer"] == "starting_prepared"
    # A generated intermediate cannot independently authorize its edited descendant.
    payload["current_prepared_text"] = "green and ochre"
    result = derive(payload)
    assert result["comparison_status"] == "partial"
    assert [
        r["mapping"]["reusable_intended_text"] for r in result["candidates"] if r["saveable"]
    ] == ["ochre"]


def test_generated_location_transforms_only_by_disjoint_manual_ranges():
    payload = evidence("send parcel; umber", "send blue parcel; amber")
    payload["binding"]["base_kind"] = "generated"
    payload["starting_prepared_text"] = "send parcel; amber"
    payload["regions"] = [
        {
            "source_layer": "original",
            "source_revision": 3,
            "source_range": span(13, 18),
            "current_range": span(18, 23),
        },
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(0, 12),
            "current_range": span(0, 17),
            "splices": [{"source_range": span(5, 5), "current_range": span(5, 10)}],
        },
    ]
    payload["occurrences"] = []
    result = derive(payload)
    assert result["comparison_status"] == "complete"
    assert result["candidates"][0]["expanded_source_range"] == span(13, 18)
    assert result["candidates"][0]["expanded_current_range"] == span(18, 23)


def test_large_unlocated_paste_is_not_silently_partitioned_or_reported_unchanged():
    payload = evidence("a " * 50_000, "b " * 50_000)
    payload["regions"][0]["splices"] = []
    payload["occurrences"] = []
    result = derive(payload)
    assert result == {
        "comparison_status": "limit",
        "candidates": [],
        "unreviewed_regions": [{"region_position": 1, "reason": "comparison_limit"}],
    }
    payload["original_text"] += "x"
    with pytest.raises(ValidationError):
        CorrectionEvidence.model_validate(payload)


def test_unlocated_manual_partitions_cannot_bypass_whole_region_limit():
    before, after = "keep umber " * 220, "keep amber " * 220
    payload = evidence(before, after)
    payload["occurrences"] = []
    payload["regions"] = [
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(start, end),
            "current_range": span(start, end),
        }
        for start, end in ((0, 1210), (1210, 2420))
    ]
    result = derive(payload)
    assert result["comparison_status"] == "ambiguous"
    assert result["candidates"] == []
    assert result["unreviewed_regions"] == [
        {"region_position": position, "reason": "ambiguous_location"} for position in (1, 2)
    ]
    payload["regions"] = [
        {**payload["regions"][0], "source_range": span(0, 2420), "current_range": span(0, 2420)}
    ]
    assert derive(payload)["comparison_status"] == "limit"


@pytest.mark.parametrize("survivor_layer", ["starting_prepared", "original"])
@pytest.mark.parametrize("first_intended", ["green", "greener"])
def test_invalid_generated_overlap_preserves_disjoint_repair(survivor_layer, first_intended):
    payload = evidence("umber and umber", first_intended + " and ochre")
    payload["binding"]["base_kind"] = "generated"
    payload["starting_prepared_text"] = (
        "amber and ochre" if survivor_layer == "original" else "amber and umber"
    )
    current_start = len(first_intended) + 5
    occurrence = {
        **payload["occurrences"][1],
        "source_layer": survivor_layer,
        "source_revision": 3 if survivor_layer == "original" else 0,
        "source_range": span(10, 15),
        "current_range": span(current_start, current_start + 5),
        "provenance": "generated" if survivor_layer == "original" else "manual",
    }
    payload["occurrences"] = [occurrence]
    payload["regions"] = [
        {
            "source_layer": "original",
            "source_revision": 3,
            "source_range": span(0, 5),
            "current_range": span(0, len(first_intended)),
        },
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(0, 5),
            "current_range": span(0, len(first_intended)),
            "splices": [
                {"source_range": span(0, 5), "current_range": span(0, len(first_intended))}
            ],
        },
        {
            "source_layer": survivor_layer,
            "source_revision": occurrence["source_revision"],
            "source_range": span(10, 15),
            "current_range": occurrence["current_range"],
            "splices": (
                [{"source_range": span(10, 15), "current_range": occurrence["current_range"]}]
                if survivor_layer == "starting_prepared"
                else []
            ),
        },
    ]
    result = derive(payload)
    assert result["comparison_status"] == "partial"
    assert result["unreviewed_regions"] == [
        {"region_position": position, "reason": "ambiguous_location"} for position in (1, 2)
    ]
    (repair,) = result["candidates"]
    assert repair["saveable"] is True
    assert repair["mapping"]["reusable_before_text"] == "umber"
    assert repair["mapping"]["reusable_intended_text"] == "ochre"
    assert repair["expanded_source_range"] == span(10, 15)
    assert repair["expanded_current_range"] == span(current_start, current_start + 5)
    assert [{key: actual[key] for key in occurrence} for actual in repair["occurrences"]] == [
        occurrence
    ]
    if survivor_layer == "original":
        # A bad connected splice cannot establish the generated peer's base coordinates.
        payload["regions"][1]["splices"][0]["source_range"] = span(1, 5)
        result = derive(payload)
        assert result["comparison_status"] == "ambiguous"
        assert not any(row["saveable"] for row in result["candidates"])


@pytest.mark.parametrize(
    "revision,starting,source_start,valid",
    [(0, "amber", 0, False), (0, "umber", 50, False), (0, "umber", 0, True), (1, "amber", 0, True)],
)
def test_accepted_candidate_checks_known_revision_zero_source(
    revision, starting, source_start, valid
):
    payload = evidence(starting, "ochre")
    payload["binding"]["prepared_revision"] = 2
    accepted = {
        "source_layer": "accepted_source",
        "source_revision": revision,
        "source_range": span(source_start, source_start + 5),
        "current_range": span(0, 5),
    }
    occurrence = {
        **payload["occurrences"][0],
        **accepted,
        "provenance": "accepted_suggestion",
        "accepted_source_text": "umber",
        "finding_id": str(uuid4()),
        "alternative_id": str(uuid4()),
    }
    payload["occurrences"] = [occurrence]
    payload["regions"] = [
        {
            **accepted,
            "splices": [
                {
                    "source_range": accepted["source_range"],
                    "current_range": accepted["current_range"],
                }
            ],
        }
    ]
    result = derive(payload)
    if not valid:
        assert result["comparison_status"] == "ambiguous"
        assert result["candidates"] == []
        assert all(r["reason"] == "ambiguous_location" for r in result["unreviewed_regions"])
    else:
        assert result["comparison_status"] == "complete"
        (repair,) = result["candidates"]
        assert repair["saveable"] is True
        assert repair["mapping"]["reusable_before_text"] == "umber"
        assert repair["mapping"]["reusable_intended_text"] == "ochre"
        assert repair["expanded_source_range"] == accepted["source_range"]
        assert repair["expanded_current_range"] == span(0, 5)
        assert [{key: actual[key] for key in occurrence} for actual in repair["occurrences"]] == [
            occurrence
        ]


@pytest.mark.parametrize("accepted_revision", [0, 1])
@pytest.mark.parametrize("repair_layer", ["starting_prepared", "original"])
@pytest.mark.parametrize("projected", [False, True])
def test_accepted_change_and_disjoint_repair_require_known_starting_history(
    accepted_revision,
    repair_layer,
    projected,
):
    payload = evidence("send parcel; umber", "send blue parcel; amber")
    payload["binding"]["prepared_revision"] = 2
    accepted = {
        "source_layer": "accepted_source",
        "source_revision": accepted_revision,
        "source_range": span(0, 5),
        "current_range": span(0, 10),
    }
    payload["regions"] = [
        {**accepted, "splices": [{"source_range": span(5, 5), "current_range": span(5, 10)}]},
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(13, 18),
            "current_range": span(18, 23),
            "splices": [{"source_range": span(13, 18), "current_range": span(18, 23)}],
        },
    ]
    if projected:
        payload["regions"][0]["starting_range"] = span(0, 5)
    if repair_layer == "original":
        payload["binding"]["base_kind"] = "generated"
        payload["starting_prepared_text"] = "send parcel; amber"
        payload["regions"][1].update(source_layer="original", source_revision=3)
    occurrence = {
        **payload["occurrences"][0],
        **accepted,
        "provenance": "accepted_suggestion",
        "accepted_source_text": "send ",
        "finding_id": str(uuid4()),
        "alternative_id": str(uuid4()),
    }
    payload["occurrences"] = [occurrence]
    result = derive(payload)
    addition = result["candidates"][0]
    assert addition["saveable"] is True
    assert addition["occurrences"][0]["occurrence_id"] == occurrence["occurrence_id"]
    if accepted_revision and not projected:
        assert result["comparison_status"] == "partial"
        assert result["unreviewed_regions"] == [
            {"region_position": 2, "reason": "ambiguous_location"}
        ]
    else:
        assert result["comparison_status"] == "complete"
        repair = result["candidates"][1]
        assert repair["saveable"] is True
        assert repair["mapping"]["reusable_before_text"] == "umber"
        assert repair["mapping"]["reusable_intended_text"] == "amber"
        assert repair["expanded_source_range"] == span(13, 18)
        assert repair["expanded_current_range"] == span(18, 23)
    # An unchecked accepted splice must not become a gap exemption for its peer.
    payload["regions"][0]["splices"][0]["source_range"] = span(4, 5)
    result = derive(payload)
    assert result["comparison_status"] == "ambiguous"
    assert not any(row["saveable"] for row in result["candidates"])


@pytest.mark.parametrize("projection", [span(0, 5), span(14, 20), span(100, 105)])
def test_accepted_projection_cannot_relocate_to_equal_words_or_exempt_unchecked_text(projection):
    payload = evidence("umber parcel; umber", "umber parcel; amber")
    payload["binding"]["prepared_revision"] = 2
    accepted = {
        "source_layer": "accepted_source",
        "source_revision": 1,
        "source_range": span(14, 19),
        "current_range": span(14, 19),
    }
    payload["regions"] = [
        {
            **accepted,
            "starting_range": projection,
            "splices": [{"source_range": span(14, 19), "current_range": span(14, 19)}],
        }
    ]
    payload["occurrences"] = [
        {
            **payload["occurrences"][0],
            **accepted,
            "provenance": "accepted_suggestion",
            "accepted_source_text": "umber",
            "finding_id": str(uuid4()),
            "alternative_id": str(uuid4()),
        }
    ]
    result = derive(payload)
    assert result["comparison_status"] == "ambiguous"
    assert not any(row["saveable"] for row in result["candidates"])


@pytest.mark.parametrize("field", ["original_revision", "prepared_generation", "prepared_revision"])
def test_json_safe_counter_boundaries(field):
    payload = evidence()
    payload["binding"][field] = 2**53 - 1
    CorrectionEvidence.model_validate(payload)
    for bad in (2**53, True, -1):
        payload["binding"][field] = bad
        with pytest.raises(ValidationError):
            CorrectionEvidence.model_validate(payload)


def test_original_save_location_checked_without_fabricating_prepared_history():
    mapping = ReviewedMapping.model_validate(
        {
            "operation": "replacement",
            "reusable_before_text": "umber",
            "reusable_intended_text": "amber",
            "before_change_span": span(0, 5),
            "after_change_span": span(0, 5),
        }
    )
    occurrence = CorrectionOccurrence.model_validate(
        {
            "occurrence_id": str(uuid4()),
            "source_layer": "original",
            "source_revision": 3,
            "source_range": span(2, 7),
            "current_range": span(2, 7),
            "provenance": "generated",
            "intent": "recognition",
        }
    )
    assert validate_occurrence_mapping(mapping, occurrence, original_text="🧭 umber") == mapping
    with pytest.raises(ValueError):
        validate_occurrence_mapping(mapping, occurrence, original_text="🧭 other umber")
    historical = occurrence.model_copy(
        update={"source_layer": "starting_prepared", "provenance": "manual"}
    )
    assert validate_occurrence_mapping(mapping, historical) == mapping
    for intent in ("style_only", "unresolved"):
        with pytest.raises(ValueError):
            validate_occurrence_mapping(mapping, historical.model_copy(update={"intent": intent}))


@pytest.mark.parametrize(
    "prefix,before_phrase,after_phrase",
    [
        ("send", "send ", "send blue "),
        ("s" * 199, "parcel", "blue parcel"),
    ],
)
def test_preceding_first_with_valid_following_fallback(prefix, before_phrase, after_phrase):
    before, after = prefix + " parcel", prefix + " blue parcel"
    (row,) = reviewed_candidates(
        before, after, source=before, source_offset=0, original_selection=True, expansions=[]
    )
    assert row["mapping"]["reusable_before_text"] == before_phrase
    assert row["mapping"]["reusable_intended_text"] == after_phrase
    assert row["saveable"] is True


def test_total_composed_splice_limit_is_not_reset_for_each_region():
    payload = evidence()
    region = payload["regions"][0]
    region["splices"] = [region["splices"][0]] * 32
    payload["regions"] = [copy.deepcopy(region), copy.deepcopy(region)]
    CorrectionEvidence.model_validate(payload)
    payload["regions"][1]["splices"].append(copy.deepcopy(region["splices"][0]))
    with pytest.raises(ValidationError):
        CorrectionEvidence.model_validate(payload)


def test_expanded_phrase_cannot_touch_an_unselected_neighboring_region_insertion():
    payload = evidence("red parcel box", "blue parcel now box")
    payload["occurrences"] = []
    payload["regions"] = [
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(0, 10),
            "current_range": span(0, 11),
            "splices": [{"source_range": span(0, 3), "current_range": span(0, 4)}],
        },
        {
            "source_layer": "starting_prepared",
            "source_revision": 0,
            "source_range": span(10, 14),
            "current_range": span(11, 19),
            "splices": [{"source_range": span(10, 10), "current_range": span(11, 15)}],
        },
    ]
    payload["requested_phrase_ranges"] = [
        {"region_position": 1, "queue_position": 1, "source_range": span(0, 10)}
    ]
    result = derive(payload)
    replacement, addition = result["candidates"]
    assert replacement["saveable"] is False
    assert replacement["reason"] == "ambiguous_location"
    assert addition["saveable"] is True
