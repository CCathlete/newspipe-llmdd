# feat-18: Single-JVM plugin orchestration and centralized logging

- Status: Implemented
- Created: 2026-12-19
- Feature ID: feat-18-single-jvm-plugin-orchestration
- Board: https://github.com/users/CCathlete/projects/3/
- Work item: Feature 14 https://github.com/CCathlete/newspipe-llmdd/issues/14

## Motivation

Running the pipelines currently means several JVMs (sbt plus a forked application per pipeline), each building its own Spark session with unbounded parallelism. On a single workstation this exhausts memory and freezes the machine, and the duplication grows with every new pipeline. The pipelines must stay independent of each other, yet share one JVM, one Spark session and one message queue.

## Synopsis

In scope: a runtime contract package, a Spark runtime plugin that owns a single Spark session, a modular queue plugin with a lean in-process adapter (a Kafka adapter may be added later in its infrastructure layer without changing pipeline code), an orchestration module that boots one JVM and runs every pipeline plugin concurrently with bounded resources, and migration of the existing ingestion and enrichment pipelines onto the plugin contract as independently versioned sbt packages. Kafka is removed from the runtime path, readiness checks and launcher status. Also in scope: a centralized logger plugin that receives structured events from every plugin over gRPC, persists them in embedded SQLite and renders colorful animated console output. Out of scope: distributed or multi-machine execution, LLM/AI inference (already removed), and changes to the Bronze/Silver/Gold table semantics delivered by feat-17.

## Requirements

1. One orchestrator process hosts every pipeline in a single JVM with exactly one Spark session and one message queue instance.
2. Each pipeline is a separately versioned package that depends only on the runtime contract, never on another pipeline or on a runtime plugin implementation.
3. The queue is a port; the lean in-process adapter is the default and a Kafka adapter can be added later without touching pipeline code.
4. Runtime packages are published by sbt and consumed as ordinary dependencies.
5. Resource use is bounded: fixed Spark parallelism, bounded worker pools and a bounded queue with backpressure, so a run cannot exhaust the host.
6. Removing Kafka does not remove durability: Bronze remains the durable record and unenriched items can be replayed on startup.
7. The orchestrator starts and stops all plugins within the NewsPipe process lifecycle; no daemon or scheduler survives exit.
8. Pipeline behaviour and tests stay equivalent to the current separate-process pipelines.
9. Every plugin can emit structured log events through a probe without knowing where they are rendered; probes deliver to one central logger over gRPC.
10. The central logger persists every accepted event in an embedded SQLite database and renders colorful animations for live events, degrading to plain lines when not attached to a terminal.
11. A probe never blocks pipeline execution: bounded buffer, drop-oldest policy, an exposed dropped counter and a stderr fallback when the logger is unreachable.
12. The logger starts and stops with orchestration; no daemon survives exit, and events from all pipelines appear in one ordered stream with source and severity.

## Acceptance criteria

1. `scripts/newspipe run both` starts one JVM child, and only one Spark session is created (one Spark UI, one context).
2. The pipeline packages have no dependency on each other and no dependency on a runtime plugin implementation beyond the contract.
3. Swapping the in-process queue adapter for a stub Kafka adapter requires no pipeline source change.
4. A run on the 12-core/8 GiB host completes a poll cycle without the memory exhaustion seen before.
5. No Kafka readiness probe, consumer group or offset logic remains in the runtime path or launcher status.
6. An item left unenriched in Bronze is replayed after restart.
7. `scripts/newspipe down` leaves no orchestrator, pipeline thread or Spark process running.
8. Both pipelines' test suites pass under the plugin packaging.
9. Events from two pipeline plugins appear in one console stream with their source names, and every rendered event is present in SQLite with timestamp, source, level and message.
10. In a pseudo-terminal the renderer animates (colors and a live status line); piped output contains no ANSI escapes.
11. With the logger stopped, pipelines keep running through the stderr fallback without blocking; a flooded probe drops by policy and reports the dropped count.
12. `scripts/newspipe down` stops the logger and leaves no process or open database handle.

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
| Two plugins emit; read console and SQLite | both sources present, persisted | Pending |
| Renderer under a pseudo-TTY | ANSI sequences and animation frames | Pending |
| Renderer piped through `cat` | no ANSI escapes | Pending |
| Kill the logger, keep emitting | pipeline continues, stderr fallback | Pending |
| Emit beyond buffer capacity | dropped counter grows, no blocking | Pending |

## Edge cases

| Edge case | Handled? | How |
|---|---|---|
| One pipeline plugin fails while another runs | Planned | Failure isolated to its loop; orchestrator reports and keeps other plugins alive. |
| Queue full under a slow consumer | Planned | Backpressure on the producer; no unbounded buffering. |
| Orchestrator killed abruptly | Planned | Durable Bronze replays unenriched items on next start. |
| New pipeline added later | Planned | Depends only on the contract and is registered in orchestration. |
| Queue adapter swapped to Kafka later | Planned | Port unchanged; adapter lives in the queue plugin infrastructure. |
| Spark session requested twice | Planned | Runtime returns the single existing session. |
| Logger slow or paused | Planned | Bounded buffer drops oldest and counts drops. |
| Broken gRPC connection | Planned | Probe falls back to stderr and retries with backoff. |
| Concurrent SQLite writers | Planned | Single writer thread batches inserts; readers see committed rows. |
| Terminal resized during animation | Planned | Renderer re-reads width each frame. |

## Implementation status

Proposed. No baseline DTR, CU draft or ITR exists yet. A fresh `dtr-builder` baseline of the pipelines, plugins and orchestration structure is required before CU drafting; record the DTR path and ITR directory here once produced. Move to In Progress when CUs are assigned; Implemented only after all waves finish and E2E verification is green.

## Phase: newspipe launcher installation
- Work item: User Story 15 https://github.com/CCathlete/newspipe-llmdd/issues/15

- Status: Planned
- Requested: 2026-12-19

The assembled jar must install a `newspipe` launcher on the Designer's PATH on every rebuild. The launcher execs `java -jar <absolute path to newspipe-orchestrator.jar> "$@"`, is written to `~/.local/bin/newspipe` and marked executable. Rebuilding (`sbt assembly`) reinstalls it, and an alternate install directory can be supplied for testing.

Acceptance: after `sbt assembly`, `~/.local/bin/newspipe` exists and is executable; running `newspipe infra status` reaches the jar; with an override install directory the launcher is written there.
