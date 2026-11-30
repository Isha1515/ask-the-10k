# Decisions

Newest at the bottom. Each entry: what we chose, why, and what we gave up. Add one whenever a measurement
changes our mind.

## 2026-11-27: Project choice
Chose a production RAG system with observability built in (projects 1 + 3 from the "5 AI engineering portfolio
projects" list), plus a small local-vs-API model comparison (part of project 2). One deep system tells a better
story than five shallow demos. Fine-tuning (project 4) comes later as a separate project.

## 2026-11-27: Documents = SEC 10-K filings
Public domain US government records, so AI use is allowed (unlike TMDB data in Rewind). Real business content,
long documents, dense tables, and many near-duplicate phrasings across companies, so retrieval is genuinely hard
and improvements are measurable. XBRL company facts give reliable ground truth for numeric questions.

## 2026-11-27: Hybrid retrieval (BM25 + vectors) with RRF
Filings are full of exact terms (product names, "goodwill impairment", segment names) that keyword search
finds well and embeddings can blur; embeddings handle paraphrased questions. Reciprocal Rank Fusion merges the
two rankings without having to calibrate their scores. To be confirmed by the ablation table.

## 2026-11-27: Local embeddings and reranker
bge-small (embeddings) and a bge cross-encoder (reranking) run locally: no daily API quota (Gemini's free tier
capped Rewind's import at 1,000 embeddings/day), no cost, reproducible. Trade-off: slower on CPU than an API;
we measure it.

## 2026-11-27: Postgres + pgvector (Neon)
One store for chunks, metadata and vectors, queried with plain SQL; free tier is enough for ~15k chunks.
Trade-off: not the fastest vector index at scale, irrelevant at this size.

## 2026-11-27: Ollama models vs Nova Lite
Local models show privacy/latency/cost trade-offs; Nova Lite (Bedrock) is the quality reference. Same prompts,
same eval, one table.

## 2026-11-27: FastAPI
Standard for Python AI services; async, typed request/response models, automatic API docs.

## 2026-11-28: Method from the hybrid-retrieval video, our own models and data
The pipeline shape follows daveebbelaar's hybrid-retrieval lesson: BM25 + dense, fused with RRF (k=60), then a
reranker over the top 50, measured with NDCG@10. We swap the parts: FiQA forum posts become SEC 10-K chunks;
OpenAI embeddings become local bge-small (no API cost or daily quota); Cohere rerank becomes a local bge
cross-encoder. We write our own code and do not copy the cookbook's files, since its license is not checked yet.
Trade-off: no comparison against their published numbers, so our own ablation table is the only baseline.

## 2026-11-30: bge-small embeddings stored in pgvector
All 3,242 chunks embedded with BAAI/bge-small-en-v1.5 (384-dim, normalized so cosine = dot product) and indexed with
HNSW (cosine). Sanity check: "Apple total net sales FY2024" returns the AAPL net sales tables first. No timing or
quality numbers yet; those come with the retrieval eval in section 1.

## 2026-11-30: Token limit enforced on chunks
Word counts do not guarantee bge-small's 512-token limit, because tables use many tokens per word. Chunks are now
also checked with the model tokenizer and split in half at line breaks (or words) until each piece is at most 500
tokens. 7 chunks in 4 filings (AAPL, AMZN, JPM, NFLX) were over the limit and were rebuilt and re-embedded:
3,242 -> 3,249 chunks, 0 over the limit, 0 missing vectors. Covered by tests/test_chunk.py.
