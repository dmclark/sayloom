"""Bounded v3 Prepared approvals, historical receipts and named replacements.

No candidate cache, full Prepared archive or server-issued review authority lives here.
Prepared occurrence coordinates are explicitly client-declared historical metadata.
"""

import json
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import Field, field_validator, model_validator
from sqlalchemy import select, text, tuple_

from local_text.correction_alignment import comparison_work
from local_text.correction_evidence import (
    CodepointRange,
    CorrectionEvidence,
    CorrectionOccurrence,
    Counter,
    EvidenceModel,
    ReviewBinding,
    _overlaps,
    validate_occurrence_mapping,
)
from local_text.models import (
    PersonalCorrectionAlias,
    PersonalCorrectionEntry,
    PersonalCorrectionEpisode,
    PersonalCorrectionEpisodeMapping,
    PersonalCorrectionEvent,
    PersonalCorrectionProfile,
    utc_now,
)
from local_text.personal_corrections import (
    LOCAL_OWNER_ID,
    ApprovalSpan,
    PersonalCorrectionError,
    ReviewedMapping,
    _bounded_optional_text,
    _utc,
    _validated_text,
    normalize_correction_text,
)

EntryRevision = Annotated[int, Field(ge=1, le=2**53 - 1)]
WIRE_LIMIT = 4_194_304
ENVELOPE_LIMIT = 524_288


