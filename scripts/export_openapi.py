"""Export the actual application contract without making provider calls."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend'))
from app.main import app

schema = app.openapi()
(root / 'docs' / 'openapi.json').write_text(json.dumps(schema, indent=2), encoding='utf-8')
lines = [
    '# API contract', '',
    'Generated from the actual FastAPI routes by `python scripts/export_openapi.py`. ',
    'See [openapi.json](openapi.json) for request schemas. This inventory is not evidence that every path was exercised.', '',
    'Authentication uses the `kc_session` HTTP-only cookie. Browser write requests must come from `FRONTEND_URL`; '
    'cross-site fetches are rejected. Use `credentials: include` and the same-origin development proxy. ', '',
    'Collections use `{items, total, page, page_size}`. Errors use `{"detail": "message"}`. '
    'Creation returns 201 or 202 according to the operation; 202 jobs must be polled. '
    'Unavailable providers return 503; they never return fake success data.', '',
    '| Method | Path | Operation |', '|---|---|---|',
]
for path, operations in schema['paths'].items():
    for method, operation in operations.items():
        if method in {'get', 'post', 'patch', 'put', 'delete'}:
            lines.append(f"| `{method.upper()}` | `{path}` | {operation.get('summary', '')} |")
lines += ['', 'Private resource reads and writes enforce ownership. Administrator routes require an administrator role. ',
          'Provider/model status describes configuration readiness, not proof of a completed paid request. ',
          'Image bytes are delivered by authorized API endpoints. Uploaded original storage paths and hashed credentials are never returned.', '']
(root / 'docs' / 'api.md').write_text('\n'.join(lines), encoding='utf-8')
print(f"Exported {len(schema['paths'])} API paths")
