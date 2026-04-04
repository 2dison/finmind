"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-04-04 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "analysis_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("ticker", sa.String(length=20), nullable=False),
        sa.Column("trade_date", sa.Date(), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False),
        sa.Column("signals_json", sa.JSON(), nullable=True),
        sa.Column("decision_json", sa.JSON(), nullable=True),
        sa.Column("report_md", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_analysis_records_ticker",
        "analysis_records",
        ["ticker"],
        unique=False,
    )
    op.create_index(
        "ix_analysis_records_trade_date",
        "analysis_records",
        ["trade_date"],
        unique=False,
    )

    op.create_table(
        "market_reviews",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("review_date", sa.Date(), nullable=False),
        sa.Column("market", sa.String(length=10), nullable=False),
        sa.Column("review_md", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_market_reviews_review_date",
        "market_reviews",
        ["review_date"],
        unique=False,
    )

    op.create_table(
        "backtest_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("ticker", sa.String(length=20), nullable=False),
        sa.Column("strategy", sa.String(length=50), nullable=False),
        sa.Column("period", sa.String(length=50), nullable=True),
        sa.Column("total_return", sa.Float(), nullable=True),
        sa.Column("max_drawdown", sa.Float(), nullable=True),
        sa.Column("sharpe_ratio", sa.Float(), nullable=True),
        sa.Column("win_rate", sa.Float(), nullable=True),
        sa.Column("trade_count", sa.Integer(), nullable=True),
        sa.Column("metrics_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_backtest_results_ticker",
        "backtest_results",
        ["ticker"],
        unique=False,
    )

    op.create_table(
        "watchlist",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("ticker", sa.String(length=20), nullable=False),
        sa.Column("market", sa.String(length=10), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=True),
        sa.Column("added_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ticker"),
    )

    op.create_table(
        "memory_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("ticker", sa.String(length=20), nullable=False),
        sa.Column("trade_date", sa.Date(), nullable=False),
        sa.Column("situation_text", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=True),
        sa.Column("embedding_key", sa.String(length=100), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_memory_entries_ticker",
        "memory_entries",
        ["ticker"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_memory_entries_ticker", table_name="memory_entries")
    op.drop_table("memory_entries")

    op.drop_table("watchlist")

    op.drop_index("ix_backtest_results_ticker", table_name="backtest_results")
    op.drop_table("backtest_results")

    op.drop_index("ix_market_reviews_review_date", table_name="market_reviews")
    op.drop_table("market_reviews")

    op.drop_index("ix_analysis_records_trade_date", table_name="analysis_records")
    op.drop_index("ix_analysis_records_ticker", table_name="analysis_records")
    op.drop_table("analysis_records")
