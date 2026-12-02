"""Durable private-object deletion queue."""
from alembic import op
import sqlalchemy as sa
revision='0002'
down_revision='0001'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('storage_deletions',sa.Column('id',sa.String(36),primary_key=True),sa.Column('created_at',sa.DateTime(),nullable=False),sa.Column('storage_key',sa.Text(),nullable=False),sa.Column('attempts',sa.Integer(),nullable=False),sa.Column('error_message',sa.Text(),nullable=True),sa.Column('next_attempt_at',sa.DateTime(),nullable=False))
    op.create_index('ix_storage_deletions_next_attempt_at','storage_deletions',['next_attempt_at'])

def downgrade():op.drop_table('storage_deletions')
