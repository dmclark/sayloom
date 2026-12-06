"""Volatile Prepared comparison/location contracts shared by #209/#210/#224.

This is an independently callable validation core, not a v3 HTTP/save contract.
It proves supplied evidence is mechanically consistent, not speech or UI actions.
"""

import unicodedata
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from local_text.correction_alignment import ComparisonLimit, comparison_work
from local_text.personal_corrections import (
    CandidateExpansion,
    PersonalCorrectionError,
    ReviewedMapping,
    reviewed_candidates,
)

Counter = Annotated[int, Field(ge=0, le=2**53 - 1)]


class EvidenceModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class CodepointRange(EvidenceModel):
    start: int = Field(ge=0, le=100_000)
    end: int = Field(ge=0, le=100_000)

    @model_validator(mode="after")
    def ordered(self):
        if self.end < self.start:
            raise ValueError("invalid range")
        return self


class ReviewBinding(EvidenceModel):
    review_id: str
    passage_id: str
    original_revision: Counter
    prepared_id: str
    prepared_generation: Counter
    prepared_revision: Counter
    base_kind: Literal["generated", "original_seed"]

    @field_validator("review_id", "passage_id", "prepared_id")
    @classmethod
    def canonical_id(cls, value):
        if str(UUID(value)) != value:
            raise ValueError("invalid identifier")
        return value


class CorrectionOccurrence(EvidenceModel):
    occurrence_id: str
    source_layer: Literal["original", "starting_prepared", "accepted_source"]
    source_revision: Counter
    source_range: CodepointRange
    current_range: CodepointRange
    provenance: Literal["manual", "generated", "accepted_suggestion", "mixed"]
    intent: Literal["recognition", "style_only", "unresolved"]
    generation_request_id: str | None = None
    finding_id: str | None = None
    alternative_id: str | None = None
    accepted_source_text: str | None = Field(default=None, max_length=200)

    @field_validator("occurrence_id", "generation_request_id", "finding_id", "alternative_id")
    @classmethod
    def canonical_id(cls, value):
        if value is not None and str(UUID(value)) != value:
            raise ValueError("invalid identifier")
        return value

    @model_validator(mode="after")
    def ancestry(self):
        if (self.finding_id is None) != (self.alternative_id is None):
            raise ValueError("incomplete accepted ancestry")
        if self.source_layer == "accepted_source":
            if self.finding_id is None or not self.accepted_source_text:
                raise ValueError("missing accepted source")
        elif self.accepted_source_text is not None:
            raise ValueError("unexpected accepted source")
        if (
            (self.provenance == "generated" and self.source_layer != "original")
            or (self.provenance in ("manual", "mixed") and self.source_layer != "starting_prepared")
            or (self.provenance == "accepted_suggestion" and self.source_layer != "accepted_source")
        ):
            raise ValueError("inconsistent source layer")
        return self


class ComposedSplice(EvidenceModel):
    source_range: CodepointRange
    current_range: CodepointRange


class EvidenceRegion(EvidenceModel):
    source_layer: Literal["original", "starting_prepared", "accepted_source"]
    source_revision: Counter
    source_range: CodepointRange
    current_range: CodepointRange
    splices: tuple[ComposedSplice, ...] = Field(default=(), max_length=64, strict=False)
    starting_range: CodepointRange | None = None

    @model_validator(mode="after")
    def accepted_projection(self):
        if self.starting_range is not None and self.source_layer != "accepted_source":
            raise ValueError("unexpected starting projection")
        return self


class RequestedPhrase(EvidenceModel):
    region_position: int = Field(ge=1, le=64)
    queue_position: int = Field(ge=1, le=256)
    source_range: CodepointRange


