# feat-17: Generic deterministic enrichment

- Status: Implemented
- Created: 2026-12-18
- Feature ID: feat-17-generic-deterministic-enrichment
- Board: https://github.com/users/CCathlete/projects/3/
- Work item: Feature 13 https://github.com/CCathlete/newspipe-llmdd/issues/13

## Motivation

The enrichment pipeline currently depends on an LLM harness for every item: it is slow, non-deterministic, costs credits, and its fixed output fields (summary, countries, geo area, topics, actors, urgency) cannot follow the topics of whatever the collector ingests. NewsPipe needs enrichment that is deterministic, offline, multilingual and open to new analyzers, with normalized layers that later analytics can query.

## Synopsis

In scope: deterministic enrichment of collected RSS items using offline analytics libraries; a generic open-ended enrichment record; JSON storage at Bronze; normalized Silver tables; aggregate Gold tables; multilingual handling; removal of the LLM enrichment adapters and their model readiness probes. Out of scope: LLM/AI inference of any kind, external network calls during enrichment, changes to the ingestion collector or Kafka topics, redesign of the relevance-classification pipeline, and final Gold aggregate definitions (refined in later phases).

## Requirements

1. Enrichment must be deterministic and offline: identical input yields identical output and no LLM or remote inference is invoked.
2. The enriched record must be generic: a small fixed core plus an open map of named attributes, so a new analyzer adds data without a schema change.
3. The system must handle multilingual items and record the detected language.
4. Bronze must retain the generic enriched payload as JSON; Silver must normalize it into queryable long-format tables; Gold must provide aggregate counters derived from Silver.
5. Identity, ordering and dedupe of collected items must be preserved.
6. Analyzer failures must be contained per item and reported as data, never aborting the batch.
7. Readiness must no longer depend on a model provider.
8. Normalized and aggregate schemas may be refined in later phases without breaking Bronze consumers.

## Acceptance criteria

1. The enrichment pipeline source contains no LLM/opencode client and no model readiness probe.
2. One ingested item yields one generic record with a detected language, an extractive summary and a JSON attribute map; a new analyzer key needs no schema migration.
3. Non-English items are enriched: at least English, German, French, Spanish and Portuguese text is detected and receives the same facets.
4. Running the same fixture batch twice yields byte-identical attribute JSON.
5. Bronze holds the generic JSON payload; Silver holds one row per (item, attribute, label) with scores; Gold holds per-day counters by language, topic, country and publisher.
6. Re-ingesting an item id does not duplicate enrichment rows.
7. A malformed or throwing analyzer is recorded as a per-item diagnostic while the remaining items still complete.
8. Startup succeeds with only Kafka and object storage ready.
9. Both pipelines compile and their test suites pass; relevance-classification sources are unchanged.

## Tests

| Test | Expected | Passed/Failed |
|---|---|---|
| `grep -RIn 'opencode' pipelines/enrichment/src/main` | no lines | Pending |
| `cd pipelines/enrichment && sbt test` | all tests pass | Pending |
| Determinism fixture: enrich the same batch twice | identical facets JSON | Pending |
| Multilingual fixtures (de/fr/es/pt) | every item enriched with a detected language | Pending |
| Bronze/Silver/Gold round trip | JSON at Bronze, exploded rows at Silver, counters at Gold | Pending |
| Re-ingest the same item id | no duplicate Silver rows | Pending |
| `cd pipelines/ingestion && sbt test` | all tests pass | Pending |
| `git diff --name-only` on relevance-classification sources | no paths | Pending |

## Edge cases

| Edge case | Handled? | How |
|---|---|---|
| Empty description | Planned | Summary falls back to the title; facets are still emitted. |
| Unknown language | Planned | Language recorded as `und`; analyzers still run. |
| Very long content | Planned | Text is truncated deterministically before analysis. |
| Duplicate item id | Planned | Existing enrichment row is replaced, never duplicated. |
| Analyzer throws or returns malformed data | Planned | Per-item diagnostic facet; the batch continues. |
| Non-UTF8 bytes | Planned | Decoded with a fixed replacement policy. |
| Mixed-language text | Planned | One detected language with its best score; facet evidence is kept. |
| New analyzer added | Planned | Appears as a new key in the attribute map; no schema migration. |
| Clock-dependent output | Planned | Timestamps live outside facets so determinism holds. |

## Implementation status

Implemented. CUs cu-001..cu-008 compiled under
`.LLMDD/ITRS/feat-17-generic-deterministic-enrichment/` and merged in commit
`fe53a37`; waves 1-5 converged with zero escalations (waves 3 and 5 hit coder
timeouts that the code lead completed and re-verified). Independent re-run:
enrichment `sbt test` 43/43 green (11 suites), ingestion `sbt test` 55/55 green;
no opencode residue in enrichment main sources. Follow-up: cu-003's ACCEPTANCE
prove `grep -c '"topics"'` is defective (prints 2; the semantic check
`grep -c '"topics" ->'` prints 1) and should be corrected in a future frame
revision.
