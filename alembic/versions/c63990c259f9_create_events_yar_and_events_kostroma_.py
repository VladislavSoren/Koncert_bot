"""create events_yar and events_kostroma tables

Revision ID: c63990c259f9
Revises: 4afa036a527e
Create Date: 2025-12-20 11:26:25.197946

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "c63990c259f9"
down_revision = "4afa036a527e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "events_kostroma",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("year", sa.String(), nullable=True),
        sa.Column("dates_year_mon_day", sa.String(), nullable=True),
        sa.Column("names", sa.String(), nullable=True),
        sa.Column("dates_day_mon", sa.String(), nullable=True),
        sa.Column("times_events", sa.String(), nullable=True),
        sa.Column("places", sa.String(), nullable=True),
        sa.Column("descriptions", sa.Text(), nullable=True),
        sa.Column("urls_images", sa.Text(), nullable=True),
        sa.Column("urls_payments", sa.Text(), nullable=True),
        sa.Column("indexes_events_on_site", sa.BigInteger(), nullable=True),
        sa.Column(
            "api_embeddings", postgresql.ARRAY(sa.FLOAT()), nullable=True
        ),
        sa.Column(
            "local_embeddings", postgresql.ARRAY(sa.FLOAT()), nullable=True
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "names", "dates_year_mon_day", name="Uniq_events_kostroma"
        ),
    )
    op.create_table(
        "events_yar",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("year", sa.String(), nullable=True),
        sa.Column("dates_year_mon_day", sa.String(), nullable=True),
        sa.Column("names", sa.String(), nullable=True),
        sa.Column("dates_day_mon", sa.String(), nullable=True),
        sa.Column("times_events", sa.String(), nullable=True),
        sa.Column("places", sa.String(), nullable=True),
        sa.Column("descriptions", sa.Text(), nullable=True),
        sa.Column("urls_images", sa.Text(), nullable=True),
        sa.Column("urls_payments", sa.Text(), nullable=True),
        sa.Column("indexes_events_on_site", sa.BigInteger(), nullable=True),
        sa.Column(
            "api_embeddings", postgresql.ARRAY(sa.FLOAT()), nullable=True
        ),
        sa.Column(
            "local_embeddings", postgresql.ARRAY(sa.FLOAT()), nullable=True
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "names", "dates_year_mon_day", name="Uniq_events_yar"
        ),
    )


def downgrade() -> None:
    op.drop_table("events_yar")
    op.drop_table("events_kostroma")
