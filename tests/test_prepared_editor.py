"""Synthetic recovery/preservation controls for the browser's volatile evidence boundary."""

import json
import subprocess
from pathlib import Path

import pytest

from local_text.correction_evidence import CorrectionEvidence, derive_evidence

ROOT = Path(__file__).resolve().parents[1]


def editor_results(script):
    result = subprocess.run(
        [
            "node",
            "-e",
            "const {PreparedEditor}=require('./src/local_text/static/prepared-editor.js');"
            "const binding={review_id:crypto.randomUUID(),passage_id:crypto.randomUUID(),"
            "prepared_id:crypto.randomUUID(),original_revision:2,prepared_generation:1,"
            "prepared_revision:0,base_kind:'original_seed'};" + script,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def derive(result):
    payload = dict(result["payload"])
    payload.pop("correction_contract_version")
    return derive_evidence(CorrectionEvidence.model_validate(payload))


def test_second_repeated_occurrence_and_undo_redo_do_not_relocate():
    result = editor_results(
        "const m=new PreparedEditor('🧭 umber parcel; umber parcel',binding);"
        "m.edit(16,21,'amber'); const changed=m.evidence();"
        "m.history(false); const undone=m.evidence();"
        "m.history(true); console.log(JSON.stringify({changed,undone,redone:m.evidence()}));"
    )
    rows = derive(result["changed"])["candidates"]
    assert len(rows) == 1
    assert rows[0]["mapping"]["reusable_before_text"] == "umber"
    assert rows[0]["expanded_source_range"] == {"start": 16, "end": 21}
    assert derive(result["undone"])["candidates"] == []
    redone = derive(result["redone"])["candidates"]
    assert redone[0]["expanded_current_range"] == {"start": 16, "end": 21}
    assert result["redone"]["payload"]["binding"]["prepared_revision"] == 3


def test_connected_typing_composes_net_edits_and_disjoint_changes_remain_independent():
    result = editor_results(
        "const m=new PreparedEditor('send umber parcel on fries day',binding);"
        "m.edit(5,10,'a');m.edit(6,6,'mber');m.edit(21,30,'Friday');"
        "console.log(JSON.stringify(m.evidence()));"
    )
    rows = derive(result)["candidates"]
    assert [
        (r["mapping"]["reusable_before_text"], r["mapping"]["reusable_intended_text"]) for r in rows
    ] == [("umber", "amber"), ("fries day", "Friday")]


def test_accepted_source_replacement_addition_and_removal_reconstruct_exact_phrase():
    results = editor_results(
        "const results=[];"
        "for(const [text,start,end,value] of [['send umber parcel',5,10,'amber'],"
        "['send parcel',5,5,'the '],['send the parcel',5,9,'']]){"
        "const m=new PreparedEditor(text,binding);"
        "m.edit(start,end,value,{accepted:{finding_id:crypto.randomUUID(),"
        "alternative_id:crypto.randomUUID()}});results.push(m.evidence());}"
        "console.log(JSON.stringify(results));"
    )
    for result, operation in zip(results, ("replacement", "addition", "removal"), strict=True):
        rows = derive(result)["candidates"]
        assert len(rows) == 1
        assert rows[0]["saveable"]
        assert rows[0]["mapping"]["operation"] == operation
        assert rows[0]["occurrences"][0]["source_layer"] == "accepted_source"
        assert rows[0]["occurrences"][0]["provenance"] == "accepted_suggestion"


def test_composition_is_one_history_transaction_and_redo_never_restores_ancestry():
    result = editor_results(
        "const m=new PreparedEditor('send umber parcel',binding);"
        "m.composition=[];m.edit(5,10,'a');m.edit(6,6,'mber');"
        "m.undo.push(m.composition);m.composition=null;const text=m.text;"
        "m.history(false);const undone=m.text;m.history(true);"
        "console.log(JSON.stringify({text,undone,redone:m.text,evidence:m.evidence()}));"
    )
    assert result["text"] == result["redone"] == "send amber parcel"
    assert result["undone"] == "send umber parcel"
    assert derive(result["evidence"])["candidates"][0]["saveable"]


def test_empty_and_whitespace_edits_are_exact_and_capacity_loss_never_loses_text():
    result = editor_results(
        "const m=new PreparedEditor('keep words',binding);m.edit(0,10,'');"
        "const empty=m.text;m.edit(0,0,'  \\n');const whitespace=m.text;"
        "for(let i=0;i<256;i++)m.edit(0,0,'x');"
        "console.log(JSON.stringify({empty,whitespace,text:m.text,evidence:m.evidence()}));"
    )
    assert result["empty"] == ""
    assert result["whitespace"] == "  \n"
    assert result["text"] == "x" * 256 + "  \n"
    assert result["evidence"]["changes"][0]["retired"]


def test_history_capacity_loss_preserves_a_disjoint_correction():
    result = editor_results(
        "const m=new PreparedEditor('umber parcel on fries day',binding);"
        "m.edit(0,5,'amber');m.edit(16,25,'Friday');"
        "for(let i=0;i<256;i++)m.edit(0,5,i%2?'amber':'ochre');"
        "console.log(JSON.stringify(m.evidence()));"
    )
    assert result["changes"][0]["retired"]
    assert not result["changes"][1]["retired"]
    rows = derive(result)["candidates"]
    assert rows[1]["saveable"]
    assert rows[1]["mapping"]["reusable_before_text"] == "fries day"


def test_retired_region_cannot_revive_by_return_to_base_or_history():
    result = editor_results(
        "const m=new PreparedEditor('umber parcel on fries day',binding);"
        "for(let i=0;i<257;i++)m.edit(0,5,i%2?'ochre':'amber');"
        "m.edit(0,5,'umber');m.edit(0,5,'amber');m.history(false);m.history(true);"
        "m.edit(16,25,'Friday');console.log(JSON.stringify(m.evidence()));"
    )
    assert result["changes"][0]["retired"]
    assert not result["changes"][1]["retired"]
    assert derive(result)["candidates"][-1]["mapping"]["reusable_intended_text"] == "Friday"


def test_manual_edit_of_accepted_phrase_stays_mixed_after_later_edits():
    result = editor_results(
        "const m=new PreparedEditor('send umber parcel',binding);"
        "m.edit(5,10,'amber',{accepted:{finding_id:crypto.randomUUID(),"
        "alternative_id:crypto.randomUUID()}});"
        "m.edit(5,10,'ochre');m.edit(5,10,'azure');"
        "console.log(JSON.stringify(m.evidence()));"
    )
    assert result["changes"][0]["provenance"] == "mixed"
    assert result["payload"]["occurrences"] == []
    assert derive(result)["candidates"][0]["mapping"]["reusable_intended_text"] == "azure"


@pytest.mark.parametrize("manual", ["ochre", "burnt sienna"])
def test_generated_and_later_manual_and_accepted_occurrences_keep_distinct_layers(manual):
    result = editor_results(
        "const m=new PreparedEditor('umber parcel; umber parcel on fries day',"
        "{...binding,base_kind:'generated'},'amber parcel; umber parcel on fries day',"
        "[{source_range:{start:0,end:5},current_range:{start:0,end:5}}]);"
        f"const manual={json.dumps(manual)};m.edit(14,19,manual);"
        "const shift=manual.length-5;m.edit(30+shift,39+shift,'Friday',{accepted:{"
        "finding_id:crypto.randomUUID(),alternative_id:crypto.randomUUID()}});"
        "console.log(JSON.stringify(m.evidence()));"
    )
    rows = derive(result)["candidates"]
    assert [(c["source_layer"], c["provenance"]) for c in result["changes"]] == [
        ("original", "generated"),
        ("starting_prepared", "manual"),
        ("accepted_source", "accepted_suggestion"),
    ]
    assert [
        (r["mapping"]["reusable_before_text"], r["mapping"]["reusable_intended_text"]) for r in rows
    ] == [("umber", "amber"), ("umber", manual), ("fries day", "Friday")]
    assert rows[-1]["occurrences"][0]["source_revision"] == 1
    assert result["payload"]["regions"][-1]["starting_range"] == {"start": 30, "end": 39}


def test_combined_generated_and_manual_capacity_preserves_independent_regions():
    result = editor_results(
        "const original=Array.from({length:65},()=> 'umber parcel').join('; ');"
        "const starting=original.replaceAll('umber','amber');"
        "const generated=Array.from({length:64},(_,i)=>({source_range:{start:i*14,end:i*14+5},"
        "current_range:{start:i*14,end:i*14+5}}));"
        "const m=new PreparedEditor(original,{...binding,base_kind:'generated'},"
        "starting,generated);"
        "m.edit(64*14,64*14+5,'ochre');console.log(JSON.stringify(m.evidence()));"
    )
    assert len(result["changes"]) == 64
    assert any(c.get("retired") for c in result["changes"])
    assert derive(result)["candidates"]


@pytest.mark.parametrize("manual", ["ochre", "burnt sienna"])
def test_editing_generated_wording_preserves_independent_generated_repair(manual):
    result = editor_results(
        "const m=new PreparedEditor('umber parcel on fries day',"
        "{...binding,base_kind:'generated'},'amber parcel on Friday',"
        "[{source_range:{start:0,end:5},current_range:{start:0,end:5}},"
        "{source_range:{start:16,end:25},current_range:{start:16,end:22}}]);"
        f"m.edit(0,5,{json.dumps(manual)});console.log(JSON.stringify(m.evidence()));"
    )
    reviewed = derive(result)
    assert reviewed["comparison_status"] == "complete"
    assert [
        (r["mapping"]["reusable_before_text"], r["mapping"]["reusable_intended_text"])
        for r in reviewed["candidates"]
    ] == [("amber", manual), ("fries day", "Friday")]
    assert [c["provenance"] for c in result["changes"]] == ["mixed", "generated"]
    # A boundary is only frozen comparison evidence, not an unchecked location
    # exemption: moving either side must lose the independent generated candidate.
    for side in ("source_range", "current_range"):
        forged = json.loads(json.dumps(result))
        forged["payload"]["generated_boundaries"][0][side]["start"] += 1
        assert not any(
            row["mapping"] and row["mapping"]["reusable_intended_text"] == "Friday"
            for row in derive(forged)["candidates"]
        )