class PreparedConflict(PersonalCorrectionError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def strict_json_object(value):
    def unique_object(pairs):
        result = {}
        for key, item in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = item
        return result

    def invalid_constant(value):
        raise ValueError("invalid JSON constant")

    result = json.loads(value, object_pairs_hook=unique_object, parse_constant=invalid_constant)
    if not isinstance(result, dict):
        raise ValueError("invalid JSON object")
    return result


def check_envelope(value):
    envelope = dict(value)
    for field in ("original_text", "starting_prepared_text", "current_prepared_text"):
        if field in envelope:
            envelope[field] = ""
    if (
        len(json.dumps(envelope, ensure_ascii=True, separators=(",", ":")).encode())
        > ENVELOPE_LIMIT
    ):
        raise ValueError("invalid review envelope")


class PreparedCandidateRequest(CorrectionEvidence):
    correction_contract_version: Literal["personal-correction-v3"]


class SavedOccurrence(EvidenceModel):
    occurrence_id: str
    source_layer: Literal["original", "starting_prepared", "accepted_source"]
    source_revision: Counter
    source_range: CodepointRange
    current_range: CodepointRange
    provenance: Literal["manual", "generated", "accepted_suggestion", "mixed"]
    intent: Literal["recognition"]
    generation_request_id: str | None = None
    finding_id: str | None = None
    alternative_id: str | None = None


class ConfirmedOld(EvidenceModel):
    operation: Literal["replacement", "addition", "removal"]
    reusable_before_text: str = Field(min_length=1, max_length=200)
    reusable_intended_text: str = Field(min_length=1, max_length=200)
    applicability_context: str | None = Field(default=None, max_length=500)
    enabled: bool

    @field_validator("reusable_before_text", "reusable_intended_text")
    @classmethod
    def valid_phrase(cls, value):
        return _validated_text(value, maximum=200, field="phrase")

    @field_validator("applicability_context")
    @classmethod
    def valid_context(cls, value):
        return _bounded_optional_text(value, field="restriction")


class NamedReplacement(EvidenceModel):
    replace_entry_id: str
    expected_entry_revision: EntryRevision
    confirmed_old: ConfirmedOld

    @field_validator("replace_entry_id")
    @classmethod
    def canonical_id(cls, value):
        return ReviewBinding.canonical_id(value)


class PreparedMapping(EvidenceModel):
    operation: Literal["replacement", "addition", "removal"]
    reusable_before_text: str = Field(min_length=1, max_length=200)
    reusable_intended_text: str = Field(min_length=1, max_length=200)
    before_change_span: ApprovalSpan
    after_change_span: ApprovalSpan
    applicability_context: str | None = Field(default=None, max_length=500)
    occurrences: tuple[SavedOccurrence, ...] = Field(min_length=1, max_length=64, strict=False)
    replacement: NamedReplacement | None = None

    @field_validator("applicability_context")
    @classmethod
    def valid_context(cls, value):
        return _bounded_optional_text(value, field="restriction")

    def reviewed(self):
        return ReviewedMapping.model_validate(
            self.model_dump(
                include={
                    "operation",
                    "reusable_before_text",
                    "reusable_intended_text",
                    "before_change_span",
                    "after_change_span",
                }
            )
        )


class PreparedApproval(EvidenceModel):
    approval_id: str
    correction_contract_version: Literal["personal-correction-v3"]
    source_mode: Literal["user_confirmed"]
    application_instance_id: str
    expected_authorization_generation: Counter
    binding: ReviewBinding
    original_text: str = Field(max_length=100_000)
    observed_sentence: str | None = Field(default=None, max_length=500)
    intended_sentence: str | None = Field(default=None, max_length=500)
    mappings: tuple[PreparedMapping, ...] = Field(min_length=1, max_length=20, strict=False)

    @field_validator("approval_id", "application_instance_id")
    @classmethod
    def canonical_id(cls, value):
        return ReviewBinding.canonical_id(value)

    @field_validator("original_text")
    @classmethod
    def valid_original(cls, value):
        return CorrectionEvidence.valid_text(value)

    @field_validator("observed_sentence", "intended_sentence")
    @classmethod
    def valid_sentence(cls, value):
        if value is not None:
            _bounded_optional_text(value, field="sentence")
        return value

    @model_validator(mode="wrap")
    @classmethod
    def budget(cls, value, handler):
        with comparison_work():
            return handler(value)

    @model_validator(mode="after")
    def validate_approval(self):
        check_envelope(self.model_dump(mode="json"))
        occurrences = [o for m in self.mappings for o in m.occurrences]
        if len(occurrences) > 64 or len({o.occurrence_id for o in occurrences}) != len(occurrences):
            raise ValueError("invalid occurrence grouping")
        identities = [
            (
                m.operation,
                normalize_correction_text(m.reusable_before_text),
                normalize_correction_text(m.reusable_intended_text),
                m.applicability_context,
            )
            for m in self.mappings
        ]
        # Both exact duplicates (must group) and normalized display choices need review.
        if len(set(identities)) != len(identities):
            raise ValueError("equivalent mappings require explicit representation")
        for mapping in self.mappings:
            reviewed = mapping.reviewed()
            for occurrence in mapping.occurrences:
                source = occurrence.model_dump()
                source["accepted_source_text"] = (
                    mapping.reusable_before_text
                    if occurrence.source_layer == "accepted_source"
                    else None
                )
                checked = CorrectionOccurrence.model_validate(source)
                validate_occurrence_mapping(reviewed, checked, original_text=self.original_text)
                if (
                    (
                        occurrence.source_layer == "original"
                        and (
                            occurrence.source_revision != self.binding.original_revision
                            or self.binding.base_kind != "generated"
                        )
                    )
                    or (
                        occurrence.source_layer == "starting_prepared"
                        and (occurrence.source_revision != 0 or self.binding.prepared_revision == 0)
                    )
                    or (
                        occurrence.source_layer == "accepted_source"
                        and (occurrence.source_revision >= self.binding.prepared_revision)
                    )
                ):
                    raise ValueError("invalid source revision")
                # Anchors cannot overlap any other selected change (including insertion points).
                for other_mapping in self.mappings:
                    for other in other_mapping.occurrences:
                        if other is occurrence:
                            continue
                        for layer, span in (
                            ("source", other_mapping.before_change_span),
                            ("current", other_mapping.after_change_span),
                        ):
                            if layer == "source" and (
                                occurrence.source_layer != other.source_layer
                                or occurrence.source_revision != other.source_revision
                            ):
                                continue
                            region = getattr(occurrence, layer + "_range")
                            changed = getattr(other, layer + "_range")
                            if _overlaps(
                                region,
                                CodepointRange(
                                    start=changed.start + span.start, end=changed.start + span.end
                                ),
                            ):
                                raise ValueError("phrase crosses another selected change")
        return self


@comparison_work()
def approve_prepared(store, approval):
    # Validate inside the reservation, even for unchecked model_construct callers.
    with store.database.session_factory.begin() as session:
        session.execute(text("BEGIN IMMEDIATE"))
        approval = PreparedApproval.model_validate(
            approval if isinstance(approval, dict) else approval.model_dump(warnings=False)
        )
        submitted = approval.model_dump(mode="json")
        existing = session.scalar(
            select(PersonalCorrectionEpisode).where(
                PersonalCorrectionEpisode.owner_id == LOCAL_OWNER_ID,
                PersonalCorrectionEpisode.approval_id == approval.approval_id,
            )
        )
        if existing:
            if existing.correction_contract_version != "personal-correction-v3":
                raise PreparedConflict("approval_payload_changed")
            receipt = store._reviewed_receipt(session, existing)
            historical = receipt["approval"] if receipt else {}
            canonical = {key: historical.get(key) for key in submitted}
            canonical["mappings"] = [
                {key: m[key] for key in PreparedMapping.model_fields}
                for m in historical.get("mappings", [])
            ]
            if canonical != submitted:
                raise PreparedConflict("approval_payload_changed")
            return receipt, False
        if approval.application_instance_id != store.application_instance_id:
            raise PreparedConflict("authorization_changed")
        profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
        generation = profile.authorization_generation if profile else 0
        if generation != approval.expected_authorization_generation:
            raise PreparedConflict("authorization_changed")
        targets = [m.replacement.replace_entry_id for m in approval.mappings if m.replacement]
        if len(set(targets)) != len(targets):
            raise PreparedConflict("replacement_conflict")
        now = utc_now()
        if profile is None:
            profile = PersonalCorrectionProfile(
                owner_id=LOCAL_OWNER_ID,
                enabled=True,
                authorization_generation=0,
                created_at=now,
                updated_at=now,
            )
            session.add(profile)
            session.flush()
        replacing = any(m.replacement for m in approval.mappings)
        if replacing and generation == 2**53 - 1:
            raise PreparedConflict("authorization_changed")
        episode = PersonalCorrectionEpisode(
            id=str(uuid4()),
            owner_id=LOCAL_OWNER_ID,
            approval_id=approval.approval_id,
            correction_contract_version=approval.correction_contract_version,
            source_mode=approval.source_mode,
            original_text=approval.original_text,
            application_instance_id=approval.application_instance_id,
            authorization_generation=generation,
            observed_sentence=approval.observed_sentence,
            intended_sentence=approval.intended_sentence,
            created_at=now,
            **approval.binding.model_dump(),
        )
        session.add(episode)
        session.flush()
        # Reject collisions against the pre-transaction identities too, not a vacated
        # identity from an earlier replacement in the same batch.
        plans = []
        for mapping in approval.mappings:
            before_key = normalize_correction_text(mapping.reusable_before_text)
            intended_key = normalize_correction_text(mapping.reusable_intended_text)
            equivalent = session.scalar(
                select(PersonalCorrectionEntry).where(
                    PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                    PersonalCorrectionEntry.operation == mapping.operation,
                    PersonalCorrectionEntry.before_key == before_key,
                    PersonalCorrectionEntry.intended_key == intended_key,
                    PersonalCorrectionEntry.applicability_context == mapping.applicability_context,
                )
            )
            entry = equivalent
            alias = None
            if mapping.replacement:
                replacement = mapping.replacement
                entry = session.scalar(
                    select(PersonalCorrectionEntry).where(
                        PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
                        PersonalCorrectionEntry.id == replacement.replace_entry_id,
                    )
                )
                if entry is None or (
                    entry.revision != replacement.expected_entry_revision
                    or entry.revision == 2**53 - 1
                    or {
                        key: getattr(
                            entry,
                            {
                                "reusable_intended_text": "intended_term",
                            }.get(key, key),
                        )
                        for key in ConfirmedOld.model_fields
                    }
                    != replacement.confirmed_old.model_dump()
                    or (equivalent is not None and equivalent.id != entry.id)
                ):
                    raise PreparedConflict("replacement_conflict")
            if entry is not None:
                aliases = session.scalars(
                    select(PersonalCorrectionAlias).where(
                        PersonalCorrectionAlias.owner_id == LOCAL_OWNER_ID,
                        PersonalCorrectionAlias.entry_id == entry.id,
                    )
                ).all()
                if len(aliases) != 1:
                    raise PreparedConflict("replacement_conflict")
                alias = aliases[0]
                if alias.alias_key != entry.before_key:
                    raise PreparedConflict("replacement_conflict")
            plans.append((mapping, entry, alias, before_key, intended_key))
        # A new/equivalent reference cannot silently refer to a simultaneously replaced entry.
        targets = {m.replacement.replace_entry_id for m in approval.mappings if m.replacement}
        if any(e is not None and not m.replacement and e.id in targets for m, e, *_ in plans):
            raise PreparedConflict("replacement_conflict")
        for ordinal, (mapping, entry, alias, before_key, intended_key) in enumerate(plans, 1):
            if entry is None:
                entry = PersonalCorrectionEntry(
                    id=str(uuid4()),
                    owner_id=LOCAL_OWNER_ID,
                    enabled=True,
                    revision=1,
                    created_at=now,
                    updated_at=now,
                )
                session.add(entry)
            new_alias = alias is None
            if new_alias:
                alias = PersonalCorrectionAlias(
                    id=str(uuid4()),
                    owner_id=LOCAL_OWNER_ID,
                    entry_id=entry.id,
                    created_at=now,
                    updated_at=now,
                )
            if mapping.replacement or entry.operation is None:
                entry.operation = mapping.operation
                entry.reusable_before_text = mapping.reusable_before_text
                entry.before_key = before_key
                entry.intended_term = mapping.reusable_intended_text
                entry.intended_key = intended_key
                entry.applicability_context = mapping.applicability_context
                entry.updated_at = now
                alias.observed_alias = mapping.reusable_before_text
                alias.alias_key = before_key
                alias.updated_at = now
                if mapping.replacement:
                    entry.revision += 1
            # The history models deliberately have no ORM relationships. Flush the
            # parent before adding its new alias, as in the existing entry writer.
            session.flush()
            if new_alias:
                session.add(alias)
            session.flush()
            session.add(
                PersonalCorrectionEpisodeMapping(
                    id=str(uuid4()),
                    owner_id=LOCAL_OWNER_ID,
                    episode_id=episode.id,
                    ordinal=ordinal,
                    operation=mapping.operation,
                    observed_text=mapping.reusable_before_text,
                    intended_text=mapping.reusable_intended_text,
                    before_change_start=mapping.before_change_span.start,
                    before_change_end=mapping.before_change_span.end,
                    after_change_start=mapping.after_change_span.start,
                    after_change_end=mapping.after_change_span.end,
                    applicability_context=mapping.applicability_context,
                    occurrences_json=json.dumps([o.model_dump() for o in mapping.occurrences]),
                    replacement_json=(
                        mapping.replacement.model_dump_json() if mapping.replacement else None
                    ),
                    saved_entry_revision=entry.revision,
                    entry_id=entry.id,
                    alias_id=alias.id,
                )
            )
            session.add(
                PersonalCorrectionEvent(
                    owner_id=LOCAL_OWNER_ID,
                    entry_id=entry.id,
                    alias_id=alias.id,
                    episode_id=episode.id,
                    use_id=approval.approval_id,
                    event_type="alias_observed",
                    occurred_at=now,
                )
            )
            session.flush()
        if replacing:
            profile.authorization_generation += 1
            profile.updated_at = now
        session.flush()
        return prepared_receipt(store, session, episode), True


def prepared_receipt(store, session, episode):
    mappings = session.scalars(
        select(PersonalCorrectionEpisodeMapping)
        .where(
            PersonalCorrectionEpisodeMapping.owner_id == LOCAL_OWNER_ID,
            PersonalCorrectionEpisodeMapping.episode_id == episode.id,
        )
        .order_by(PersonalCorrectionEpisodeMapping.ordinal)
    ).all()
    entries = session.scalars(
        select(PersonalCorrectionEntry)
        .where(
            PersonalCorrectionEntry.owner_id == LOCAL_OWNER_ID,
            PersonalCorrectionEntry.id.in_([m.entry_id for m in mappings]),
        )
        .order_by(PersonalCorrectionEntry.created_at, PersonalCorrectionEntry.id)
    ).all()
    profile = session.get(PersonalCorrectionProfile, LOCAL_OWNER_ID)
    return {
        "receipt_version": "personal-correction-receipt-v3",
        "approval": {
            "approval_id": episode.approval_id,
            "correction_contract_version": episode.correction_contract_version,
            "source_mode": episode.source_mode,
            "application_instance_id": episode.application_instance_id,
            "expected_authorization_generation": episode.authorization_generation,
            "binding": {key: getattr(episode, key) for key in ReviewBinding.model_fields},
            "original_text": episode.original_text,
            "observed_sentence": episode.observed_sentence,
            "intended_sentence": episode.intended_sentence,
            "id": episode.id,
            "created_at": _utc(episode.created_at),
            "mappings": [
                {
                    "operation": m.operation,
                    "reusable_before_text": m.observed_text,
                    "reusable_intended_text": m.intended_text,
                    "before_change_span": {
                        "start": m.before_change_start,
                        "end": m.before_change_end,
                    },
                    "after_change_span": {"start": m.after_change_start, "end": m.after_change_end},
                    "applicability_context": m.applicability_context,
                    "occurrences": json.loads(m.occurrences_json),
                    "replacement": json.loads(m.replacement_json) if m.replacement_json else None,
                    "ordinal": m.ordinal,
                    "entry_id": m.entry_id,
                    "alias_id": m.alias_id,
                    "saved_entry_revision": m.saved_entry_revision,
                }
                for m in mappings
            ],
        },
        "profile": {
            "enabled": profile.enabled if profile else False,
            "authorization_generation": profile.authorization_generation if profile else 0,
        },
        "corrections": [asdict(record) for record in store._entry_records(session, entries)],
    }


class RecentCursor(EvidenceModel):
    created_at: str = Field(max_length=40)
    episode_id: str

    @model_validator(mode="after")
    def canonical(self):
        if str(UUID(self.episode_id)) != self.episode_id:
            raise ValueError("invalid cursor")
        value = datetime.fromisoformat(self.created_at)
        if value.tzinfo != UTC or value.isoformat() != self.created_at:
            raise ValueError("invalid cursor")
        return self


def recent_approvals(store, *, limit=20, cursor=None):
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("invalid recent limit")
    if cursor is not None and (not isinstance(cursor, str) or len(cursor) > 256):
        raise ValueError("invalid cursor")
    boundary = (
        RecentCursor.model_validate(strict_json_object(cursor)) if cursor is not None else None
    )
    with store.database.session_factory() as session:
        session.execute(text("BEGIN"))
        query = select(PersonalCorrectionEpisode).where(
            PersonalCorrectionEpisode.owner_id == LOCAL_OWNER_ID,
        )
        if boundary:
            query = query.where(
                tuple_(
                    PersonalCorrectionEpisode.created_at,
                    PersonalCorrectionEpisode.id,
                )
                < (datetime.fromisoformat(boundary.created_at), boundary.episode_id)
            )
        episodes = session.scalars(
            query.order_by(
                PersonalCorrectionEpisode.created_at.desc(),
                PersonalCorrectionEpisode.id.desc(),
            ).limit(limit + 1)
        ).all()
        items = []
        for episode in episodes[:limit]:
            ordinals = session.scalars(
                select(PersonalCorrectionEpisodeMapping.ordinal).where(
                    PersonalCorrectionEpisodeMapping.owner_id == LOCAL_OWNER_ID,
                    PersonalCorrectionEpisodeMapping.episode_id == episode.id,
                )
            ).all()
            items.append(
                {
                    "episode_id": episode.id,
                    "approval_id": episode.approval_id,
                    "created_at": _utc(episode.created_at),
                    "correction_contract_version": episode.correction_contract_version,
                    "mapping_count": len(ordinals),
                    "snapshot_available": episode.original_text is not None,
                }
            )
        next_cursor = None
        if len(episodes) > limit:
            last = episodes[limit - 1]
            next_cursor = RecentCursor(
                created_at=_utc(last.created_at).isoformat(),
                episode_id=last.id,
            ).model_dump_json()
        return {"episodes": items, "next_cursor": next_cursor}
