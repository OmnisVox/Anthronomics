# OmnisVox Research Evidence Pipeline

Version: **0.1.0**. Site path: `/research/`.

This directory contains a standard-library Python research metadata pipeline and evidence ledger. It is developer tooling, not an executable service hosted by the static Anthronomics site.

## Run locally

From `research/pipeline/`:

```sh
python3 -m omnis_research --db data/research.sqlite3 import-json examples/demo_papers.json
python3 -m omnis_research --db data/research.sqlite3 list
python3 -m omnis_research --db data/research.sqlite3 search "persistent memory agent benchmark" --provider openalex --limit 10
python3 -m omnis_research --db data/research.sqlite3 export --out exports
python3 -m unittest discover -s tests -v
```

Use `OPENALEX_API_KEY` and/or `SEMANTIC_SCHOLAR_API_KEY` as environment variables where required. Do not put keys into frontend HTML, JavaScript, or commits. Check current API rate limits and terms before running collection jobs. Live provider calls have **not** yet been verified in this deployment.

## Data

Tables: `papers`, `discoveries`, `claims`, `experiments`, `runs`. Paper records deduplicate using normalized DOI when present; the fallback title/year digest is heuristic and can incorrectly merge or split records. Multiple discovery paths are preserved.

Claims carry `reported`, `reproduced`, or `proposed` types and separate review statuses. A user-selected `verified` status is a recorded label, **not automated proof**. Experiment outcomes include failures and inconclusive results, as well as passes.

Exports include CSVs and `MANIFEST.sha256.json`. Protect research databases and unpublished materials. This tool provides no login, access control, automated fact verification, or production server.

## Deployment architecture

- `anthronomics.site/research/`: static public overview, links, status, methodology.
- This CLI: runs separately in local, CI, or an explicitly configured worker.
- Future phase: reviewed JSON exports published as static files; API ingestion/jobs and admin workflows outside static hosting.

Do not add a Python server to the site just to serve this page. Do not modify the garden simulator's worker, quotas, or private staging token.

## Research tracks

Anthronomics; DMK; Lumen; spectral optimization; PMU coherence; hardware safeguards. Tags and project taxonomy are planned extensions; the v0.1 schema stores projects on experiment records.

## Revision ledger

- **v0.1.0, 2026-12-11:** Initial CLI, SQLite model, DOI normalization, OpenAlex/Semantic Scholar adapters, CSV SHA-256 exports, four offline regression tests, CI workflow, public portal. External calls and hosting remain unverified.
- **Next:** live provider contract tests, review queue, safer API credential handling, publication approval, searchable approved data, per-project taxonomy, CI automation.

Source: [OmnisVox/Anthronomics](https://github.com/OmnisVox/Anthronomics).