class CorrectionEvidence(EvidenceModel):
    binding: ReviewBinding
    original_text: str = Field(max_length=100_000)
    starting_prepared_text: str = Field(max_length=100_000)
    current_prepared_text: str = Field(max_length=100_000)
    regions: tuple[EvidenceRegion, ...] = Field(max_length=64, strict=False)
    # Frozen Original -> starting Prepared boundaries for generated wording
    # subsequently edited by the owner. These never produce save candidates.
    generated_boundaries: tuple[ComposedSplice, ...] = Field(
        default=(), max_length=64, strict=False
    )
    occurrences: tuple[CorrectionOccurrence, ...] = Field(default=(), max_length=64, strict=False)
    requested_phrase_ranges: tuple[RequestedPhrase, ...] = Field(
        default=(), max_length=64, strict=False
    )

    @field_validator("original_text", "starting_prepared_text", "current_prepared_text")
    @classmethod
    def valid_text(cls, value):
        if any(
            unicodedata.category(c) == "Cs"
            or ((ord(c) < 32 or 127 <= ord(c) <= 159) and c not in "\t\n\r")
            for c in value
        ):
            raise ValueError("invalid transient text")
        return value

    @model_validator(mode="after")
    def envelope(self):
        if len(self.regions) + len(self.generated_boundaries) > 64:
            raise ValueError("too many evidence regions")
        if sum(len(r.splices) for r in self.regions) + len(self.generated_boundaries) > 64:
            raise ValueError("too many composed splices")
        previous = None
        for boundary in self.generated_boundaries:
            s, t = boundary.source_range, boundary.current_range
            if (
                self.binding.base_kind != "generated"
                or s.end > len(self.original_text)
                or t.end > len(self.starting_prepared_text)
                or self.original_text[s.start : s.end]
                == self.starting_prepared_text[t.start : t.end]
                or (
                    previous is not None
                    and (
                        s.start < previous.source_range.end or t.start < previous.current_range.end
                    )
                )
            ):
                raise ValueError("invalid generated boundary")
            previous = boundary
        if len({o.occurrence_id for o in self.occurrences}) != len(self.occurrences):
            raise ValueError("duplicate occurrence")
        if (
            self.binding.base_kind == "original_seed"
            and self.starting_prepared_text != self.original_text
        ):
            raise ValueError("invalid Original seed")
        if (
            self.binding.prepared_revision == 0
            and self.current_prepared_text != self.starting_prepared_text
        ):
            raise ValueError("invalid starting revision")
        if any(p.region_position > len(self.regions) for p in self.requested_phrase_ranges):
            raise ValueError("invalid requested region")
        if len(
            {(p.region_position, p.queue_position) for p in self.requested_phrase_ranges}
        ) != len(self.requested_phrase_ranges):
            raise ValueError("duplicate requested phrase")
        return self


def _overlaps(a, b):
    # Insertions at either boundary are touching evidence, not disjoint edits.
    if a.start == a.end or b.start == b.end:
        return a.start <= b.end and b.start <= a.end
    return a.start < b.end and b.start < a.end


def _contains(outer, inner):
    return outer.start <= inner.start <= inner.end <= outer.end


def _accepted_starting_range(evidence, region):
    """Check a captured projection, never infer a location from equal wording."""
    if region.starting_range is None and region.source_revision != 0:
        raise ValueError("ambiguous_location")
    source, offset = _checked_splices(evidence, region)
    starting = region.starting_range or region.source_range
    if (
        starting.end > len(evidence.starting_prepared_text)
        or evidence.starting_prepared_text[starting.start : starting.end]
        != source[region.source_range.start - offset : region.source_range.end - offset]
        or (region.source_revision == 0 and starting != region.source_range)
    ):
        raise ValueError("ambiguous_location")
    return starting


def _starting_range(evidence, region):
    """Project supplied ranges, never search for generated wording."""
    connected = [
        manual
        for manual in evidence.regions
        if manual.source_layer != "original"
        and _overlaps(region.current_range, manual.current_range)
    ]
    if connected:
        if (
            len(connected) == 1
            and connected[0].source_layer == "starting_prepared"
            and connected[0].current_range == region.current_range
            and connected[0].splices
        ):
            # A conflicting generated peer may still bound an unaffected gap.
            # Only an exact checked manual region establishes its starting range;
            # derive_evidence independently rejects the conflicting candidates.
            _checked_splices(evidence, connected[0])
            return connected[0].source_range
        raise ValueError("ambiguous_location")
    delta = 0
    for manual in evidence.regions:
        if manual.source_layer == "original":
            continue
        if manual.current_range.end <= region.current_range.start:
            source_range = (
                _accepted_starting_range(evidence, manual)
                if manual.source_layer == "accepted_source"
                else manual.source_range
            )
            delta += (
                manual.current_range.end
                - manual.current_range.start
                - source_range.end
                + source_range.start
            )
    return CodepointRange(
        start=region.current_range.start - delta, end=region.current_range.end - delta
    )


