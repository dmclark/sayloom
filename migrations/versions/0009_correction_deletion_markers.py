"""Add content-free authoritative deletion commit markers without rebuilding data."""

import sqlalchemy as sa
from alembic import op

revision = "0009_correction_deletion_markers"
down_revision = "0008_personal_corrections_v3"
branch_labels = None
depends_on = None


def _reserve():
    connection = op.get_bind()
    if not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
    return connection


def upgrade():
    _reserve()
    op.create_table(
        "personal_correction_deletion_markers",
        sa.Column("operation_id", sa.String(36), primary_key=True),
        sa.Column("lineage_id", sa.String(36), nullable=False),
        sa.Column("sequence", sa.Integer, nullable=False, unique=True),
        sa.Column("required_generation", sa.Integer, nullable=False),
        sa.CheckConstraint("length(operation_id) = 36", name="ck_pc_marker_operation"),
        sa.CheckConstraint("length(lineage_id) = 36", name="ck_pc_marker_lineage"),
        sa.CheckConstraint("sequence BETWEEN 1 AND 9007199254740991", name="ck_pc_marker_sequence"),
        sa.CheckConstraint(
            "required_generation BETWEEN 1 AND 9007199254740991", name="ck_pc_marker_generation"
        ),
    )


def downgrade():
    connection = _reserve()
    if connection.execute(
        sa.text("SELECT EXISTS (SELECT 1 FROM personal_correction_deletion_markers)")
    ).scalar_one():
        raise RuntimeError("cannot downgrade: deletion commit markers must remain authoritative")
    op.drop_table("personal_correction_deletion_markers")
