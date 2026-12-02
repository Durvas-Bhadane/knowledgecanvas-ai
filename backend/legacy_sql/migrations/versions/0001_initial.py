"""Initial relational schema and PostgreSQL vector extension.

Revision ID: 0001
"""
from alembic import op
from migrations.schema_v0001 import Base
revision='0001'
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
    connection=op.get_bind()
    if connection.dialect.name=='postgresql':op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    Base.metadata.create_all(connection)
    if connection.dialect.name=='postgresql':op.execute('CREATE INDEX ix_chunks_embedding_hnsw ON document_chunks USING hnsw (embedding vector_cosine_ops)')

def downgrade():Base.metadata.drop_all(op.get_bind())