def _region_source(evidence, region):
    if region.source_layer == "accepted_source":
        matches = [
            o
            for o in evidence.occurrences
            if o.source_layer == "accepted_source"
            and o.source_revision == region.source_revision
            and o.source_range == region.source_range
            and o.current_range == region.current_range
        ]
        if (
            len(matches) != 1
            or not region.splices
            or region.source_revision >= evidence.binding.prepared_revision
        ):
            raise ValueError("ambiguous_location")
        source = matches[0].accepted_source_text
        CorrectionEvidence.valid_text(source)
        if len(source) != region.source_range.end - region.source_range.start:
            raise ValueError("ambiguous_location")
        if region.source_revision == 0 and (
            region.source_range.end > len(evidence.starting_prepared_text)
            or evidence.starting_prepared_text[region.source_range.start : region.source_range.end]
            != source
        ):
            raise ValueError("ambiguous_location")
        return source, region.source_range.start
    source = (
        evidence.original_text
        if region.source_layer == "original"
        else evidence.starting_prepared_text
    )
    revision = evidence.binding.original_revision if region.source_layer == "original" else 0
    if region.source_revision != revision or region.source_range.end > len(source):
        raise ValueError("ambiguous_location")
    if region.source_layer == "original" and evidence.binding.base_kind != "generated":
        raise ValueError("ambiguous_location")
    return source, 0


def _checked_splices(evidence, region):
    """Check local reconstruction without projecting any neighboring region."""
    source, offset = _region_source(evidence, region)
    current = evidence.current_prepared_text
    if region.current_range.end > len(current):
        raise ValueError("ambiguous_location")
    left, right = region.source_range.start, region.current_range.start
    previous = None
    for splice in region.splices:
        s, c = splice.source_range, splice.current_range
        if (
            not _contains(region.source_range, s)
            or not _contains(region.current_range, c)
            or s.start < left
            or c.start < right
            or source[left - offset : s.start - offset] != current[right : c.start]
            or (
                previous is not None
                and (_overlaps(previous.source_range, s) or _overlaps(previous.current_range, c))
            )
            or source[s.start - offset : s.end - offset] == current[c.start : c.end]
        ):
            raise ValueError("ambiguous_location")
        left, right = s.end, c.end
        previous = splice
    if (
        region.splices
        and source[left - offset : region.source_range.end - offset]
        != current[right : region.current_range.end]
    ):
        raise ValueError("ambiguous_location")
    return source, offset


def _checked_region(evidence, region):
    source, offset = _checked_splices(evidence, region)
    current = evidence.current_prepared_text
    if (
        region.source_layer == "starting_prepared"
        and not region.splices
        and (
            region.source_range != CodepointRange(start=0, end=len(source))
            or region.current_range != CodepointRange(start=0, end=len(current))
        )
    ):
        # Unlocated owner edits may only use the whole bounded comparison, not
        # client-chosen partitions that evade the per-region alignment limits.
        raise ValueError("ambiguous_location")
    if region.source_layer != "accepted_source" or region.starting_range is not None:
        generated = region.source_layer == "original"
        gap_source = (
            evidence.starting_prepared_text if region.starting_range is not None else source
        )
        source_range = (
            _accepted_starting_range(evidence, region)
            if region.source_layer == "accepted_source"
            else region.source_range
        )
        target = evidence.starting_prepared_text if generated else current
        target_range = _starting_range(evidence, region) if generated else region.current_range
        peers = list(evidence.generated_boundaries) if generated else []
        for other in evidence.regions:
            if generated and other.source_layer == "original":
                peers.append(
                    ComposedSplice(
                        source_range=other.source_range,
                        current_range=_starting_range(evidence, other),
                    )
                )
            elif not generated and other.source_layer == "starting_prepared":
                peers.append(
                    ComposedSplice(
                        source_range=other.source_range, current_range=other.current_range
                    )
                )
            elif not generated and other.source_layer == "original":
                # Other explicitly bounded regions are not unaffected gaps, even
                # when their own derivation later fails or needs renewed review.
                try:
                    starting_range = _starting_range(evidence, other)
                except ValueError:
                    # An overlapping/unknown generated projection cannot poison
                    # disjoint manual evidence. Its manual peer still bounds the gap.
                    continue
                peers.append(
                    ComposedSplice(
                        source_range=starting_range,
                        current_range=other.current_range,
                    )
                )
            elif not generated and other.source_layer == "accepted_source":
                try:
                    starting_range = _accepted_starting_range(evidence, other)
                except ValueError:
                    # No invented starting coordinates for later accepted history.
                    continue
                peers.append(
                    ComposedSplice(source_range=starting_range, current_range=other.current_range)
                )
        peers.sort(key=lambda r: r.source_range.start)
        if generated:
            for boundary in evidence.generated_boundaries:
                i = peers.index(boundary)
                before = peers[i - 1] if i else None
                after = peers[i + 1] if i + 1 < len(peers) else None
                left = before.source_range.end if before else 0
                target_left = before.current_range.end if before else 0
                right = after.source_range.start if after else len(source)
                target_right = after.current_range.start if after else len(target)
                if (
                    left > boundary.source_range.start
                    or target_left > boundary.current_range.start
                    or right < boundary.source_range.end
                    or target_right < boundary.current_range.end
                    or source[left : boundary.source_range.start]
                    != target[target_left : boundary.current_range.start]
                    or source[boundary.source_range.end : right]
                    != target[boundary.current_range.end : target_right]
                ):
                    raise ValueError("ambiguous_location")
        index = next(i for i, r in enumerate(peers) if r.source_range == source_range)
        previous_region = peers[index - 1] if index else None
        next_region = peers[index + 1] if index + 1 < len(peers) else None
        source_left = previous_region.source_range.end if previous_region else 0
        current_left = previous_region.current_range.end if previous_region else 0
        source_right = next_region.source_range.start if next_region else len(gap_source)
        current_right = next_region.current_range.start if next_region else len(target)
        if (
            target_range.end > len(target)
            or source_left > source_range.start
            or current_left > target_range.start
            or source_right < source_range.end
            or current_right < target_range.end
            or gap_source[source_left : source_range.start]
            != target[current_left : target_range.start]
            or gap_source[source_range.end : source_right]
            != target[target_range.end : current_right]
        ):
            raise ValueError("ambiguous_location")
    if (
        region.source_layer == "original"
        and current[region.current_range.start : region.current_range.end]
        != evidence.starting_prepared_text[target_range.start : target_range.end]
    ):
        # Never attribute final manual wording to generation by matching a substring.
        raise ValueError("ambiguous_location")
    # Without checked splices this entire region, never a substring partition,
    # is the bounded fallback alignment input.
    return source, offset


