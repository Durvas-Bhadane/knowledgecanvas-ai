# API contract

Generated from the actual FastAPI routes by `python scripts/export_openapi.py`. 
See [openapi.json](openapi.json) for request schemas. This inventory is not evidence that every path was exercised.

Authentication uses the `kc_session` HTTP-only cookie. Browser write requests must come from `FRONTEND_URL`; cross-site fetches are rejected. Use `credentials: include` and the same-origin development proxy. 

Collections use `{items, total, page, page_size}`. Errors use `{"detail": "message"}`. Creation returns 201 or 202 according to the operation; 202 jobs must be polled. Unavailable providers return 503; they never return fake success data.

| Method | Path | Operation |
|---|---|---|
| `GET` | `/health` | Health |
| `GET` | `/ready` | Ready |
| `POST` | `/api/v1/auth/register` | Register |
| `POST` | `/api/v1/auth/login` | Login |
| `GET` | `/api/v1/auth/me` | Me |
| `POST` | `/api/v1/auth/logout` | Logout |
| `POST` | `/api/v1/auth/refresh` | Refresh |
| `DELETE` | `/api/v1/users/me` | Delete User |
| `PATCH` | `/api/v1/users/me` | Profile |
| `POST` | `/api/v1/users/me/password` | Password |
| `GET` | `/api/v1/users/me/export` | Export |
| `GET` | `/api/v1/knowledge-bases` | List Kb |
| `POST` | `/api/v1/knowledge-bases` | Create Kb |
| `GET` | `/api/v1/knowledge-bases/{id}` | Get Kb |
| `PATCH` | `/api/v1/knowledge-bases/{id}` | Patch Kb |
| `DELETE` | `/api/v1/knowledge-bases/{id}` | Delete Kb |
| `GET` | `/api/v1/knowledge-bases/{id}/documents` | Documents |
| `POST` | `/api/v1/knowledge-bases/{id}/documents` | Upload |
| `GET` | `/api/v1/documents/{id}` | Document |
| `DELETE` | `/api/v1/documents/{id}` | Delete Document |
| `POST` | `/api/v1/documents/{id}/reindex` | Reindex |
| `POST` | `/api/v1/retrieval/search` | Search |
| `POST` | `/api/v1/prompts/enhance` | Enhance |
| `POST` | `/api/v1/transcription` | Transcribe |
| `POST` | `/api/v1/generations` | Create |
| `GET` | `/api/v1/generations` | History |
| `GET` | `/api/v1/generations/{id}` | Get |
| `DELETE` | `/api/v1/generations/{id}` | Delete Generation |
| `GET` | `/api/v1/generations/{id}/sources` | Sources |
| `POST` | `/api/v1/generations/{id}/regenerate` | Regenerate |
| `GET` | `/api/v1/images/{id}/download` | Image |
| `GET` | `/api/v1/images/{id}` | Image |
| `POST` | `/api/v1/images/{id}/favorite` | Favorite |
| `DELETE` | `/api/v1/images/{id}/favorite` | Unfavorite |
| `GET` | `/api/v1/gallery` | Gallery |
| `GET` | `/api/v1/dashboard` | Dashboard |
| `GET` | `/api/v1/models/status` | Models |
| `POST` | `/api/v1/evaluation/runs` | Create Run |
| `GET` | `/api/v1/evaluation/runs` | Runs |
| `GET` | `/api/v1/evaluation/runs/{id}` | Run |
| `PATCH` | `/api/v1/evaluation/runs/{id}` | Rate |
| `GET` | `/api/v1/admin/overview` | Admin |
| `GET` | `/api/v1/admin/users` | Admin Users |
| `PATCH` | `/api/v1/admin/users/{id}` | Admin Update User |
| `GET` | `/api/v1/admin/jobs` | Admin Jobs |

Private resource reads and writes enforce ownership. Administrator routes require an administrator role. 
Provider/model status describes configuration readiness, not proof of a completed paid request. 
Image bytes are delivered by authorized API endpoints. Uploaded original storage paths and hashed credentials are never returned.
