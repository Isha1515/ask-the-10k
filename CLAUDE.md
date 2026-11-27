# Ask the 10-K

A production-style RAG system that answers questions about US companies' annual reports (SEC Form 10-K), with
hybrid retrieval, reranking, enforced citations, a CI-gated evaluation pipeline, observability, and a
local-vs-API model comparison. It is a portfolio project: the goal is to show real AI-engineering judgement
(reliable, measurable, explainable), not a flashy UI.

Read this file first, then `docs/PLAN.md` (what's next), `docs/DECISIONS.md` (why things are the way they are)
and `docs/EVAL.md` (how quality is measured).

## Who I am and how to work with me

- I'm Isha, a first-year BSc AI & Data Science student (Middlesex University Dubai). Target roles: AI/ML engineer
  intern, data analyst intern. This project is for my CV and interviews.
- I must be able to explain every part of this in an interview. Teach as we go: say what we're doing and why,
  explain new concepts simply (an analogy helps), and let me write or edit key parts myself. Don't dump large
  finished files on me unless I ask; build in small steps I can follow.
- Be direct, no filler. If an idea of mine has a problem, say so and suggest the better option.
- Every claim about quality must come from a measurement. When something improves or gets worse, record the
  numbers (see `docs/EVAL.md`) and add a line to `docs/DECISIONS.md`.
- Cost doesn't matter much (free tiers and credits), but note the cost per request anyway: it's part of the
  story.

## Hard rules

- **Data licensing first.** Only use data that is clearly allowed for AI use. SEC EDGAR filings are US government
  records (public domain). Do not mix in data from sources whose terms forbid AI use (lesson from my other
  project, Rewind, where TMDB's API terms ban AI use of their content).
- **SEC fair access:** every request to sec.gov / data.sec.gov must send a `User-Agent` with my name and email
  (`SEC_USER_AGENT` in `.env`), stay under 10 requests per second, and cache downloads locally so we never
  re-download.
- **No secrets in git.** Keys live in `.env` (git-ignored). Never print them, never commit them. Keep
  `.env.example` up to date with variable names only.
- **Don't commit data dumps or model files**: `data/raw/`, `data/processed/`, model weights and caches stay
  git-ignored. Commit the code that rebuilds them, plus small eval files.
- **Reproducible:** anyone should be able to clone the repo, run the documented commands and get the same
  numbers (fixed seeds, pinned versions, a frozen eval set).

## Stack (decided; see DECISIONS.md for the reasons)

- Python 3.11+, `uv` for environments and dependencies, FastAPI for the API, pytest for tests, ruff for lint.
- Storage: Postgres + pgvector on a free Neon project (chunks, metadata, vectors in one place).
- Keyword search: BM25 with `bm25s`.
- Embeddings: local `BAAI/bge-small-en-v1.5` via sentence-transformers (no API quota, free).
- Reranker: local cross-encoder (`BAAI/bge-reranker-base`, or `cross-encoder/ms-marco-MiniLM-L-6-v2` if too slow).
- Generation: local models via Ollama (compare 2-3) and one API model (Amazon Nova Lite on Bedrock; I have an AWS
  account) as the reference.
- Observability: Langfuse (tracing, latency per stage, cost per request, quality scores).
- CI: GitHub Actions: lint + tests + a small eval subset that blocks merges when quality drops.
- Open question: my laptop's GPU and RAM (decides which Ollama models fit). Ask me if not filled in below.
  - GPU: _unknown_
  - RAM: _unknown_

## Planned layout

```
ask-the-10k/
  CLAUDE.md            this file
  README.md            public write-up: architecture, results tables, how to run
  .env.example         variable names only
  pyproject.toml
  src/ask10k/
    ingest/            download (EDGAR), parse (10-K items, tables), chunk
    index/             build BM25 + vector indexes
    retrieve/          bm25, vector, hybrid (RRF), rerank
    generate/          prompt, citation enforcement, refusal
    api/               FastAPI app
    obs/               Langfuse tracing, timing, cost
  eval/
    questions.jsonl    the frozen eval set (see docs/EVAL.md)
    run_eval.py        retrieval + answer metrics, writes reports/
  reports/             eval results (markdown + json), one file per run
  tests/
  docs/                PLAN.md, DECISIONS.md, EVAL.md
  .github/workflows/   ci.yml
```

## Companies (first version)

Latest 10-K for: Apple, Microsoft, NVIDIA, Amazon, Alphabet, Meta, Tesla, Netflix, Coca-Cola, JPMorgan Chase.
Mix of tech, consumer and a bank on purpose (different vocabularies and table styles).

## Useful facts

- EDGAR company index: `https://data.sec.gov/submissions/CIK##########.json` (10-digit, zero-padded CIK).
- Structured financial facts (good ground truth for numeric eval questions):
  `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`.
- 10-K sections that matter most: Item 1 (Business), 1A (Risk Factors), 7 (MD&A), 7A (Market Risk),
  8 (Financial Statements). Keep the item and page/section in every chunk's metadata, so answers can cite them.
