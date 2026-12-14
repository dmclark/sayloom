"""Owner-scoped persistence for the local Personal corrections profile."""

import json
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import IntegrityError

from local_text.cleanup import SavedMappingEvidence, _lexical_tokens
from local_text.correction_alignment import (
    EVIDENCE_LIMIT,
    comparison_work,
    correction_alignment,
)
from local_text.correction_deletion import (
    MAX_GENERATION,
    apply_deletion_graph,
    discover_deletion_graph,
    marker_generation,
)
from local_text.database import ApplicationDatabase
from local_text.managed_backups import SafetyError, SafetyStore
from local_text.models import (
    PersonalCorrectionAlias,
    PersonalCorrectionEntry,
    PersonalCorrectionEpisode,
    PersonalCorrectionEpisodeMapping,
    PersonalCorrectionEvent,
    PersonalCorrectionProfile,
    utc_now,
)

LOCAL_OWNER_ID = "local"


class PersonalCorrectionError(ValueError):
    pass


class PersonalCorrectionNotFoundError(PersonalCorrectionError):
    pass


class PersonalCorrectionRevisionConflictError(PersonalCorrectionError):
    pass


class PersonalCorrectionConflictError(PersonalCorrectionError):
    pass


class DeletionPreconditions(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    expected_revision: int = Field(ge=1, le=MAX_GENERATION)
    expected_authorization_generation: int = Field(ge=0, le=MAX_GENERATION)


class ConfirmedDeletion(DeletionPreconditions):
    graph_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class ApprovalSpan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    start: int = Field(ge=0, le=200)
    end: int = Field(ge=0, le=200)


class CandidateExpansion(BaseModel):
    """Explicit range in frozen Original or starting Prepared, in code points."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    queue_position: int = Field(ge=1)
    source_start: int = Field(ge=0, le=100_000)
    source_end: int = Field(ge=0, le=100_000)


def _ambiguous_edit(original, intended, edit) -> bool:
    """Can this lexical edit slide into an adjacent equal range?"""
    _, i1, i2, j1, j2 = edit
    return (
        i1 > 0
        and j1 > 0
        and i2 > 0
        and j2 > 0
        and original[i2 - 1].canonical == intended[j2 - 1].canonical
    ) or (
        i2 < len(original)
        and j2 < len(intended)
        and i1 < len(original)
        and j1 < len(intended)
        and original[i1].canonical == intended[j1].canonical
    )


class ReviewedMapping(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    operation: Literal["replacement", "addition", "removal"]
    reusable_before_text: str
    reusable_intended_text: str
    before_change_span: ApprovalSpan
    after_change_span: ApprovalSpan
    source_start: int | None = Field(default=None, ge=0, le=100_000)
    source_end: int | None = Field(default=None, ge=0, le=100_000)

    @model_validator(mode="after")
    def validate_mapping(self):
        before = _validated_text(self.reusable_before_text, maximum=200, field="before phrase")
        after = _validated_text(self.reusable_intended_text, maximum=200, field="intended phrase")
        original, intended, edits, repairs, reverse = correction_alignment(before, after)
        if len(repairs) != 1 or repairs[0].operation != self.operation:
            raise ValueError("one corresponding lexical change is required")
        repair = repairs[0]
        b, a = self.before_change_span, self.after_change_span
        if (
            not 0 <= b.start <= b.end <= len(before)
            or not 0 <= a.start <= a.end <= len(after)
            or (b.start == b.end) != (self.operation == "addition")
            or (a.start == a.end) != (self.operation == "removal")
            or (
                self.operation != "addition"
                and (b.start > repair.original_span.start or b.end < repair.original_span.end)
            )
            or (
                self.operation != "removal"
                and (a.start > repair.prepared_span.start or a.end < repair.prepared_span.end)
            )
            or before[: b.start] != after[: a.start]
            or before[b.end :] != after[a.end :]
            or before[: b.start] + after[a.start : a.end] + before[b.end :] != after
        ):
            raise ValueError("invalid change spans or reconstruction")
        edit = edits[0]
        if edit not in reverse or _ambiguous_edit(original, intended, edit):
            raise ValueError("ambiguous repair location")
        _, i1, i2, j1, j2 = edit
        if self.operation != "replacement" and not any(
            token.text == other.text
            and (
                (token.end <= b.start and other.end <= a.start)
                or (token.start >= b.end and other.start >= a.end)
            )
            for token, other in (
                ([(original[i1 - 1], intended[j1 - 1])] if i1 and j1 else [])
                + (
                    [(original[i2], intended[j2])]
                    if i2 < len(original) and j2 < len(intended)
                    else []
                )
            )
        ):
            raise ValueError("a complete unchanged adjacent lexical anchor is required")
        if (self.source_start is None) != (self.source_end is None):
            raise ValueError("incomplete source range")
        if self.source_start is not None and self.source_end - self.source_start != len(before):
            raise ValueError("source range must match before phrase length")
        return self


class ReviewedApproval(BaseModel):
    """Bounded immutable v2 input, validated equally at HTTP and store boundaries."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    approval_id: str
    review_id: str
    correction_contract_version: Literal["personal-correction-v2"]
    source_kind: Literal["original_selection", "manual_prepared"]
    source_mode: Literal["user_confirmed"]
    prompt_version_id: None = None
    application_instance_id: str
    expected_authorization_generation: int = Field(ge=0)
    passage_id: str
    draft_revision: int = Field(ge=0, le=2**63 - 1)
    selection_start: int | None = Field(default=None, ge=0, le=100_000)
    selection_end: int | None = Field(default=None, ge=0, le=100_000)
    prepared_id: str | None = None
    prepared_generation: int | None = Field(default=None, ge=0, le=2**63 - 1)
    confirmation_id: str | None = None
    mappings: tuple[ReviewedMapping, ...] = Field(min_length=1, max_length=20, strict=False)
    applicability_context: str | None = None
    observed_sentence: str | None = None
    intended_sentence: str | None = None

    @model_validator(mode="wrap")
    @classmethod
    def bounded_validation(cls, value, handler):
        with comparison_work():
            return handler(value)

    @model_validator(mode="after")
    def validate_approval(self):
        for value in (
            self.approval_id,
            self.review_id,
            self.application_instance_id,
            self.passage_id,
            self.prepared_id,
            self.confirmation_id,
        ):
            if value is not None and (len(value) != 36 or str(UUID(value)) != value):
                raise ValueError("binding identifiers must be canonical UUIDs")
        if self.source_kind == "original_selection":
            if (
                self.selection_start is None
                or self.selection_end is None
                or self.selection_end <= self.selection_start
                or self.prepared_id is not None
                or self.prepared_generation is not None
                or self.confirmation_id is not None
            ):
                raise ValueError("invalid Original binding")
            previous_end = 0
            for mapping in self.mappings:
                if (
                    mapping.source_start is None
                    or mapping.source_end is None
                    or mapping.source_start + mapping.before_change_span.start < previous_end
                    or (
                        mapping.source_start + mapping.before_change_span.start
                        < self.selection_start
                    )
                    or mapping.source_start + mapping.before_change_span.end > self.selection_end
                ):
                    raise ValueError("invalid ordered Original source ranges")
                previous_end = mapping.source_start + mapping.before_change_span.end
            for mapping in self.mappings:
                for other in self.mappings:
                    if other is mapping:
                        continue
                    start = other.source_start + other.before_change_span.start
                    end = other.source_start + other.before_change_span.end
                    if (
                        mapping.source_start <= start <= mapping.source_end
                        if start == end
                        else mapping.source_start < end and start < mapping.source_end
                    ):
                        raise ValueError("expanded source crosses another selected change")
        elif self.source_kind == "manual_prepared":
            if (
                self.selection_start is not None
                or self.selection_end is not None
                or self.prepared_id is None
                or self.prepared_generation is None
                or self.confirmation_id is None
                or any(m.source_start is not None for m in self.mappings)
            ):
                raise ValueError("invalid Prepared binding")
        keys = [
            (
                normalize_correction_text(m.reusable_before_text),
                normalize_correction_text(m.reusable_intended_text),
            )
            for m in self.mappings
        ]
        if len(keys) != len(set(keys)):
            raise ValueError("equivalent selected mappings require review")
        for field in ("applicability_context", "observed_sentence", "intended_sentence"):
            value = getattr(self, field)
            if value is not None:
                _bounded_optional_text(value, field=field)
        return self


@comparison_work()
def reviewed_candidates(
    before: str,
    after: str,
    *,
    source: str,
    source_offset: int,
    original_selection: bool,
    expansions: list[CandidateExpansion],
) -> list[dict[str, object]]:
    """Isolate character edits between aligned tokens; never apply a neighboring repair.

    Lexical spans identify words, not the separators needed to reconstruct a phrase.
    Keep the entire intervening gap, trimming only equal characters outside changed
    words. Source ranges always refer to the frozen before revision, not Intended.
    """
    if (
        not 0 <= source_offset <= len(source)
        or source[source_offset : source_offset + len(before)] != before
        or len(source) > 100_000
        or len(expansions) > EVIDENCE_LIMIT
    ):
        raise PersonalCorrectionError("invalid candidate source")
    original, intended, edits, repairs, reverse_edits = correction_alignment(before, after)
    source_tokens = {(token.start, token.end) for token in _lexical_tokens(source)}
    full_after = source[:source_offset] + after + source[source_offset + len(before) :]
    requested = {expansion.queue_position: expansion for expansion in expansions}
    if len(requested) != len(expansions) or any(position > len(edits) for position in requested):
        raise PersonalCorrectionError("invalid candidate expansion identity")
    changes = []
    after_ranges = []
    for repair, (_, i1, i2, j1, j2) in zip(repairs, edits, strict=True):
        left = original[i1 - 1].end if i1 else 0
        right = original[i2].start if i2 < len(original) else len(before)
        after_left = intended[j1 - 1].end if j1 else 0
        after_right = intended[j2].start if j2 < len(intended) else len(after)
        while (
            left < right
            and after_left < after_right
            and before[left] == after[after_left]
            and (i1 == i2 or left < repair.original_span.start)
            and (j1 == j2 or after_left < repair.prepared_span.start)
        ):
            left += 1
            after_left += 1
        while (
            right > left
            and after_right > after_left
            and before[right - 1] == after[after_right - 1]
            and (i1 == i2 or right > repair.original_span.end)
            and (j1 == j2 or after_right > repair.prepared_span.end)
        ):
            right -= 1
            after_right -= 1
        changes.append((left + source_offset, right + source_offset, after[after_left:after_right]))
        after_ranges.append((after_left + source_offset, after_right + source_offset))

    candidates = []
    for repair, edit, (left, right, replacement), (target_left, target_right) in zip(
        repairs, edits, changes, after_ranges, strict=True
    ):
        _, i1, i2, j1, j2 = edit
        start, end = left, right
        expansion = requested.get(repair.queue_position)
        if expansion is not None:
            start, end = expansion.source_start, expansion.source_end
        elif repair.operation != "replacement":
            # Use an adjacent unchanged token already inside the selection, if present.
            # Going beyond it requires an explicit expansion into the frozen source.
            if i1 and j1 and original[i1 - 1].text == intended[j1 - 1].text:
                proposed_start = original[i1 - 1].start + source_offset
                if (
                    right - proposed_start <= 200
                    and left - proposed_start + len(replacement) <= 200
                    and source[proposed_start:left]
                    == full_after[target_left - (left - proposed_start) : target_left]
                ):
                    start = proposed_start
            if start == left and i2 < len(original) and j2 < len(intended):
                if original[i2].text == intended[j2].text:
                    end = original[i2].end + source_offset
        explanation = None
        mapping = None
        reason = None
        if edit not in reverse_edits or _ambiguous_edit(original, intended, edit):
            explanation = "The repair location is ambiguous. Narrow the source or adjust Intended."
            reason = "ambiguous_location"
        elif not 0 <= start <= left <= right <= end <= len(source):
            explanation = "The expanded range must contain this repair within the frozen source."
        elif any(
            position != repair.queue_position
            and (
                (start < other_right and other_left < end)
                if other_left != other_right
                else start <= other_left <= end
            )
            for position, (other_left, other_right, _) in enumerate(changes, start=1)
        ):
            explanation = "The expanded range crosses another change. Narrow the source range."
        elif (
            source[start:left] != full_after[target_left - (left - start) : target_left]
            or source[right:end] != full_after[target_right : target_right + (end - right)]
        ):
            # Equal lexical tokens can still hide changed punctuation, case or separators.
            explanation = "The expanded context crosses another change. Narrow the source range."
        else:
            reusable_before = source[start:end]
            reusable_after = source[start:left] + replacement + source[right:end]
            try:
                mapping = ReviewedMapping.model_validate(
                    {
                        "operation": repair.operation,
                        "reusable_before_text": reusable_before,
                        "reusable_intended_text": reusable_after,
                        "before_change_span": {"start": left - start, "end": right - start},
                        "after_change_span": {
                            "start": left - start,
                            "end": left - start + len(replacement),
                        },
                        "source_start": start if original_selection else None,
                        "source_end": end if original_selection else None,
                    }
                ).model_dump(mode="json")
                if repair.operation != "replacement" and not any(
                    (token.start + start, token.end + start) in source_tokens
                    and (token.end <= left - start or token.start >= right - start)
                    for token in _lexical_tokens(reusable_before)
                ):
                    mapping = None
                    explanation = "The anchor must retain a complete lexical token from the source."
            except (ValidationError, PersonalCorrectionError) as exc:
                if isinstance(exc, ValidationError) and any(
                    "ambiguous repair location" in error["msg"] for error in exc.errors()
                ):
                    reason = "ambiguous_location"
                explanation = (
                    "This pair needs one isolated repair, exact separators, a complete unchanged "
                    "anchor for additions/removals, and nonempty phrases within 200 code points."
                    " Expand within the frozen source or adjust Intended."
                )
        candidates.append(
            {
                **repair.model_dump(mode="json"),
                "mapping": mapping,
                "saveable": mapping is not None,
                "explanation": explanation,
                "reason": reason,
                "change_source_range": {"start": left, "end": right},
                "change_current_range": {"start": target_left, "end": target_right},
                "expanded_source_range": {"start": start, "end": end},
                "expanded_current_range": {
                    "start": target_left - (left - start),
                    "end": target_right + (end - right),
                },
                "expanded_beyond_selection": start < source_offset
                or end > source_offset + len(before),
                "identity_key": [
                    normalize_correction_text(
                        mapping["reusable_before_text"] if mapping else repair.original_span.text
                    ),
                    normalize_correction_text(
                        mapping["reusable_intended_text"] if mapping else repair.prepared_span.text
                    ),
                ],
            }
        )
    return candidates


@dataclass(frozen=True)
class PersonalCorrectionAliasRecord:
    id: str
    observed_alias: str
    ambiguous: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class PersonalCorrectionEntryRecord:
    id: str
    intended_term: str
    applicability_context: str | None
    enabled: bool
    revision: int
    created_at: datetime
    updated_at: datetime
    aliases: tuple[PersonalCorrectionAliasRecord, ...]
    operation: str | None
    reusable_before_text: str | None


@dataclass(frozen=True)
class PersonalCorrectionProfileRecord:
    enabled: bool
    entries: tuple[PersonalCorrectionEntryRecord, ...] = ()
    authorization_generation: int = 0


def normalize_correction_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).replace("’", "'").casefold()
    return " ".join(normalized.split())


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _validated_text(value: str, *, maximum: int, field: str) -> str:
    if not isinstance(value, str) or not normalize_correction_text(value):
        raise PersonalCorrectionError(f"{field} must not be blank")
    if len(value) > maximum:
        raise PersonalCorrectionError(f"{field} is too long")
    if any(unicodedata.category(character) in {"Cc", "Cs"} for character in value):
        raise PersonalCorrectionError(f"{field} contains a control character")
    return value