@comparison_work()
def derive_evidence(evidence: CorrectionEvidence) -> dict[str, object]:
    """Validate supplied regions, not a claim that every browser difference was reviewed."""
    evidence = CorrectionEvidence.model_validate(evidence.model_dump())
    candidates, failures = [], []
    assigned = set()
    if not evidence.regions and (
        evidence.original_text != evidence.starting_prepared_text
        or evidence.starting_prepared_text != evidence.current_prepared_text
    ):
        failures.append({"region_position": None, "reason": "ambiguous_location"})
    for position, region in enumerate(evidence.regions, start=1):
        try:
            if any(
                _overlaps(region.current_range, other.current_range)
                or (
                    region.source_layer == other.source_layer
                    and region.source_revision == other.source_revision
                    and _overlaps(region.source_range, other.source_range)
                )
                for other in evidence.regions
                if other is not region
            ):
                raise ValueError("ambiguous_location")
            source, offset = _checked_region(evidence, region)
            start, end = region.source_range.start - offset, region.source_range.end - offset
            before = source[start:end]
            after = evidence.current_prepared_text[
                region.current_range.start : region.current_range.end
            ]
            expansions = [
                CandidateExpansion(
                    queue_position=p.queue_position,
                    source_start=p.source_range.start - offset,
                    source_end=p.source_range.end - offset,
                )
                for p in evidence.requested_phrase_ranges
                if p.region_position == position
            ]
            if any(
                not _contains(region.source_range, p.source_range)
                for p in evidence.requested_phrase_ranges
                if p.region_position == position
            ):
                raise ValueError("ambiguous_location")
            rows = reviewed_candidates(
                before,
                after,
                source=source,
                source_offset=start,
                original_selection=True,
                expansions=expansions,
            )
            for row in rows:
                row["region_position"] = position
                for field in ("expanded_source_range", "change_source_range"):
                    row[field] = {k: v + offset for k, v in row[field].items()}
                for field in ("expanded_current_range", "change_current_range"):
                    row[field] = {
                        k: v + region.current_range.start - start for k, v in row[field].items()
                    }
                if not _contains(
                    region.source_range, CodepointRange(**row["expanded_source_range"])
                ):
                    row.update(mapping=None, saveable=False, reason="ambiguous_location")
                if row["mapping"] is not None:
                    row["mapping"]["source_start"] = (
                        row["expanded_source_range"]["start"]
                        if region.source_layer == "original"
                        else None
                    )
                    row["mapping"]["source_end"] = (
                        row["expanded_source_range"]["end"]
                        if region.source_layer == "original"
                        else None
                    )
                if row["reason"]:
                    failures.append({"region_position": position, "reason": row["reason"]})
                row["occurrences"] = []
                for occurrence in evidence.occurrences:
                    if (
                        occurrence.source_layer == region.source_layer
                        and occurrence.source_revision == region.source_revision
                        and occurrence.source_range.model_dump() == row["expanded_source_range"]
                        and occurrence.current_range.model_dump() == row["expanded_current_range"]
                    ):
                        assigned.add(occurrence.occurrence_id)
                        row["occurrences"].append(occurrence.model_dump())
                        if occurrence.intent != "recognition":
                            row.update(mapping=None, saveable=False)
                candidates.append(row)
        except ComparisonLimit:
            failures.append({"region_position": position, "reason": "comparison_limit"})
        except (ValueError, PersonalCorrectionError):
            failures.append({"region_position": position, "reason": "ambiguous_location"})
    for row in candidates:
        if not row["saveable"]:
            continue
        region = evidence.regions[row["region_position"] - 1]
        source_range = CodepointRange(**row["expanded_source_range"])
        current_range = CodepointRange(**row["expanded_current_range"])
        neighboring_changes = [
            (
                evidence.regions[other["region_position"] - 1],
                CodepointRange(**other["change_source_range"]),
                CodepointRange(**other["change_current_range"]),
            )
            for other in candidates
            if other is not row
        ] + [
            (other, splice.source_range, splice.current_range)
            for other in evidence.regions
            if other is not region
            for splice in other.splices
        ]
        if any(
            _overlaps(current_range, changed_current)
            or (
                region.source_layer == other.source_layer
                and region.source_revision == other.source_revision
                and _overlaps(source_range, changed_source)
            )
            for other, changed_source, changed_current in neighboring_changes
        ):
            row.update(
                mapping=None,
                saveable=False,
                reason="ambiguous_location",
                explanation="The phrase touches another changed range.",
            )
            failures.append(
                {"region_position": row["region_position"], "reason": "ambiguous_location"}
            )
    for occurrence in evidence.occurrences:
        if occurrence.occurrence_id in assigned:
            continue
        affected = {
            position
            for position, region in enumerate(evidence.regions, start=1)
            if region.source_layer == occurrence.source_layer
            and (
                _overlaps(region.source_range, occurrence.source_range)
                or _overlaps(region.current_range, occurrence.current_range)
            )
        }
        # An orphan reference is not a reason to discard unrelated valid regions.
        for row in candidates:
            if row["region_position"] in affected:
                row.update(mapping=None, saveable=False)
        failures.append(
            {"region_position": min(affected) if affected else None, "reason": "ambiguous_location"}
        )
    status = "complete"
    if failures:
        status = (
            "partial"
            if any(row["saveable"] for row in candidates)
            else (
                "limit" if any(f["reason"] == "comparison_limit" for f in failures) else "ambiguous"
            )
        )
    return {"comparison_status": status, "candidates": candidates, "unreviewed_regions": failures}


