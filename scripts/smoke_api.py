"""Real HTTP smoke check. Requires running API + worker; no mocked responses.

Creates two disposable accounts, verifies persistence/ownership/CSRF and honest
unavailable-provider behavior, then deletes only those accounts and their data.
Does not exercise a paid provider or manufacture generated images.
"""
import argparse
import json
import time
import uuid
from pathlib import Path

import httpx

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:8000")
parser.add_argument("--output", default="docs/evidence/api-smoke.json")
args = parser.parse_args()
results = []


def check(name, condition, details=None):
    results.append({"check": name, "passed": bool(condition), "details": details})
    if not condition:
        raise AssertionError(f"{name}: {details}")


def request(client, method, path, status=200, **kwargs):
    response = client.request(method, "/api/v1" + path, **kwargs)
    check(f"{method} {path} -> {status}", response.status_code == status,
          None if response.status_code == status else response.text[:500])
    return response


clients = [httpx.Client(base_url=args.url, timeout=30) for _ in range(2)]
registered = []
try:
    check("GET /health", clients[0].get("/health").status_code == 200)
    ready = clients[0].get("/ready")
    check("GET /ready", ready.status_code == 200)
    request(clients[0], "GET", "/auth/me", status=401)
    nonce = uuid.uuid4().hex[:12]
    for index, client in enumerate(clients):
        data = {"name": "API smoke test", "email": f"smoke-{nonce}-{index}@example.com", "password": "Smoke-only-password-563!"}
        response = request(client, "POST", "/auth/register", 201, json=data)
        registered.append((client, data))
        check("session cookie is HttpOnly", "httponly" in response.headers.get("set-cookie", "").lower())
    owner, stranger = clients
    request(owner, "POST", "/knowledge-bases", 403, headers={"Origin": "https://untrusted.example"}, json={"name": "Rejected"})
    kb = request(owner, "POST", "/knowledge-bases", 201, json={"name": "Smoke geometry", "description": "Disposable integration record"}).json()
    identity = kb["id"]
    request(stranger, "GET", f"/knowledge-bases/{identity}", 404)
    request(stranger, "PATCH", f"/knowledge-bases/{identity}", 404, json={"name": "Forbidden"})
    request(owner, "PATCH", f"/knowledge-bases/{identity}", json={"name": "Persisted geometry"})
    request(owner, "POST", "/auth/logout", 204)
    request(owner, "GET", "/auth/me", 401)
    login = registered[0][1]
    request(owner, "POST", "/auth/login", json={"email": login["email"], "password": login["password"]})
    check("knowledge base survives logout/login", request(owner, "GET", f"/knowledge-bases/{identity}").json()["name"] == "Persisted geometry")
    request(owner, "POST", f"/knowledge-bases/{identity}/documents", 415,
            files={"file": ("bad.exe", b"MZ-not-a-document", "application/octet-stream")})
    document = request(owner, "POST", f"/knowledge-bases/{identity}/documents", 202,
                       files={"file": ("geometry.md", b"# Cube\nA cube has six square faces and twelve edges.", "text/markdown")}).json()
    request(stranger, "GET", f"/documents/{document['id']}", 404)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        document = request(owner, "GET", f"/documents/{document['id']}").json()
        if document["processing_status"] in ("FAILED", "INDEXED", "COMPLETED"):
            break
        time.sleep(0.5)
    check("worker consumes queued upload", document["processing_status"] in ("FAILED", "INDEXED", "COMPLETED"), document["processing_status"])
    check("worker extracted actual uploaded content", 'six square faces' in document.get('extracted_text', ''))
    if ready.json().get('database') == 'sqlite':
        check("SQLite does not claim successful vector indexing", document['processing_status'] == 'FAILED' and document['chunk_count'] == 0)
        check("index failure explains PostgreSQL requirement", 'PostgreSQL' in document.get('processing_error', ''))
        request(owner, "POST", "/retrieval/search", 503, json={"knowledge_base_id": identity, "query": "cube faces"})
    status = request(owner, "GET", "/models/status").json()
    image_provider = next(p for p in status["providers"] if p["kind"] == "image")
    if not image_provider["available"]:
        request(owner, "POST", "/generations", 503, json={"prompt": "Draw a cube", "rag": False, "enhance": False})
        check("unavailable provider creates no fake gallery image", request(owner, "GET", "/gallery").json()["total"] == 0)
    request(owner, "GET", "/admin/overview", 403)
    request(owner, "POST", "/auth/refresh")
    request(owner, "DELETE", f"/documents/{document['id']}", 204)
    request(owner, "DELETE", f"/knowledge-bases/{identity}", 204)
finally:
    for client, _ in registered:
        try:
            request(client, "DELETE", "/users/me", 204)
        except Exception as exc:
            results.append({"check": "test account cleanup", "passed": False, "details": str(exc)})
    for client in clients:
        client.close()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"checks": results, "passed": sum(r["passed"] for r in results),
                                  "failed": sum(not r["passed"] for r in results),
                                  "scope": "Actual HTTP API + worker; provider-unavailable branch. No paid inference."}, indent=2), encoding="utf-8")
    print(output.read_text(encoding="utf-8"))
