# Evaluation procedure

No superiority claim or benchmark score is supplied. The application must collect actual paired runs before making comparisons.

1. Start local MongoDB, the API and worker with the cached embedding model and configured Google providers. Verify current provider quota before creating paired requests.
2. Upload `docs/sample-knowledge.md` to a new knowledge base. Wait for real indexing to complete, then test retrieval.
3. Use each original prompt from `docs/benchmark.json` in an evaluation run. Keep model, size and other supported settings comparable across the direct and RAG jobs. Use an identical seed only when the selected provider supports one.
4. Wait for both jobs to complete. Inspect stored prompts, source snapshots, image outputs and stage timings. Failed runs are failures, not zero-quality images.
5. Have evaluators rate prompt relevance, contextual correctness, visual quality, completeness and consistency with evidence on a 1–5 scale. Keep raw ratings and note evaluator identity separately where consent permits.
6. Report sample count, exclusions, settings, elapsed times and the full score distribution. Do not replace missing ratings with fabricated values.

The sample is a reproducible toy exercise, not an externally validated research benchmark. Geometry correctness, including face and edge counts, requires human inspection. Larger representative datasets and blinded multiple-rater review are needed for defensible conclusions.

Recall@k requires a labeled set of relevant chunk IDs; MRR requires a known relevant answer in the ranking. CLIP similarity only measures alignment in a pretrained representation and cannot establish factual correctness. Automated Recall@k, MRR and CLIP measurements are not currently claimed as implemented. The status matrix records the evaluation UI and persistence evidence separately from real provider experiments.

