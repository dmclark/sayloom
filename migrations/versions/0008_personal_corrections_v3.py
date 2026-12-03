"""Add whole Original and bounded Prepared approval history without converting v2."""

import sqlalchemy as sa
from alembic import op

revision = "0008_personal_corrections_v3"
down_revision = "0007_personal_corrections_v2"
branch_labels = None
depends_on = None

EPISODE_COLUMNS = {
    "original_text": sa.Text,
    "original_revision": sa.Integer,
    "prepared_revision": sa.Integer,
    "base_kind": sa.Text,
}
MAPPING_COLUMNS = {
    "applicability_context": sa.Text,
    "occurrences_json": sa.Text,
    "saved_entry_revision": sa.Integer,
    "replacement_json": sa.Text,
}
MAX_COUNTER = 2**53 - 1


def _bounded_text(column, maximum, minimum=1):
    return (
        f"length({column}) BETWEEN {minimum} AND {maximum} AND "
        f"instr({column}, char(0)) = 0 AND "
        f"{column} NOT GLOB ('*[' || char(1) || '-' || char(31) || "
        "char(127) || '-' || char(159) || ']*')"
    )


def _reserve():
    connection = op.get_bind()
    if not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
    return connection


def _immutable(versions):
    op.execute(
        sa.text(
            "CREATE TRIGGER pc_v2_episode_immutable BEFORE UPDATE ON personal_correction_episodes "
            f"WHEN OLD.correction_contract_version IN ({versions}) OR "
            f"NEW.correction_contract_version IN ({versions}) "
            "BEGIN SELECT RAISE(ABORT, 'immutable Personal Correction approval'); END"
        )
    )
    op.execute(
        sa.text(
            "CREATE TRIGGER pc_v2_mapping_immutable BEFORE UPDATE ON "
            "personal_correction_episode_mappings WHEN EXISTS (SELECT 1 FROM "
            "personal_correction_episodes WHERE ((id = OLD.episode_id AND owner_id = OLD.owner_id) "
            "OR (id = NEW.episode_id AND owner_id = NEW.owner_id)) "
            f"AND correction_contract_version IN ({versions})) "
            "BEGIN SELECT RAISE(ABORT, 'immutable Personal Correction approval'); END"
        )
    )


