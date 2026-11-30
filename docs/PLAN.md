# Plan

Part-time, around university coursework (CST2120 CW2 is due 18 Dec 2026 and comes first). Roughly 4 weeks of
work; it's fine if it runs into January. Tick items as they're done.

## 0. Setup
- [ ] GitHub repo `ask-the-10k` (private until the README is ready), linked to `D:\ask-the-10k`
- [x] `uv init`, pyproject with ruff + pytest, `.gitignore`, `.env.example`
- [x] Neon project + `vector` extension; `.env` with `DATABASE_URL` (verified: Postgres 18.7, pgvector 0.8.7)
- [x] `.env` with `SEC_USER_AGENT`
- [ ] Ollama installed; note GPU/RAM in CLAUDE.md and pick candidate models

## 1. Data and baseline retrieval (week 1)
- [x] Download the latest 10-K for the 10 companies (cached, polite to SEC)
- [x] Parse into items/sections; turn tables into text that keeps rows and headers together
- [x] Chunking: section-aware, ~400-800 tokens with overlap; keep company, fiscal year, item, section, page
- [x] Store chunks + metadata in Postgres; embed with bge-small into pgvector (3,242 chunks, all 384-dim, HNSW index)
- [ ] BM25 index over the same chunks
- [ ] Retrieval-only eval set v1 (~100 questions with gold chunks, see EVAL.md)
- [ ] Baseline numbers: BM25 alone vs vector alone (recall@5, recall@10, MRR) → `reports/`

## 2. The RAG core (week 2)
- [ ] Hybrid retrieval with Reciprocal Rank Fusion; tune k
- [ ] Cross-encoder reranking of the top 20-50 → top 5
- [ ] Ablation table: BM25 / vector / hybrid / hybrid+rerank (the main results table for the README)
- [ ] Generation with enforced citations: every sentence cites chunk ids; a checker rejects uncited or
      unsupported claims and retries once, else answers "not found in the filings"
- [ ] Answer eval: correctness (numeric with tolerance), citation precision, faithfulness, refusal accuracy
- [ ] FastAPI `POST /ask` → answer, citations (company, item, section, snippet), timings

## 3. Production layer (week 3)
- [ ] Langfuse tracing: one trace per question with spans for each stage
- [ ] Latency p50/p95 per stage and end to end; cost per request (tokens × price; local = $0 but report time)
- [ ] CI (GitHub Actions): ruff, pytest, eval on a fixed 30-question subset; fail if a metric drops more
      than the allowed margin vs the stored baseline
- [ ] Local vs API: same eval with 2-3 Ollama models and Nova Lite; table of quality vs latency vs cost
- [ ] Failure analysis: 10 wrong answers, grouped by cause (retrieval miss, table parsing, reasoning, refusal)

## 4. Presentation (week 4)
- [ ] README: problem, architecture diagram, results tables, trade-offs, what I'd do next
- [ ] 2-minute demo video (ask a question, show citations, show a trace, show CI blocking a regression)
- [ ] Make the repo public; add CV bullet points with the real numbers

## Later ideas (only if time)
- [ ] Multi-year questions (two 10-Ks per company)
- [ ] Query rewriting / decomposition for comparison questions
- [ ] Small web UI
