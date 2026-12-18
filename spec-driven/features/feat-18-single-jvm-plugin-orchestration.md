# feat-18: Single-JVM plugin orchestration

- Status: Proposed
- Created: 2026-12-19
- Feature ID: feat-18-single-jvm-plugin-orchestration

## Motivation

Running the pipelines currently means several JVMs (sbt plus a forked application per pipeline), each building its own Spark session with unbounded parallelism. On a single workstation this exhausts memory and freezes the machine, and the duplication grows with every new pipeline. The pipelines must stay independent of each other, yet share one JVM, one Spark session and one message queue.

## Synopsis

In scope: a runtime contract package, a Spark runtime plugin that owns a single Spark session, a modular queue plugin with a lean in-process adapter (a Kafka adapter may be added later in its infrastructure layer without changing pipeline code), an orchestration module that boots one JVM and runs every pipeline plugin concurrently with bounded resources, and migration of the existing ingestion and enrichment pipelines onto the plugin contract as independently versioned sbt packages. Kafka is removed from the runtime path, readiness checks and launcher status. Out of scope: the centralized logger (feat-19), distributed or multi-machine execution, LLM/AI inference (already removed), and changes to the Bronze/Silver/Gold table semantics delivered by feat-17.

## Requirements

1. One orchestrator process hosts every pipeline in a single JVM with exactly one Spark session and one message queue instance.
2. Each pipeline is a separately versioned package that depends only on the runtime contract, never on another pipeline or on a runtime plugin implementation.
3. The queue is a port; the lean in-process adapter is the default and a Kafka adapter can be added later without touching pipeline code.
4. Runtime packages are published by sbt and consumed as ordinary dependencies.
5. Resource use is bounded: fixed Spark parallelism, bounded worker pools and a bounded queue with backpressure, so a run cannot exhaust the host.
6. Removing Kafka does not remove durability: Bronze remains the durable record and unenriched items can be replayed on startup.
7. The orchestrator starts and stops all plugins within the NewsPipe process lifecycle; no daemon or scheduler survives exit.
8. Pipeline behaviour and tests stay equivalent to the current separate-process pipelines.

## Acceptance criteria

1. `scripts/newspipe run both` starts one JVM child, and only one Spark session is created (one Spark UI, one context).
2. The pipeline packages have no dependency on each other and no dependency on a runtime plugin implementation beyond the contract.
3. Swapping the in-process queue adapter for a stub Kafka adapter requires no pipeline source change.
4. A run on the 12-core/8 GiB host completes a poll cycle without the memory exhaustion seen before.
5. No Kafka readiness probe, consumer group or offset logic remains in the runtime path or launcher status.
6. An item left unenriched in Bronze is replayed after restart.
7. `scripts/newspipe down` leaves no orchestrator, pipeline thread or Spark process running.
8. Both pipelines' test suites pass under the plugin packaging.

## Tests

| Test | Expected | Passed/Failed |
|---|---|---|
| `scripts/newspipe run both` then count JVM children | one application JVM | Pending |
| Spark UI / SparkContext probe | exactly one session | Pending |
| dependency graph check on pipeline packages | no pipeline-to-pipeline edge | Pending |
| queue adapter substitution probe | pipelines compile unchanged | Pending |
| memory probe during a poll cycle | bounded, no swap exhaustion | Pending |
| `grep -RIn kafka` on runtime path and launcher status | no hits | Pending |
| restart replay probe | unenriched Bronze rows processed | Pending |
| `scripts/newspipe down` then process probe | no children left | Pending |
| `cd pipelines/ingestion && sbt test` / `cd pipelines/enrichment && sbt test` | all tests pass | Pending |

## Edge cases

| Edge case | Handled? | How |
|---|---|---|
| One pipeline plugin fails while another runs | Planned | Failure isolated to its loop; orchestrator reports and keeps other plugins alive. |
| Queue full under a slow consumer | Planned | Backpressure on the producer; no unbounded buffering. |
| Orchestrator killed abruptly | Planned | Durable Bronze replays unenriched items on next start. |
| New pipeline added later | Planned | Depends only on the contract and is registered in orchestration. |
| Queue adapter swapped to Kafka later | Planned | Port unchanged; adapter lives in the queue plugin infrastructure. |
| Spark session requested twice | Planned | Runtime returns the single existing session. |

## Implementation status

Proposed. No baseline DTR, CU draft or ITR exists yet. A fresh `dtr-builder` baseline of the pipelines, plugins and orchestration structure is required before CU drafting; record the DTR path and ITR directory here once produced. Move to In Progress when CUs are assigned; Implemented only after all waves finish and E2E verification is green.
