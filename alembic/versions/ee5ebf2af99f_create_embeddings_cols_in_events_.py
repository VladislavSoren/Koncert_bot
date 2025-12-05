"""create embeddings cols in events_vladimir

Revision ID: ee5ebf2af99f
Revises: 77f74f84d549
Create Date: 2025-12-03 18:49:03.919324

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "ee5ebf2af99f"
down_revision = "77f74f84d549"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('events_vladimir',
                  sa.Column('api_embeddings',
                            postgresql.ARRAY(sa.FLOAT()),
                            nullable=True))
    
    op.add_column('events_vladimir',
                  sa.Column('local_embeddings',
                            postgresql.ARRAY(sa.FLOAT()),
                            nullable=True))

    op.execute("""
        UPDATE events_vladimir 
        SET api_embeddings = ARRAY_FILL(0::FLOAT, ARRAY[256]),
            local_embeddings = ARRAY_FILL(0::FLOAT, ARRAY[256])
    """)

def downgrade() -> None:
    op.drop_column('events_vladimir', 'local_embeddings')
    op.drop_column('events_vladimir', 'api_embeddings')