def _bounded_optional_text(value: str | None, *, field: str) -> str | None:
    if value is None:
        return None
    if len(value) > 500 or any(unicodedata.category(c) in {"Cc", "Cs"} for c in value):
        raise PersonalCorrectionError(f"{field} is invalid")
    return value if value.strip() else None


def _validated_entry(
    intended_term: str, aliases: tuple[str, ...], applicability_context: str | None
) -> tuple[str, str, tuple[tuple[str, str], ...], str | None]:
    intended_term = _validated_text(intended_term, maximum=200, field="intended term")
    if not aliases:
        raise PersonalCorrectionError("at least one alias is required")
    validated_aliases = tuple(
        (alias, normalize_correction_text(_validated_text(alias, maximum=200, field="alias")))
        for alias in aliases
    )
    if len({key for _alias, key in validated_aliases}) != len(validated_aliases):
        raise PersonalCorrectionError("aliases must be distinct after normalization")
    context = applicability_context
    if context is not None:
        if not normalize_correction_text(context):
            context = None
        else:
            context = _validated_text(context, maximum=500, field="applicability context")
    return intended_term, normalize_correction_text(intended_term), validated_aliases, context


def _optional_text(value: str | None, *, maximum: int, field: str) -> str | None:
    if value is None or not normalize_correction_text(value):
        return None
    return _validated_text(value, maximum=maximum, field=field)


