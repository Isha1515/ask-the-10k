# Evaluation

The eval set is the most important file in the repo: every claim in the README comes from it. Freeze it once
written (`eval/questions.jsonl`), and only change it in a separate, explained commit, because changing the test
changes the scores.

## The question set (target ~100)

| Type | Share | Example |
|---|---|---|
| Single fact from text | 25% | "Where is NVIDIA headquartered?" |
| Number from a table | 25% | "What was Apple's total net sales in fiscal 2025?" |
| Explanation / summary | 15% | "What does Tesla list as its main supply-chain risks?" |
| Comparison across companies | 15% | "Which had higher R&D spending, Meta or Alphabet?" |
| Unanswerable (not in the filings) | 10% | "What will Netflix's 2027 subscriber count be?" |
| Tricky wording / synonyms | 10% | "How much did Microsoft spend on buying back its own shares?" |

Each line in `questions.jsonl`:

```json
{"id": "q001", "type": "table_number", "question": "...", "companies": ["AAPL"],
 "answer": "<number from the filing>", "unit": "USD millions", "tolerance": 0.01,
 "gold_chunks": ["AAPL-2025-item8-..."], "notes": "from the consolidated statements of operations"}
```

- Write questions by reading the filings, not by asking an LLM (an LLM-written test set tends to match what an
  LLM retriever finds). An LLM may help draft, but I check every answer against the filing.
- Numeric answers: cross-check with XBRL company facts where possible.
- Gold chunks are filled in after chunking (re-check them if chunking changes).

## Metrics

Retrieval (no LLM involved):
- recall@5 and recall@10: share of questions with at least one gold chunk in the top k
- MRR: 1 / rank of the first gold chunk, averaged

Answers:
- correctness: exact/number-within-tolerance for facts and numbers; LLM judge with a fixed rubric for
  explanations (judge checked against my own grades on 30 answers, and that agreement is reported)
- citation precision: share of cited chunks that actually support the sentence they're attached to
- faithfulness: share of answers with no unsupported claims
- refusal accuracy: unanswerable questions correctly refused, answerable ones not wrongly refused

System:
- latency p50 / p95 (end to end and per stage), cost per request

## Reports

`python eval/run_eval.py --config <name>` writes `reports/<date>-<config>.md` and `.json`: summary table first,
then every question with its result. Keep old reports: the history is the story.

## CI gate

GitHub Actions runs a fixed 30-question subset on every pull request (retrieval metrics always; answer metrics
with a small local model or cached generations to keep CI fast and free). The PR fails if recall@10 or
citation precision drops more than 3 percentage points below the stored baseline (`eval/baseline.json`).
Updating the baseline is a deliberate, reviewed change.
