"""run observability

Revision ID: 0002_run_observability
Revises: 0001_initial_schema
Create Date: 2026-05-06 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_run_observability"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "run_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("run_id", sa.String(length=64), nullable=False),
        sa.Column("run_type", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("input_json", sa.JSON(), nullable=True),
        sa.Column("config_json", sa.JSON(), nullable=True),
        sa.Column("output_json", sa.JSON(), nullable=True),
        sa.Column("artifact_json", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("finished_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id"),
    )
    op.create_index("ix_run_records_run_id", "run_records", ["run_id"], unique=False)
    op.create_index("ix_run_records_run_type", "run_records", ["run_type"], unique=False)
    op.create_index("ix_run_records_status", "run_records", ["status"], unique=False)

    for table in ("analysis_records", "market_reviews", "backtest_results"):
        op.add_column(table, sa.Column("run_id", sa.String(length=64), nullable=True))
        op.add_column(table, sa.Column("input_snapshot_json", sa.JSON(), nullable=True))
        op.add_column(table, sa.Column("model_config_json", sa.JSON(), nullable=True))
        op.add_column(table, sa.Column("data_sources_json", sa.JSON(), nullable=True))
        op.create_index(f"ix_{table}_run_id", table, ["run_id"], unique=False)


def downgrade() -> None:
    for table in ("backtest_results", "market_reviews", "analysis_records"):
        op.drop_index(f"ix_{table}_run_id", table_name=table)
        op.drop_column(table, "data_sources_json")
        op.drop_column(table, "model_config_json")
        op.drop_column(table, "input_snapshot_json")
        op.drop_column(table, "run_id")

    op.drop_index("ix_run_records_status", table_name="run_records")
    op.drop_index("ix_run_records_run_type", table_name="run_records")
    op.drop_index("ix_run_records_run_id", table_name="run_records")
    op.drop_table("run_records")
