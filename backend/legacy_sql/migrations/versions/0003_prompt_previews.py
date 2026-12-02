"""Bind reviewed prompt enhancement to its exact server-owned source snapshots."""
from alembic import op
import sqlalchemy as sa
revision='0003'
down_revision='0002'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('prompt_previews',sa.Column('id',sa.String(36),primary_key=True),sa.Column('created_at',sa.DateTime(),nullable=False),sa.Column('owner_id',sa.String(36),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False),sa.Column('knowledge_base_id',sa.String(36),sa.ForeignKey('knowledge_bases.id',ondelete='SET NULL'),nullable=True),sa.Column('original_prompt',sa.Text(),nullable=False),sa.Column('rag',sa.Boolean(),nullable=False),sa.Column('enhanced_data',sa.JSON(),nullable=False),sa.Column('sources_snapshot',sa.JSON(),nullable=False),sa.Column('expires_at',sa.DateTime(),nullable=False))
    op.create_index('ix_prompt_previews_owner_id','prompt_previews',['owner_id'])
    op.create_index('ix_prompt_previews_expires_at','prompt_previews',['expires_at'])

def downgrade():op.drop_table('prompt_previews')
