"""Offline real-model smoke check, deliberately separate from mocked unit tests."""
import json
import os
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")
from sentence_transformers import SentenceTransformer

start = time.perf_counter()
model_name = os.environ.get("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
model = SentenceTransformer(model_name, local_files_only=True)
vectors = model.encode(
    ["A red brick university courtyard", "The university is built from red brick", "A dolphin swims in the ocean"],
    normalize_embeddings=True,
)
related = float(vectors[0] @ vectors[1])
unrelated = float(vectors[0] @ vectors[2])
assert vectors.shape == (3, int(os.environ.get("EMBEDDING_DIMENSION", "384")))
assert related > unrelated, "Related sentence must rank above unrelated sentence"
print(json.dumps({"model": model_name, "shape": list(vectors.shape), "related_similarity": related,
                  "unrelated_similarity": unrelated, "seconds": round(time.perf_counter() - start, 3),
                  "offline": True, "result": "passed"}, indent=2))