def upgrade():
    _reserve()
    # Reflection preserves unknown legacy columns. Do not rebuild entries/aliases/events.
    # Drop the referencing triggers only for the transactional episode-table rebuild.
    for name in ("pc_v2_episode_immutable", "pc_v2_mapping_immutable", "pc_v2_mapping_binding"):
        op.execute(sa.text(f"DROP TRIGGER {name}"))
    with op.batch_alter_table("personal_correction_episodes") as batch:
        batch.drop_constraint("ck_pc_episodes_contract_version", type_="check")
        for field in ("observed_sentence", "intended_sentence"):
            batch.drop_constraint(f"ck_pc_episodes_{field}", type_="check")
            batch.create_check_constraint(
                f"ck_pc_episodes_{field}",
                f"{field} IS NULL OR ("
                + _bounded_text(field, 500, 0)
                + f" AND (correction_contract_version = 'personal-correction-v3' "
                f"OR length({field}) > 0))",
            )
        for name, kind in EPISODE_COLUMNS.items():
            batch.add_column(sa.Column(name, kind(), nullable=True))
        batch.create_check_constraint(
            "ck_pc_episodes_contract_version",
            "correction_contract_version IN ('personal-correction-v1', "
            "'personal-correction-v2', 'personal-correction-v3')",
        )
        required = [
            "source_mode = 'user_confirmed'",
            "prompt_version_id IS NULL",
            "original_text IS NOT NULL",
            "length(original_text) <= 100000",
            "review_id IS NOT NULL",
            "length(review_id) = 36",
            "passage_id IS NOT NULL",
            "length(passage_id) = 36",
            "prepared_id IS NOT NULL",
            "length(prepared_id) = 36",
            "application_instance_id IS NOT NULL",
            "length(application_instance_id) = 36",
            "base_kind IS NOT NULL",
            "base_kind IN ('generated', 'original_seed')",
            "source_kind IS NULL",
            "draft_revision IS NULL",
            "selection_start IS NULL",
            "selection_end IS NULL",
            "confirmation_id IS NULL",
            "applicability_context IS NULL",
        ]
        for name in (
            "original_revision",
            "prepared_generation",
            "prepared_revision",
            "authorization_generation",
        ):
            required.extend([f"{name} IS NOT NULL", f"{name} BETWEEN 0 AND {MAX_COUNTER}"])
        batch.create_check_constraint(
            "ck_pc_episodes_v3_binding",
            "correction_contract_version != 'personal-correction-v3' OR ("
            + " AND ".join(required)
            + ")",
        )
    for name, kind in MAPPING_COLUMNS.items():
        op.add_column(
            "personal_correction_episode_mappings", sa.Column(name, kind(), nullable=True)
        )
    _immutable("'personal-correction-v2', 'personal-correction-v3'")
    op.execute(
        sa.text(
            "CREATE TRIGGER pc_v2_mapping_binding BEFORE INSERT ON "
            "personal_correction_episode_mappings WHEN EXISTS (SELECT 1 FROM "
            "personal_correction_episodes WHERE id = NEW.episode_id AND owner_id = NEW.owner_id "
            "AND correction_contract_version = 'personal-correction-v2' AND "
            "(NEW.before_change_start IS NULL OR NEW.ordinal > 20 OR "
            "(source_kind = 'original_selection' AND NEW.source_start IS NULL) OR "
            "(source_kind = 'manual_prepared' AND NEW.source_start IS NOT NULL))) "
            "BEGIN SELECT RAISE(ABORT, 'invalid Personal Correction binding'); END"
        )
    )
    # CASE guards malformed JSON before any JSON functions inspect its contents.
    op.execute(
        sa.text(
            "CREATE TRIGGER pc_v3_mapping_binding BEFORE INSERT ON "
            "personal_correction_episode_mappings WHEN EXISTS (SELECT 1 FROM "
            "personal_correction_episodes WHERE id = NEW.episode_id AND owner_id = NEW.owner_id "
            "AND correction_contract_version = 'personal-correction-v3') AND ("
            "NEW.ordinal NOT BETWEEN 1 AND 20 OR NEW.before_change_start IS NULL OR "
            "NEW.source_start IS NOT NULL OR NEW.source_end IS NOT NULL OR "
            "NEW.saved_entry_revision IS NULL OR "
            f"NEW.saved_entry_revision NOT BETWEEN 1 AND {MAX_COUNTER} OR "
            "(NEW.applicability_context IS NOT NULL AND "
            "NOT (" + _bounded_text("NEW.applicability_context", 500) + ")) OR "
            "NOT EXISTS (SELECT 1 FROM personal_correction_aliases WHERE "
            "id = NEW.alias_id AND owner_id = NEW.owner_id AND entry_id = NEW.entry_id) OR "
            "CASE WHEN json_valid(NEW.occurrences_json) THEN "
            "json_type(NEW.occurrences_json) != 'array' OR "
            "json_array_length(NEW.occurrences_json) NOT BETWEEN 1 AND 64 OR EXISTS ("
            "SELECT 1 FROM json_each(NEW.occurrences_json) AS occurrence WHERE "
            "occurrence.type != 'object' OR "
            "coalesce(json_type(occurrence.value, '$.occurrence_id'), '') != 'text' OR "
            "length(json_extract(occurrence.value, '$.occurrence_id')) != 36 OR "
            + " OR ".join(
                f"coalesce(json_type(occurrence.value, '$.{field}'), 'null') "
                "NOT IN ('null', 'text') OR "
                f"(json_type(occurrence.value, '$.{field}') = 'text' AND "
                f"length(json_extract(occurrence.value, '$.{field}')) != 36)"
                for field in ("generation_request_id", "finding_id", "alternative_id")
            )
            + " OR (json_extract(occurrence.value, '$.finding_id') IS NULL) != "
            "(json_extract(occurrence.value, '$.alternative_id') IS NULL) OR "
            "(json_extract(occurrence.value, '$.source_layer') = 'accepted_source' AND "
            "json_extract(occurrence.value, '$.finding_id') IS NULL) OR "
            "coalesce(json_extract(occurrence.value, '$.source_layer'), '') NOT IN "
            "('original', 'starting_prepared', 'accepted_source') OR "
            "coalesce(json_extract(occurrence.value, '$.provenance'), '') NOT IN "
            "('manual', 'generated', 'accepted_suggestion', 'mixed') OR "
            "coalesce(json_extract(occurrence.value, '$.intent'), '') != 'recognition' OR "
            "coalesce(json_type(occurrence.value, '$.source_revision'), '') != 'integer' OR "
            "json_extract(occurrence.value, '$.source_revision') "
            f"NOT BETWEEN 0 AND {MAX_COUNTER} OR "
            "json_extract(occurrence.value, '$.source_range.start') > "
            "json_extract(occurrence.value, '$.source_range.end') OR "
            "json_extract(occurrence.value, '$.current_range.start') > "
            "json_extract(occurrence.value, '$.current_range.end') OR "
            + " OR ".join(
                f"coalesce(json_type(occurrence.value, '$.{layer}_range.{edge}'), '') "
                "!= 'integer' OR "
                f"json_extract(occurrence.value, '$.{layer}_range.{edge}') NOT BETWEEN 0 AND 100000"
                for layer in ("source", "current")
                for edge in ("start", "end")
            )
            + ") ELSE 1 END OR "
            "(NEW.replacement_json IS NOT NULL AND CASE WHEN json_valid(NEW.replacement_json) "
            "THEN json_type(NEW.replacement_json) != 'object' OR "
            "coalesce(json_type(NEW.replacement_json, '$.replace_entry_id'), '') != 'text' OR "
            "length(json_extract(NEW.replacement_json, '$.replace_entry_id')) != 36 OR "
            "coalesce(json_type(NEW.replacement_json, '$.expected_entry_revision'), '') "
            "!= 'integer' OR "
            f"json_extract(NEW.replacement_json, '$.expected_entry_revision') "
            f"NOT BETWEEN 1 AND {MAX_COUNTER} OR "
            "coalesce(json_type(NEW.replacement_json, '$.confirmed_old'), '') != 'object' OR "
            "coalesce(json_extract(NEW.replacement_json, '$.confirmed_old.operation'), '') "
            "NOT IN ('replacement', 'addition', 'removal') OR "
            "coalesce(json_type(NEW.replacement_json, '$.confirmed_old.enabled'), '') "
            "NOT IN ('true', 'false') OR "
            + " OR ".join(
                f"coalesce(json_type(NEW.replacement_json, '$.confirmed_old.{field}'), '') "
                "!= 'text' OR NOT ("
                + _bounded_text(
                    f"json_extract(NEW.replacement_json, '$.confirmed_old.{field}')", 200
                )
                + ")"
                for field in ("reusable_before_text", "reusable_intended_text")
            )
            + " OR coalesce(json_type(NEW.replacement_json, "
            "'$.confirmed_old.applicability_context'), 'null') NOT IN ('null', 'text') OR "
            "(json_type(NEW.replacement_json, '$.confirmed_old.applicability_context') "
            "= 'text' AND NOT ("
            + _bounded_text(
                "json_extract(NEW.replacement_json, '$.confirmed_old.applicability_context')", 500
            )
            + ")) ELSE 1 END)) "
            "BEGIN SELECT RAISE(ABORT, 'invalid Personal Correction v3 binding'); END"
        )
    )