class PersonalCorrectionStore:
    def __init__(self, database: ApplicationDatabase) -> None:
        self.database = database
        self.application_instance_id = str(uuid4())

    def _deletion_graph(self, connection, entry_id, alias_id, preconditions):
        for identifier in (entry_id, alias_id):
            if identifier is not None:
                try:
                    if str(UUID(identifier)) != identifier:
                        raise ValueError
                except (ValueError, TypeError, AttributeError):
                    raise PersonalCorrectionError("invalid deletion target") from None
        target = connection.execute(
            "SELECT revision FROM personal_correction_entries WHERE owner_id=? AND id=?",
            (LOCAL_OWNER_ID, entry_id),
        ).fetchone()
        if target is None:
            raise PersonalCorrectionNotFoundError("deletion target not available")
        if (
            alias_id is not None
            and connection.execute(
                "SELECT 1 FROM personal_correction_aliases "
                "WHERE owner_id=? AND entry_id=? AND id=?",
                (LOCAL_OWNER_ID, entry_id, alias_id),
            ).fetchone()
            is None
        ):
            raise PersonalCorrectionNotFoundError("deletion target not available")
        profile = connection.execute(
            "SELECT authorization_generation FROM personal_correction_profiles WHERE owner_id=?",
            (LOCAL_OWNER_ID,),
        ).fetchone()
        if profile is None:
            raise SafetyError("missing correction profile")
        if (target[0], profile[0]) != (
            preconditions.expected_revision,
            preconditions.expected_authorization_generation,
        ):
            raise PersonalCorrectionRevisionConflictError("deletion preconditions changed")
        if profile[0] >= MAX_GENERATION or (alias_id is not None and target[0] >= MAX_GENERATION):
            raise PersonalCorrectionRevisionConflictError("deletion counter exhausted")
        graph = discover_deletion_graph(
            connection,
            entry_ids=(entry_id,) if alias_id is None else (),
            alias_ids=(alias_id,) if alias_id is not None else (),
        )
        return graph

    def deletion_preview(self, entry_id, preconditions, *, alias_id=None):
        preconditions = DeletionPreconditions.model_validate(preconditions.model_dump())
        with self.database.engine.connect() as connection:
            connection.exec_driver_sql("BEGIN")
            graph = self._deletion_graph(
                connection.connection.driver_connection, entry_id, alias_id, preconditions
            )
            return {
                "target": {"entry_id": entry_id, "alias_id": alias_id},
                **preconditions.model_dump(),
                "graph_fingerprint": graph.fingerprint,
                "affected_episode_count": len(graph.episode_ids),
                "affected_mapping_count": len(graph.mapping_ids),
                "affected_event_count": len(graph.event_ids),
                "surviving_entry_count": len(graph.surviving_entry_ids),
                "scope": "current_state_live_database",
                "disclosure": "Deletes entire shared approvals, including their Original and "
                "other mappings' history. Other current corrections remain. Older protected "
                "managed backups may retain wording until expiry. User-created exports and "
                "other states are not deleted.",
            }

    def delete(self, entry_id, preconditions, *, alias_id=None):
        preconditions = ConfirmedDeletion.model_validate(preconditions.model_dump())
        safety = SafetyStore.for_database(self.database.path)
        # This lock order also serializes deletion with managed snapshot/restore.
        with safety.operation(create=True) as operation:
            with self.database.engine.begin() as connection:
                connection.exec_driver_sql("BEGIN IMMEDIATE")
                raw = connection.connection.driver_connection
                operation.reconcile(lambda record: marker_generation(raw, record))
                graph = self._deletion_graph(raw, entry_id, alias_id, preconditions)
                if graph.fingerprint != preconditions.graph_fingerprint:
                    raise PersonalCorrectionRevisionConflictError("deletion graph changed")
                generation = preconditions.expected_authorization_generation
                if generation < operation.generation_floor:
                    raise SafetyError("correction generation below external floor")
                generation += 1
                intent = operation.prepare(
                    entry_ids=graph.entry_ids,
                    alias_ids=graph.alias_ids,
                    episode_ids=graph.episode_ids,
                    approval_ids=graph.approval_ids,
                    generation_floor=generation,
                )
                apply_deletion_graph(raw, graph)
                raw.execute(
                    "UPDATE personal_correction_profiles SET authorization_generation=?, "
                    "updated_at=? WHERE owner_id=?",
                    (generation, utc_now().isoformat(), LOCAL_OWNER_ID),
                )
                raw.execute(
                    "INSERT INTO personal_correction_deletion_markers "
                    "(operation_id, lineage_id, sequence, required_generation) VALUES (?, ?, ?, ?)",
                    (intent["operation_id"], intent["lineage_id"], intent["sequence"], generation),
                )
            # Failure here is uncertain to the client: never restore deleted content.
            operation.finalize(intent["operation_id"], generation)
            return {"authorization_generation": generation}

    def export(self) -> dict[str, object]:
        """Materialize an allowlisted snapshot; hold no transaction during delivery."""
        from local_text.prepared_corrections import NamedReplacement, SavedOccurrence

        def fields(row, names):
            return {
                name: _utc(value).isoformat() if isinstance(value, datetime) else value
                for name in names
                for value in (getattr(row, name),)
            }

        with self.database.session_factory() as session:
            # SQLAlchemy's logical transaction alone does not BEGIN a SQLite read.
            session.execute(text("BEGIN"))
            profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)

            def rows(model, *ordering):
                return session.scalars(
                    select(model).where(model.owner_id == LOCAL_OWNER_ID).order_by(*ordering)
                ).all()

            aliases = rows(
                PersonalCorrectionAlias,
                PersonalCorrectionAlias.created_at,
                PersonalCorrectionAlias.id,
            )
            entries = []
            for entry in rows(
                PersonalCorrectionEntry,
                PersonalCorrectionEntry.created_at,
                PersonalCorrectionEntry.id,
            ):
                entries.append(
                    {
                        **fields(
                            entry,
                            (
                                "id",
                                "intended_term",
                                "operation",
                                "reusable_before_text",
                                "applicability_context",
                                "enabled",
                                "revision",
                                "created_at",
                                "updated_at",
                            ),
                        ),
                        "reusable_intended_text": entry.intended_term,
                        "aliases": [
                            fields(
                                alias,
                                (
                                    "id",
                                    "observed_alias",
                                    "created_at",
                                    "updated_at",
                                ),
                            )
                            for alias in aliases
                            if alias.entry_id == entry.id
                        ],
                    }
                )
            mappings = rows(
                PersonalCorrectionEpisodeMapping,
                PersonalCorrectionEpisodeMapping.ordinal,
                PersonalCorrectionEpisodeMapping.id,
            )
            episodes = []
            for episode in rows(
                PersonalCorrectionEpisode,
                PersonalCorrectionEpisode.created_at,
                PersonalCorrectionEpisode.id,
            ):
                exported_mappings = []
                for mapping in mappings:
                    if mapping.episode_id != episode.id:
                        continue
                    exported_mappings.append(
                        {
                            **fields(
                                mapping,
                                (
                                    "id",
                                    "ordinal",
                                    "operation",
                                    "entry_id",
                                    "alias_id",
                                    "before_change_start",
                                    "before_change_end",
                                    "after_change_start",
                                    "after_change_end",
                                    "source_start",
                                    "source_end",
                                    "applicability_context",
                                    "saved_entry_revision",
                                ),
                            ),
                            "reusable_before_text": mapping.observed_text,
                            "reusable_intended_text": mapping.intended_text,
                            "occurrences": [
                                SavedOccurrence.model_validate(item).model_dump()
                                for item in json.loads(mapping.occurrences_json)
                            ]
                            if mapping.occurrences_json is not None
                            else None,
                            "replacement": NamedReplacement.model_validate_json(
                                mapping.replacement_json
                            ).model_dump()
                            if mapping.replacement_json is not None
                            else None,
                        }
                    )
                episodes.append(
                    {
                        **fields(
                            episode,
                            (
                                "id",
                                "approval_id",
                                "observed_sentence",
                                "intended_sentence",
                                "source_mode",
                                "prompt_version_id",
                                "correction_contract_version",
                                "review_id",
                                "source_kind",
                                "application_instance_id",
                                "authorization_generation",
                                "passage_id",
                                "draft_revision",
                                "selection_start",
                                "selection_end",
                                "prepared_id",
                                "prepared_generation",
                                "confirmation_id",
                                "applicability_context",
                                "original_text",
                                "original_revision",
                                "prepared_revision",
                                "base_kind",
                                "created_at",
                            ),
                        ),
                        "mappings": exported_mappings,
                    }
                )
            events = [
                fields(
                    event,
                    (
                        "id",
                        "entry_id",
                        "alias_id",
                        "episode_id",
                        "use_id",
                        "event_type",
                        "occurred_at",
                    ),
                )
                for event in rows(
                    PersonalCorrectionEvent,
                    PersonalCorrectionEvent.occurred_at,
                    PersonalCorrectionEvent.id,
                )
            ]
            return {
                "schema_version": "personal-corrections-export-v2",
                "exported_at": utc_now().isoformat(),
                "profile": {
                    "enabled": profile.enabled if profile else False,
                    "authorization_generation": profile.authorization_generation if profile else 0,
                    "entries": entries,
                    "episodes": episodes,
                    "events": events,
                },
            }

    def read(self) -> PersonalCorrectionProfileRecord:
        with self.database.session_factory() as session:
            profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
            if profile is None:
                return PersonalCorrectionProfileRecord(enabled=False)
            entries = session.scalars(
                select(PersonalCorrectionEntry)
                .where(PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID)
                .order_by(PersonalCorrectionEntry.created_at, PersonalCorrectionEntry.id)
            ).all()
            return PersonalCorrectionProfileRecord(
                enabled=profile.enabled,
                entries=self._entry_records(session, entries),
                authorization_generation=profile.authorization_generation,
            )

    def relevant_mappings(self, original_text: str) -> tuple[SavedMappingEvidence, ...] | None:
        """Fresh, read-only reusable wording projection; None means omit the whole contribution."""
        passage = normalize_correction_text(original_text)
        if not passage:
            return ()

        def lexical(character: str) -> bool:
            return (
                character.isalnum()
                or character in "_'"
                or unicodedata.category(character).startswith("M")
            )

        matches = []
        with self.database.session_factory() as session:
            session.execute(text("BEGIN"))
            enabled = session.scalar(
                select(PersonalCorrectionProfile.enabled).where(
                    PersonalCorrectionProfile.owner_id == LOCAL_OWNER_ID,
                )
            )
            if not enabled:
                return ()
            # Deliberately do not load approval/occurrence records or retained Original.
            rows = session.execute(
                select(
                    PersonalCorrectionEntry.operation,
                    PersonalCorrectionEntry.reusable_before_text,
                    PersonalCorrectionAlias.observed_alias,
                    PersonalCorrectionEntry.intended_term,
                    PersonalCorrectionEntry.applicability_context,
                )
                .join(
                    PersonalCorrectionAlias,
                    (PersonalCorrectionAlias.entry_id == PersonalCorrectionEntry.id)
                    & (PersonalCorrectionAlias.owner_id == LOCAL_OWNER_ID),
                )
                .where(
                    PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                    PersonalCorrectionEntry.enabled.is_(True),
                )
                .order_by(
                    PersonalCorrectionEntry.created_at,
                    PersonalCorrectionEntry.id,
                    PersonalCorrectionAlias.created_at,
                    PersonalCorrectionAlias.id,
                )
            )
            for operation, reusable_before, alias, intended, restriction in rows:
                before = reusable_before if operation in {"addition", "removal"} else alias
                trigger = normalize_correction_text(before)
                if not trigger:
                    continue
                if not any(
                    (match.start() == 0 or not lexical(passage[match.start() - 1]))
                    and (
                        match.start() + len(trigger) == len(passage)
                        or not lexical(passage[match.start() + len(trigger)])
                    )
                    for match in re.finditer(f"(?={re.escape(trigger)})", passage)
                ):
                    continue
                evidence = SavedMappingEvidence(
                    before=before,
                    intended=intended,
                    operation=operation or "replacement",
                    applicability=restriction,
                )
                # Repeated occurrences never multiply a mapping; meanings/restrictions survive.
                if evidence not in matches:
                    matches.append(evidence)
                    if len(matches) > 50:
                        return None
        return tuple(matches)

    def entry_history(self, entry_id: str) -> dict[str, object]:
        """Bounded, text-free links into the shared approval inspector."""
        with self.database.session_factory() as session:
            session.execute(text("BEGIN"))
            entry = session.scalar(select(PersonalCorrectionEntry).where(
                PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEntry.id == entry_id,
            ))
            if entry is None:
                raise PersonalCorrectionNotFoundError("history target not available")
            linked = select(PersonalCorrectionEpisodeMapping.episode_id).where(
                PersonalCorrectionEpisodeMapping.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEpisodeMapping.entry_id == entry_id,
            )
            episodes = select(PersonalCorrectionEpisode).where(
                PersonalCorrectionEpisode.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEpisode.id.in_(linked),
            )
            events = select(PersonalCorrectionEvent).where(
                PersonalCorrectionEvent.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEvent.entry_id == entry_id,
            )
            return {
                "entry_id": entry_id,
                "revision": entry.revision,
                "episode_count": session.scalar(
                    select(func.count()).select_from(episodes.subquery())
                ),
                "event_count": session.scalar(select(func.count()).select_from(events.subquery())),
                "episodes": [
                    {"approval_id": item.approval_id, "created_at": _utc(item.created_at),
                     "correction_contract_version": item.correction_contract_version}
                    for item in session.scalars(episodes.order_by(
                        PersonalCorrectionEpisode.created_at.desc(),
                        PersonalCorrectionEpisode.id.desc(),
                    ).limit(20))
                ],
                "events": [
                    {"id": item.id, "episode_id": item.episode_id, "alias_id": item.alias_id,
                     "use_id": item.use_id, "event_type": item.event_type,
                     "occurred_at": _utc(item.occurred_at)}
                    for item in session.scalars(events.order_by(
                        PersonalCorrectionEvent.occurred_at.desc(),
                        PersonalCorrectionEvent.id.desc(),
                    ).limit(20))
                ],
            }

    def set_profile_enabled(
        self, enabled: bool, *, expected_authorization_generation: int
    ) -> PersonalCorrectionProfileRecord:
        if type(enabled) is not bool or type(expected_authorization_generation) is not int:
            raise PersonalCorrectionError("invalid profile preconditions")
        with self.database.session_factory.begin() as session:
            session.execute(text("BEGIN IMMEDIATE"))
            profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
            if profile is None:
                raise PersonalCorrectionConflictError("profile does not exist")
            if profile.authorization_generation != expected_authorization_generation:
                raise PersonalCorrectionRevisionConflictError("profile changed")
            profile.enabled = enabled
            profile.authorization_generation += 1
            profile.updated_at = utc_now()
            session.flush()
            entries = session.scalars(
                select(PersonalCorrectionEntry)
                .where(PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID)
                .order_by(PersonalCorrectionEntry.created_at, PersonalCorrectionEntry.id)
            ).all()
            return PersonalCorrectionProfileRecord(
                enabled=profile.enabled,
                entries=self._entry_records(session, entries),
                authorization_generation=profile.authorization_generation,
            )

    def approve_reviewed_mappings(self, approval: ReviewedApproval) -> dict[str, object]:
        # Revalidate even model_construct/unchecked models at the store boundary.
        try:
            approval = ReviewedApproval.model_validate(approval.model_dump())
        except (ValidationError, PersonalCorrectionError) as exc:
            raise PersonalCorrectionError("invalid reviewed approval") from exc
        context = _bounded_optional_text(approval.applicability_context, field="restriction")
        # Canonical JSON-compatible approved fields, not normalized mapping identity.
        submitted = approval.model_dump(mode="json")
        submitted["applicability_context"] = context
        for field in ("observed_sentence", "intended_sentence"):
            # Only blank restrictions normalize to absence; sentence display wording
            # remains exact (an empty field is omitted).
            submitted[field] = submitted[field] or None
        with self.database.session_factory.begin() as session:
            # Reserve the SQLite writer before UUID, generation or identity reads.
            session.execute(text("BEGIN IMMEDIATE"))
            existing = session.scalar(
                select(PersonalCorrectionEpisode).where(
                    PersonalCorrectionEpisode.owner_id == LOCAL_OWNER_ID,
                    PersonalCorrectionEpisode.approval_id == approval.approval_id,
                )
            )
            if existing is not None:
                if existing.correction_contract_version != "personal-correction-v2":
                    from local_text.prepared_corrections import PreparedConflict

                    raise PreparedConflict("approval_payload_changed")
                receipt = self._reviewed_receipt(session, existing)
                if receipt is None:
                    raise PersonalCorrectionConflictError("approval payload changed")
                # Compare only approved fields, excluding server-assigned references.
                stored = receipt["approval"]
                historical = {field: stored[field] for field in submitted if field != "mappings"}
                historical["mappings"] = [
                    {field: mapping[field] for field in ReviewedMapping.model_fields}
                    for mapping in stored["mappings"]
                ]
                if submitted != historical:
                    from local_text.prepared_corrections import PreparedConflict

                    raise PreparedConflict("approval_payload_changed")
                return receipt
            # Cutover never creates or converts a v2 approval. Pending committed UUIDs
            # above reconcile before instance/generation checks, without any write.
            from local_text.prepared_corrections import PreparedConflict

            raise PreparedConflict("personal_correction_version_conflict")

    def approve_prepared_mappings(self, approval):
        from local_text.prepared_corrections import approve_prepared

        return approve_prepared(self, approval)

    def recent_approvals(self, *, limit=20, cursor=None):
        from local_text.prepared_corrections import recent_approvals

        return recent_approvals(self, limit=limit, cursor=cursor)

    def approval_detail(self, approval_id: str) -> dict[str, object]:
        """Read a committed historical approval by UUID, not its episode ID.

        Absence only describes this database now; it cannot establish that a save
        never happened (for example, its history may have been deleted).
        """
        with self.database.session_factory() as session:
            session.execute(text("BEGIN"))
            episode = session.scalar(
                select(PersonalCorrectionEpisode).where(
                    PersonalCorrectionEpisode.owner_id == LOCAL_OWNER_ID,
                    PersonalCorrectionEpisode.approval_id == approval_id,
                )
            )
            receipt = self._reviewed_receipt(session, episode) if episode else None
            if receipt is None:
                raise PersonalCorrectionNotFoundError("approval not available")
            return receipt

    def _reviewed_receipt(self, session, episode) -> dict[str, object] | None:
        if episode.correction_contract_version == "personal-correction-v3":
            from local_text.prepared_corrections import prepared_receipt

            return prepared_receipt(self, session, episode)
        if episode.correction_contract_version == "personal-correction-v1":
            mappings = session.scalars(
                select(PersonalCorrectionEpisodeMapping)
                .where(
                    PersonalCorrectionEpisodeMapping.owner_id == LOCAL_OWNER_ID,
                    PersonalCorrectionEpisodeMapping.episode_id == episode.id,
                )
                .order_by(PersonalCorrectionEpisodeMapping.ordinal)
            ).all()
            return {
                "receipt_version": "personal-correction-receipt-v1",
                "approval": {
                    **{
                        key: getattr(episode, key)
                        for key in (
                            "id",
                            "approval_id",
                            "correction_contract_version",
                            "source_mode",
                            "prompt_version_id",
                            "observed_sentence",
                            "intended_sentence",
                        )
                    },
                    "created_at": _utc(episode.created_at),
                    "mappings": [
                        {
                            "ordinal": m.ordinal,
                            "operation": m.operation,
                            "reusable_before_text": m.observed_text,
                            "reusable_intended_text": m.intended_text,
                            "entry_id": m.entry_id,
                            "alias_id": m.alias_id,
                        }
                        for m in mappings
                    ],
                },
            }
        if episode.correction_contract_version != "personal-correction-v2":
            return None
        mappings = session.scalars(
            select(PersonalCorrectionEpisodeMapping)
            .where(
                PersonalCorrectionEpisodeMapping.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEpisodeMapping.episode_id == episode.id,
            )
            .order_by(PersonalCorrectionEpisodeMapping.ordinal)
        ).all()
        fields = {
            field: getattr(episode, field)
            for field in ReviewedApproval.model_fields
            if field not in {"mappings", "expected_authorization_generation"}
        }
        entries = session.scalars(
            select(PersonalCorrectionEntry).where(
                PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEntry.id.in_([mapping.entry_id for mapping in mappings]),
            )
        ).all()
        entries_by_id = {entry.id: entry for entry in entries}
        profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
        return {
            "approval": {
                **fields,
                "expected_authorization_generation": episode.authorization_generation,
                "id": episode.id,
                "created_at": _utc(episode.created_at),
                "mappings": [
                    {
                        "ordinal": mapping.ordinal,
                        "operation": mapping.operation,
                        "reusable_before_text": mapping.observed_text,
                        "reusable_intended_text": mapping.intended_text,
                        "before_change_span": {
                            "start": mapping.before_change_start,
                            "end": mapping.before_change_end,
                        },
                        "after_change_span": {
                            "start": mapping.after_change_start,
                            "end": mapping.after_change_end,
                        },
                        "source_start": mapping.source_start,
                        "source_end": mapping.source_end,
                        "entry_id": mapping.entry_id,
                        "alias_id": mapping.alias_id,
                    }
                    for mapping in mappings
                ],
            },
            "profile": {
                "enabled": profile.enabled if profile else False,
                "authorization_generation": profile.authorization_generation if profile else 0,
            },
            "corrections": [
                asdict(record)
                for record in self._entry_records(
                    session,
                    [entries_by_id[m.entry_id] for m in mappings if m.entry_id in entries_by_id],
                )
            ],
        }

    def create_entry(
        self,
        *,
        intended_term: str,
        aliases: tuple[str, ...],
        applicability_context: str | None,
    ) -> PersonalCorrectionEntryRecord:
        term, intended_key, validated_aliases, context = _validated_entry(
            intended_term, aliases, applicability_context
        )
        now = utc_now()
        entry = PersonalCorrectionEntry(
            id=str(uuid4()),
            owner_id=LOCAL_OWNER_ID,
            intended_term=term,
            intended_key=intended_key,
            applicability_context=context,
            enabled=True,
            revision=1,
            created_at=now,
            updated_at=now,
        )
        try:
            with self.database.session_factory.begin() as session:
                session.execute(text("BEGIN IMMEDIATE"))
                profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
                if profile is None:
                    raise PersonalCorrectionError("Personal corrections must be enabled first")
                profile.authorization_generation += 1
                session.add(entry)
                session.flush()
                for alias, alias_key in validated_aliases:
                    session.add(
                        PersonalCorrectionAlias(
                            id=str(uuid4()),
                            owner_id=LOCAL_OWNER_ID,
                            entry_id=entry.id,
                            observed_alias=alias,
                            alias_key=alias_key,
                            created_at=now,
                            updated_at=now,
                        )
                    )
                session.flush()
                return self._entry_records(session, [entry])[0]
        except IntegrityError as exc:
            raise PersonalCorrectionConflictError(
                "an entry with the same normalized intended term already exists"
            ) from exc

    def update_entry(
        self,
        entry_id: str,
        *,
        expected_revision: int,
        intended_term: str,
        aliases: tuple[str, ...],
        applicability_context: str | None,
        enabled: bool,
    ) -> PersonalCorrectionEntryRecord:
        term, intended_key, validated_aliases, context = _validated_entry(
            intended_term, aliases, applicability_context
        )
        try:
            with self.database.session_factory.begin() as session:
                session.execute(text("BEGIN IMMEDIATE"))
                existing = session.scalar(
                    select(PersonalCorrectionEntry).where(
                        PersonalCorrectionEntry.id == entry_id,
                        PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                    )
                )
                linked_mapping = session.scalar(
                    select(PersonalCorrectionEpisodeMapping.id)
                    .where(
                        PersonalCorrectionEpisodeMapping.owner_id == LOCAL_OWNER_ID,
                        PersonalCorrectionEpisodeMapping.entry_id == entry_id,
                    )
                    .limit(1)
                )
                linked_event = session.scalar(
                    select(PersonalCorrectionEvent.id)
                    .where(
                        PersonalCorrectionEvent.owner_id == LOCAL_OWNER_ID,
                        PersonalCorrectionEvent.entry_id == entry_id,
                    )
                    .limit(1)
                )
                if existing is not None and (
                    existing.operation is not None or linked_mapping or linked_event
                ):
                    raise PersonalCorrectionConflictError("reviewed mapping cannot use legacy edit")
                now = utc_now()
                result = session.execute(
                    update(PersonalCorrectionEntry)
                    .where(
                        PersonalCorrectionEntry.id == entry_id,
                        PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                        PersonalCorrectionEntry.revision == expected_revision,
                    )
                    .values(
                        intended_term=term,
                        intended_key=intended_key,
                        applicability_context=context,
                        enabled=enabled,
                        revision=expected_revision + 1,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    entry_exists = session.scalar(
                        select(PersonalCorrectionEntry.id).where(
                            PersonalCorrectionEntry.id == entry_id,
                            PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                        )
                    )
                    if entry_exists is None:
                        raise PersonalCorrectionNotFoundError(entry_id)
                    raise PersonalCorrectionRevisionConflictError(entry_id)
                profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
                profile.authorization_generation += 1
                session.execute(
                    delete(PersonalCorrectionAlias).where(
                        PersonalCorrectionAlias.entry_id == entry_id,
                        PersonalCorrectionAlias.owner_id == LOCAL_OWNER_ID,
                    )
                )
                for alias, alias_key in validated_aliases:
                    session.add(
                        PersonalCorrectionAlias(
                            id=str(uuid4()),
                            owner_id=LOCAL_OWNER_ID,
                            entry_id=entry_id,
                            observed_alias=alias,
                            alias_key=alias_key,
                            created_at=now,
                            updated_at=now,
                        )
                    )
                session.flush()
                entry = session.scalar(
                    select(PersonalCorrectionEntry).where(
                        PersonalCorrectionEntry.id == entry_id,
                        PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                    )
                )
                assert entry is not None
                return self._entry_records(session, [entry])[0]
        except IntegrityError as exc:
            raise PersonalCorrectionConflictError(
                "an entry with the same normalized intended term already exists"
            ) from exc

    @staticmethod
    def _entry_records(session, entries) -> tuple[PersonalCorrectionEntryRecord, ...]:
        if not entries:
            return ()
        entry_ids = [entry.id for entry in entries]
        aliases = session.scalars(
            select(PersonalCorrectionAlias)
            .where(
                PersonalCorrectionAlias.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionAlias.entry_id.in_(entry_ids),
            )
            .order_by(PersonalCorrectionAlias.created_at, PersonalCorrectionAlias.id)
        ).all()
        alias_counts = Counter(
            alias.alias_key
            for alias in session.scalars(
                select(PersonalCorrectionAlias).where(
                    PersonalCorrectionAlias.owner_id == LOCAL_OWNER_ID
                )
            ).all()
        )
        aliases_by_entry: dict[str, list[PersonalCorrectionAliasRecord]] = {
            entry_id: [] for entry_id in entry_ids
        }
        for alias in aliases:
            aliases_by_entry[alias.entry_id].append(
                PersonalCorrectionAliasRecord(
                    id=alias.id,
                    observed_alias=alias.observed_alias,
                    ambiguous=alias_counts[alias.alias_key] > 1,
                    created_at=_utc(alias.created_at),
                    updated_at=_utc(alias.updated_at),
                )
            )
        return tuple(
            PersonalCorrectionEntryRecord(
                id=entry.id,
                intended_term=entry.intended_term,
                applicability_context=entry.applicability_context,
                enabled=entry.enabled,
                revision=entry.revision,
                created_at=_utc(entry.created_at),
                updated_at=_utc(entry.updated_at),
                aliases=tuple(aliases_by_entry[entry.id]),
                operation=entry.operation,
                reusable_before_text=entry.reusable_before_text,
            )
            for entry in entries
        )
