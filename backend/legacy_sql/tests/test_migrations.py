import os
import subprocess
import sys
from pathlib import Path
from sqlalchemy import create_engine,inspect

def test_frozen_migrations_upgrade_downgrade(tmp_path):
    env={**os.environ,'DATABASE_URL':'sqlite:///'+str(tmp_path/'migration.db')}
    cwd=Path(__file__).resolve().parents[1]
    for revision in ['head','head']:
        subprocess.run([sys.executable,'-m','alembic','upgrade',revision],cwd=cwd,env=env,check=True,capture_output=True)
    engine=create_engine(env['DATABASE_URL'])
    assert {'users','document_chunks','storage_deletions','evaluation_runs'} <= set(inspect(engine).get_table_names())
    engine.dispose()
    subprocess.run([sys.executable,'-m','alembic','downgrade','base'],cwd=cwd,env=env,check=True,capture_output=True)
    engine=create_engine(env['DATABASE_URL'])
    assert inspect(engine).get_table_names()==['alembic_version']
    engine.dispose()