def downgrade():
    connection = _reserve()
    episode_metadata = " OR ".join(f"{name} IS NOT NULL" for name in EPISODE_COLUMNS)
    mapping_metadata = " OR ".join(f"{name} IS NOT NULL" for name in MAPPING_COLUMNS)
    if connection.execute(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM personal_correction_episodes WHERE "
            f"correction_contract_version = 'personal-correction-v3' OR {episode_metadata}) OR "
            f"EXISTS (SELECT 1 FROM personal_correction_episode_mappings WHERE {mapping_metadata})"
        )
    ).scalar_one():
        raise RuntimeError(
            "cannot downgrade: v3 approval metadata cannot be represented losslessly"
        )
    for name in ("pc_v3_mapping_binding", "pc_v2_episode_immutable", "pc_v2_mapping_immutable"):
        op.execute(sa.text(f"DROP TRIGGER {name}"))
    # Keep the v2 binding trigger out of the episode rebuild as well.
    op.execute(sa.text("DROP TRIGGER pc_v2_mapping_binding"))
    with op.batch_alter_table("personal_correction_episodes") as batch:
        batch.drop_constraint("ck_pc_episodes_v3_binding", type_="check")
        batch.drop_constraint("ck_pc_episodes_contract_version", type_="check")
        for field in ("observed_sentence", "intended_sentence"):
            batch.drop_constraint(f"ck_pc_episodes_{field}", type_="check")
            batch.create_check_constraint(
                f"ck_pc_episodes_{field}",
                f"{field} IS NULL OR (" + _bounded_text(field, 500) + ")",
            )
        for name in EPISODE_COLUMNS:
            batch.drop_column(name)
        batch.create_check_constraint(
            "ck_pc_episodes_contract_version",
            "correction_contract_version IN ('personal-correction-v1', 'personal-correction-v2')",
        )
    for name in MAPPING_COLUMNS:
        op.drop_column("personal_correction_episode_mappings", name)
    _immutable("'personal-correction-v2'")
    op.execute(
        sa.text(
            "CREATE TRIGGER pc_v2_mapping_binding BEFORE INSERT ON "
            "personal_correction_episode_mappings WHEN EXISTS (SELECT 1 FROM "
            "personal_correction_episodes WHERE id = NEW.episode_id AND owner_id = NEW.owner_id "
            "AND correction_contract_version = 'personal-correction-v2' AND "
            "(NEW.before_change_start IS NULL OR NEW.ordinal > 20 OR "
            "(source_kind = 'original_selection' AND NEW.source_start IS NULL) OR "
            "(source_kind = 'manual_prepared' AND NEW.source_start IS NOT NULL))) "
            "BEGIN SELECT RAISE(ABORT, 'invalid Personal Correction binding'); END"
        )
    )
