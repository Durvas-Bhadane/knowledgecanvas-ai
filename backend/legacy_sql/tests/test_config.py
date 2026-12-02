import pytest
from pydantic import ValidationError
from app.config import Settings


@pytest.mark.parametrize('overrides', [
    {'worker_poll_seconds': 0}, {'session_hours': -1},
    {'chunk_size': 1000, 'chunk_overlap': 1000},
    {'max_upload_mb': 0}, {'context_budget': -1}, {'retrieval_min_score': 2},
])
def test_invalid_runtime_limits_fail_at_configuration(overrides):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **overrides)
