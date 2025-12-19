"""create events_ivanovo table

Revision ID: 4afa036a527e
Revises: 837d199e9e5e
Create Date: 2025-12-19 18:10:17.834333

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "4afa036a527e"
down_revision = "837d199e9e5e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "events_ivanovo",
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
            "names", "dates_year_mon_day", name="Uniq_events_ivanovo"
        ),
    )


def downgrade() -> None:
    op.drop_table("events_ivanovo")
