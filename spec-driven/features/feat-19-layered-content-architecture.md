# feat-19: Layered content architecture across bronze, silver and gold

- Status: In Progress
- Created: 2026-12-20
- Feature ID: feat-19-layered-content-architecture
- Board: https://github.com/users/CCathlete/projects/3/
- Work item: Feature 47 https://github.com/CCathlete/newspipe-llmdd/issues/47

## Motivation

The pipelines currently mix storage layers with pipeline roles: ingestion and enrichment both write and read Bronze, deduplication is absent, and enrichment reads its own output table instead of a clean content source. The result is duplicated content in the lakehouse and replay paths that cannot tell raw content from enriched content. This feature separates the content lifecycle into bronze, silver and gold so each pipeline has one job, content is deduplicated once, and enrichment consumes content from a single clean source.

## Synopsis

In scope: organizing the pipeline trees by data layer (bronze, silver, gold), each layer split into an inner_layer and a between_layers grouping; ingestion as a bronze between-layers pipeline; a bronze inner-layer pipeline named identity_grouping that deduplicates content into identity groups keyed by content hash and referenced by file pointer; a bronze between-layers pipeline named to_silver that writes identity-group representatives into a content table in silver; and enrichment as a gold inner-layer pipeline that streams content from the silver content table. Silver hosts the content table only; no silver pipeline is required now. Out of scope: sanitation in silver, changes to the enrichment analyzers, and distributed execution.

## Requirements

1. Pipelines are organized by data layer: bronze, silver and gold. Each layer has an inner_layer grouping and a between_layers grouping, and a pipeline belongs to exactly one of them.
2. Ingestion is a bronze between-layers pipeline: it acquires raw feed content and stores it durably as files addressed by pointer.
3. The bronze inner-layer pipeline identity_grouping deduplicates content: files with identical content form one identity group keyed by the content hash, and a group records its member files by pointer and hash.
4. The bronze between-layers pipeline to_silver writes the pointer of each identity-group representative into a content table in silver.
5. Silver holds the content table. No silver pipeline is required now; sanitation may be added there later.
6. Enrichment is a gold inner-layer pipeline: it reads representative pointers from the silver content table and streams the content for enrichment.
7. Every pipeline remains independently runnable and the single-JVM orchestration can host all of them together.
8. Identity grouping is idempotent: re-running it over the same files produces the same groups and never creates a second group for one content.

## Acceptance criteria

1. Ingesting the same content twice through different pointers yields exactly one identity group with two member pointers.
2. The silver content table contains exactly one row per identity-group representative, with no duplicate content.
3. Enrichment reads content only from the silver content table, never from bronze.
4. Ingestion alone writes no rows to silver.
5. Re-running the whole flow leaves identity-group counts and silver rows unchanged.
6. Each layer pipeline runs standalone and all of them run together under one orchestrator.

## Tests

| Test | Expected | Passed/Failed |
|---|---|---|
| Ingest the same item twice, then run identity_grouping | one group, two member pointers | Pending |
| Run to_silver after grouping | one silver row per group representative | Pending |
| Run enrichment against silver | enriched outputs carry representative content | Pending |
| Re-run the full flow | group and silver counts unchanged | Pending |
| `newspipe run all` with every layer pipeline | all pipelines start in one JVM | Pending |
| Ingest only, then inspect silver | silver unchanged | Pending |

## Edge cases

| Edge case | Handled? | How |
|---|---|---|
| Identical content from different feeds | Planned | One group keyed by content hash; every source pointer is kept as a member. |
| Hash collision | Planned | A candidate group is confirmed by comparing content bytes, not the hash alone. |
| Empty bronze input | Planned | identity_grouping writes no groups; to_silver writes no rows. |
| Silver content table missing on first run | Planned | to_silver creates it before writing. |
| Enrichment running while to_silver writes | Planned | Bounded queue with backpressure; enrichment reads committed rows only. |
| Member file removed after grouping | Planned | The pointer is reported missing; the group is not silently dropped. |
| Re-run over an existing lakehouse | Planned | Grouping and silver writes are idempotent upserts. |

## Implementation status

In Progress. Waves cu-001 through cu-006 were implemented in parent commit
0f94540: pipelines restructured into bronze/silver/gold, identity_grouping
and to_silver added, ingestion writes content files with pointer rows,
enrichment replays silver content, and the orchestrator registers all four
plugins. ITR frames live in `.LLMDD/ITRS/feat-19-layered-content-architecture/`
with the baseline at
`.LLMDD/DTRS/feat-19-layered-content-architecture/newspipe.dtr`; the
hypothesis record is under `.LLMDD/ITRS/feat-19-layering/`. The feature stays
In Progress until the full bronze > silver > gold flow is verified end to end
against the lakehouse.

Child work items:
- User Story 48 https://github.com/CCathlete/newspipe-llmdd/issues/48 (wave 1: layer tree layout)
- User Story 49 https://github.com/CCathlete/newspipe-llmdd/issues/49 (wave 2: identity grouping and silver publication)
- User Story 50 https://github.com/CCathlete/newspipe-llmdd/issues/50 (wave 3: ingestion content pointers and enrichment silver replay)
- User Story 51 https://github.com/CCathlete/newspipe-llmdd/issues/51 (wave 4: orchestrator registry and build modules)
