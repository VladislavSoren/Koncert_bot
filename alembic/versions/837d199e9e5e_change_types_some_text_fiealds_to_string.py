"""change types some Text fiealds to String

Revision ID: 837d199e9e5e
Revises: ee5ebf2af99f
Create Date: 2025-12-03 19:17:12.662841

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "837d199e9e5e"
down_revision = "ee5ebf2af99f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Только изменяем типы для events_vladimir
    op.alter_column('events_vladimir', 'year',
                    type_=sa.String(),
                    existing_type=sa.Text,
                    postgresql_using='year::varchar')
    
    op.alter_column('events_vladimir', 'dates_year_mon_day',
                    type_=sa.String(),
                    existing_type=sa.Text,
                    postgresql_using='dates_year_mon_day::varchar')
    
    op.alter_column('events_vladimir', 'names',
                    type_=sa.String(),
                    existing_type=sa.Text,
                    postgresql_using='names::varchar')
    
    op.alter_column('events_vladimir', 'dates_day_mon',
                    type_=sa.String(),
                    existing_type=sa.Text,
                    postgresql_using='dates_day_mon::varchar')
    
    op.alter_column('events_vladimir', 'times_events',
                    type_=sa.String(),
                    existing_type=sa.Text,
                    postgresql_using='times_events::varchar')
    
    op.alter_column('events_vladimir', 'places',
                    type_=sa.String(),
                    existing_type=sa.Text,
                    postgresql_using='places::varchar')


def downgrade() -> None:
    # Возвращаем обратно к Text
    op.alter_column('events_vladimir', 'year',
                    type_=sa.Text,
                    existing_type=sa.String())
    
    op.alter_column('events_vladimir', 'dates_year_mon_day',
                    type_=sa.Text,
                    existing_type=sa.String())
    
    op.alter_column('events_vladimir', 'names',
                    type_=sa.Text,
                    existing_type=sa.String())
    
    op.alter_column('events_vladimir', 'dates_day_mon',
                    type_=sa.Text,
                    existing_type=sa.String())
    
    op.alter_column('events_vladimir', 'times_events',
                    type_=sa.Text,
                    existing_type=sa.String())
    
    op.alter_column('events_vladimir', 'places',
                    type_=sa.Text,
                    existing_type=sa.String())
