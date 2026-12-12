"""SQLAlchemy models for durable local configuration."""

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    system_text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class ActivePrompt(Base):
    __tablename__ = "active_prompt"
    __table_args__ = (CheckConstraint("id = 1", name="ck_active_prompt_singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    prompt_version_id: Mapped[int] = mapped_column(
        ForeignKey("prompt_versions.id", ondelete="RESTRICT"), nullable=False
    )
    activated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class SeedRelease(Base):
    __tablename__ = "seed_releases"

    release_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    prompt_version_id: Mapped[int] = mapped_column(
        ForeignKey("prompt_versions.id", ondelete="RESTRICT"), nullable=False
    )
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class ImportRun(Base):
    __tablename__ = "import_runs"
    __table_args__ = (CheckConstraint("id = 1", name="ck_import_runs_singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    source_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    preview_digest: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class Target(Base):
    __tablename__ = "targets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    application_name: Mapped[str] = mapped_column(String(80), nullable=False)
    application_bundle_id: Mapped[str] = mapped_column(String(255), nullable=False)
    icon: Mapped[str] = mapped_column(String(16), nullable=False)
    send_strategy: Mapped[str] = mapped_column(String(30), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class TargetOperationError(Base):
    __tablename__ = "target_operation_errors"

    target_id: Mapped[str] = mapped_column(
        ForeignKey("targets.id", ondelete="CASCADE"), primary_key=True
    )
    operation: Mapped[str] = mapped_column(String(30), primary_key=True)
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    message: Mapped[str] = mapped_column(String(300), nullable=False)
    retry_action: Mapped[str] = mapped_column(String(300), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class PersonalCorrectionProfile(Base):
    __tablename__ = "personal_correction_profiles"
    __table_args__ = (
        CheckConstraint("owner_id = 'local'", name="ck_pc_profiles_local_owner"),
        CheckConstraint("enabled IN (0, 1)", name="ck_pc_profiles_enabled"),
        CheckConstraint("authorization_generation >= 0", name="ck_pc_profiles_generation"),
    )

    owner_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    authorization_generation: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def _reject_control_characters(column: str) -> str:
    return (
        f"instr({column}, char(0)) = 0 AND "
        f"{column} NOT GLOB ('*[' || char(1) || '-' || char(31) || "
        "char(127) || '-' || char(159) || ']*')"
    )


class PersonalCorrectionEntry(Base):
    __tablename__ = "personal_correction_entries"
    __table_args__ = (
        CheckConstraint(
            "length(intended_term) BETWEEN 1 AND 200",
            name="ck_pc_entries_intended_term_length",
        ),
        CheckConstraint(
            _reject_control_characters("intended_term"),
            name="ck_pc_entries_intended_term_controls",
        ),
        CheckConstraint(
            _reject_control_characters("intended_key"),
            name="ck_pc_entries_intended_key_controls",
        ),
        CheckConstraint(
            "applicability_context IS NULL OR "
            "(length(applicability_context) BETWEEN 1 AND 500 "
            f"AND {_reject_control_characters('applicability_context')})",
            name="ck_pc_entries_context",
        ),
        CheckConstraint("enabled IN (0, 1)", name="ck_pc_entries_enabled"),
        CheckConstraint("revision > 0", name="ck_pc_entries_revision"),
        Index(
            "uq_pc_entries_legacy_key",
            "owner_id",
            "intended_key",
            unique=True,
            sqlite_where=text("operation IS NULL"),
        ),
        Index(
            "uq_pc_entries_mapping_identity",
            "owner_id",
            "operation",
            "before_key",
            "intended_key",
            text("coalesce(applicability_context, '')"),
            unique=True,
            sqlite_where=text("operation IS NOT NULL"),
        ),
        UniqueConstraint("id", "owner_id", name="uq_pc_entries_id_owner"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(
        ForeignKey("personal_correction_profiles.owner_id", ondelete="CASCADE"), nullable=False
    )
    intended_term: Mapped[str] = mapped_column(Text, nullable=False)
    intended_key: Mapped[str] = mapped_column(Text, nullable=False)
    operation: Mapped[str | None] = mapped_column(String(20))
    reusable_before_text: Mapped[str | None] = mapped_column(Text)
    before_key: Mapped[str | None] = mapped_column(Text)
    applicability_context: Mapped[str | None] = mapped_column(Text)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PersonalCorrectionAlias(Base):
    __tablename__ = "personal_correction_aliases"
    __table_args__ = (
        ForeignKeyConstraint(
            ["entry_id", "owner_id"],
            ["personal_correction_entries.id", "personal_correction_entries.owner_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "length(observed_alias) BETWEEN 1 AND 200",
            name="ck_pc_aliases_observed_alias_length",
        ),
        CheckConstraint(
            _reject_control_characters("observed_alias"),
            name="ck_pc_aliases_observed_alias_controls",
        ),
        CheckConstraint(
            _reject_control_characters("alias_key"),
            name="ck_pc_aliases_alias_key_controls",
        ),
        UniqueConstraint("owner_id", "entry_id", "alias_key", name="uq_pc_aliases_owner_entry_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(20), nullable=False)
    entry_id: Mapped[str] = mapped_column(String(36), nullable=False)
    observed_alias: Mapped[str] = mapped_column(Text, nullable=False)
    alias_key: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PersonalCorrectionEpisode(Base):
    __tablename__ = "personal_correction_episodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(20), nullable=False)
    approval_id: Mapped[str] = mapped_column(String(36), nullable=False)
    observed_sentence: Mapped[str | None] = mapped_column(Text)
    intended_sentence: Mapped[str | None] = mapped_column(Text)
    source_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    prompt_version_id: Mapped[int | None] = mapped_column(Integer)
    correction_contract_version: Mapped[str] = mapped_column(String(40), nullable=False)
    review_id: Mapped[str | None] = mapped_column(Text)
    source_kind: Mapped[str | None] = mapped_column(Text)
    application_instance_id: Mapped[str | None] = mapped_column(Text)
    authorization_generation: Mapped[int | None] = mapped_column(Integer)
    passage_id: Mapped[str | None] = mapped_column(Text)
    draft_revision: Mapped[int | None] = mapped_column(Integer)
    selection_start: Mapped[int | None] = mapped_column(Integer)
    selection_end: Mapped[int | None] = mapped_column(Integer)
    prepared_id: Mapped[str | None] = mapped_column(Text)
    prepared_generation: Mapped[int | None] = mapped_column(Integer)
    confirmation_id: Mapped[str | None] = mapped_column(Text)
    applicability_context: Mapped[str | None] = mapped_column(Text)
    original_text: Mapped[str | None] = mapped_column(Text)
    original_revision: Mapped[int | None] = mapped_column(Integer)
    prepared_revision: Mapped[int | None] = mapped_column(Integer)
    base_kind: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PersonalCorrectionEpisodeMapping(Base):
    __tablename__ = "personal_correction_episode_mappings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(20), nullable=False)
    episode_id: Mapped[str] = mapped_column(String(36), nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    operation: Mapped[str] = mapped_column(String(20), nullable=False)
    observed_text: Mapped[str] = mapped_column(Text, nullable=False)
    intended_text: Mapped[str] = mapped_column(Text, nullable=False)
    entry_id: Mapped[str] = mapped_column(String(36), nullable=False)
    alias_id: Mapped[str] = mapped_column(String(36), nullable=False)
    before_change_start: Mapped[int | None] = mapped_column(Integer)
    before_change_end: Mapped[int | None] = mapped_column(Integer)
    after_change_start: Mapped[int | None] = mapped_column(Integer)
    after_change_end: Mapped[int | None] = mapped_column(Integer)
    source_start: Mapped[int | None] = mapped_column(Integer)
    source_end: Mapped[int | None] = mapped_column(Integer)
    applicability_context: Mapped[str | None] = mapped_column(Text)
    occurrences_json: Mapped[str | None] = mapped_column(Text)
    saved_entry_revision: Mapped[int | None] = mapped_column(Integer)
    replacement_json: Mapped[str | None] = mapped_column(Text)


class PersonalCorrectionEvent(Base):
    __tablename__ = "personal_correction_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(String(20), nullable=False)
    entry_id: Mapped[str] = mapped_column(String(36), nullable=False)
    alias_id: Mapped[str] = mapped_column(String(36), nullable=False)
    episode_id: Mapped[str | None] = mapped_column(String(36))
    use_id: Mapped[str] = mapped_column(String(36), nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PersonalCorrectionDeletionMarker(Base):
    __tablename__ = "personal_correction_deletion_markers"
    __table_args__ = (
        CheckConstraint("length(operation_id) = 36", name="ck_pc_marker_operation"),
        CheckConstraint("length(lineage_id) = 36", name="ck_pc_marker_lineage"),
        CheckConstraint("sequence BETWEEN 1 AND 9007199254740991", name="ck_pc_marker_sequence"),
        CheckConstraint(
            "required_generation BETWEEN 1 AND 9007199254740991", name="ck_pc_marker_generation"
        ),
    )

    operation_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    lineage_id: Mapped[str] = mapped_column(String(36), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    required_generation: Mapped[int] = mapped_column(Integer, nullable=False)