@comparison_work()
def validate_occurrence_mapping(
    mapping: ReviewedMapping, occurrence: CorrectionOccurrence, *, original_text: str | None = None
) -> ReviewedMapping:
    """Save-time mechanical validation, independent of candidates/intent designation.

    Prepared locations remain client-declared historical metadata at Save. Only
    Original locations can be independently sliced from the retained Original.
    """
    mapping = ReviewedMapping.model_validate(mapping.model_dump())
    occurrence = CorrectionOccurrence.model_validate(occurrence.model_dump())
    if occurrence.intent != "recognition":
        raise ValueError("invalid recognition mapping")
    if occurrence.source_range.end - occurrence.source_range.start != len(
        mapping.reusable_before_text
    ) or occurrence.current_range.end - occurrence.current_range.start != len(
        mapping.reusable_intended_text
    ):
        raise ValueError("invalid occurrence ranges")
    if occurrence.source_layer == "original":
        if (
            original_text is None
            or original_text[occurrence.source_range.start : occurrence.source_range.end]
            != mapping.reusable_before_text
        ):
            raise ValueError("invalid Original location")
    if (
        occurrence.source_layer == "accepted_source"
        and occurrence.accepted_source_text != mapping.reusable_before_text
    ):
        raise ValueError("invalid accepted source")
    return mapping
