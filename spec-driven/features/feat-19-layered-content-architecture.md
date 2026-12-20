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

## Phase: ingestion and enrichment flows with standalone pipeline entry points

- Status: Implemented
- Phase ID: feat-19-flows-and-standalone-pipelines
- Work item: User Story 52 https://github.com/CCathlete/newspipe-llmdd/issues/52
- Requested: 2026-12-20

### Synopsis

The `ingestion` and `enrichment` flags currently select one plugin each. They must select flows: the ingestion flow runs ingestion, then identity_grouping, then to_silver; the enrichment flow runs enrichment today and is modelled as an ordered flow so more pipelines can be appended later without a CLI change. Every pipeline stays an independently buildable and runnable sbt module, and the launcher imports the pipelines as modules instead of owning their code.

### Requirements

1. A flow is an ordered list of plugins. The orchestration module defines the flows and the CLI flags select them.
2. `run ingestion` runs the ingestion flow in dependency order: ingestion, identity_grouping, to_silver.
3. `run enrichment` runs the enrichment flow. It contains only enrichment today and accepts more pipelines later without changing the CLI.
4. `run all` runs every flow and starts each pipeline once, with no duplicate starts.
5. Every pipeline remains its own sbt module: it builds and its tests pass from its own directory.
6. Every pipeline can run by itself: each module has a standalone entry point that assembles a minimal runtime (one Spark session, in-process queue, stderr log probe) and runs the pipeline without the orchestrator.
7. The launcher consumes the pipelines as importable modules (sbt dependencies plus registered plugins) and never copies their sources.

### Acceptance criteria

1. `newspipe run ingestion` starts exactly ingestion, identity-grouping and to-silver, in that order, and not enrichment.
2. `newspipe run enrichment` starts exactly enrichment and not the ingestion flow.
3. `newspipe run all` starts all four pipelines exactly once.
4. `sbt test` passes in each pipeline directory on its own.
5. The standalone entry point in each pipeline directory runs that pipeline without the orchestrator.
6. Adding a pipeline to the enrichment flow requires changing only the flow definition.

### Tests

| Test | Expected | Passed/Failed |
|---|---|---|
| `newspipe run ingestion` plugin start line | ingestion, identity-grouping, to-silver in order | Pending |
| `newspipe run enrichment` plugin start line | enrichment only | Pending |
| `newspipe run all` plugin start line | four plugins, no duplicates | Pending |
| per-pipeline `sbt test` | all green | Pending |
| per-pipeline standalone run | pipeline loop starts and stops without the orchestrator | Pending |

### Edge cases

| Edge case | Handled? | How |
|---|---|---|
| Same pipeline listed in two flows | Planned | `run all` starts each pipeline once by name. |
| Flow order matters (to_silver needs groups) | Planned | Flows list pipelines in dependency order. |
| Standalone run without the object store | Planned | Readiness gate reports and the pipeline retries without crashing. |
| Standalone Spark session | Planned | Exactly one session per standalone process. |
| Empty flow | Planned | Rejected at parse time. |

## Phase: gold-only enrichment and per-stage status totals

- Status: Planned
- Phase ID: feat-19-gold-only-enrichment-and-stage-totals
- Work item: User Story 53 https://github.com/CCathlete/newspipe-llmdd/issues/53
- Requested: 2026-12-20

### Synopsis

Enrichment still writes its output to the retired bronze and silver enrichment tables, recreating data the layered architecture removed. Its only output must be gold. In the same cycle the animated status line must summarize every running stage with a pending count and a successful count, in one generic format for any pipeline in the selected flow, replacing the single aggregate queue number that is otherwise the only visible signal.

### Requirements

1. Enrichment writes only the gold table. The bronze/enrichment and silver/enrichment tables are retired: no code path or configuration reads or writes them.
2. The animated status line shows, for every running stage, `pending=<n> ok=<n>`: rows known but not yet processed, and rows processed successfully since the process started.
3. The format is generic. It renders whatever stages the selected flow started, with no stage-specific code in the renderer: the enrichment flow shows an enrichment segment today, and the ingestion flow shows ingestion, identity-grouping and to-silver segments.
4. Pending counts discovered-but-unfinished work (the in-process queue depth of a queue-fed stage counts here). Ok increments only on success, never on failure.
5. Counters are thread-safe, monotonic per process, reset per process, and exposed through the runtime contract so a plugin increments them without depending on the logger, the orchestrator or another pipeline.
6. The old aggregate queue number is replaced by the per-stage pending counts.
7. Every stage title is painted in its own stable colour: distinct per pipeline and identical across runs.

### Acceptance criteria

1. After a run, only gold gained rows; the bronze and silver enrichment paths stay absent.
2. No active configuration or source names the bronze or silver enrichment paths.
3. The status line renders one `pending=... ok=...` segment per running stage, and the numbers change during a run.
4. `newspipe run enrichment` shows an enrichment segment; `newspipe run ingestion` shows the three bronze segments.
5. A unit test proves that concurrent increments are not lost and that a failed row does not increment ok.
6. Two different stage names render in different ANSI colours, and one name renders the same colour on every run.

### Tests

| Test | Expected | Passed/Failed |
|---|---|---|
| run the flows, then list the lakehouse | only gold/enrichment exists among enrichment outputs | Pending |
| `grep -rn 'enrichment' conf` | no bronze or silver enrichment path | Pending |
| `newspipe run enrichment` status line | enrichment pending/ok segment, changing | Pending |
| `newspipe run ingestion` status line | ingestion, identity-grouping, to-silver segments | Pending |
| concurrent increment test | final count equals increments; failures not counted | Pending |
| renderer colour test | two stage names differ, one name is stable | Pending |

### Edge cases

| Edge case | Handled? | How |
|---|---|---|
| A stage is not part of the selected flow | Planned | No segment is rendered for it. |
| Many plugins increment at once | Planned | Atomic counters; no lost updates. |
| A row fails processing | Planned | Ok does not advance; the failure is logged. |
| Long-running process | Planned | Counters are cumulative and monotonic until restart. |
| Backlog larger than the queue capacity | Planned | Pending reflects queue depth plus items in flight. |
| Enrichment run with no gold sink available | Planned | The failure is logged and ok does not advance. |
| Many stages | Planned | The palette cycles deterministically by stage name. |
