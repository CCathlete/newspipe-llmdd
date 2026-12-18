# feat-19: Centralized animated logger plugin

- Status: Proposed
- Created: 2026-12-19
- Feature ID: feat-19-centralized-animated-logger

## Motivation

Each pipeline currently logs independently to its own console stream, so interleaved output from several pipelines is unreadable and nothing is persisted for later inspection. A single central logger, fed by lightweight probes in every plugin, should store events durably and render a legible, animated console view without ever slowing a pipeline.

## Synopsis

In scope: a logger plugin package with a central server and a probe client; probes send structured events over gRPC; the server persists events in an embedded SQLite database and renders them to the console with colorful animations (plain text when the output is not a terminal); bounded buffering and drop accounting so a probe never blocks its pipeline; lifecycle owned by orchestration. Out of scope: log shipping to external systems, dashboards or web UIs, alerting, and any change to pipeline business logic.

## Requirements

1. Every plugin can emit structured log events through a probe without knowing where they are rendered.
2. Probes deliver events to one central logger over gRPC.
3. The central logger persists every accepted event in an embedded SQLite database.
4. The console renderer shows colorful animations for live events (level colors, per-pipeline counters, activity indicator) and degrades to plain lines when not attached to a terminal.
5. A probe never blocks pipeline execution: bounded buffer, drop-oldest policy and an exposed dropped-event counter, with a local stderr fallback when the logger is unreachable.
6. The logger starts and stops with the orchestrator; no daemon survives exit.
7. Events from all pipelines appear in one ordered stream with their source and severity.

## Acceptance criteria

1. Events emitted by two different pipeline plugins appear in the same console stream with their source names.
2. Every rendered event is present in the SQLite database with timestamp, source, level and message.
3. In a pseudo-terminal the renderer animates (colors and a live status line); piped output contains no ANSI escapes.
4. With the logger stopped, pipelines keep running and the probe writes to stderr without blocking.
5. A flooded probe drops events by policy and reports the dropped count.
6. `scripts/newspipe down` stops the logger and leaves no process or open database handle.
7. The logger plugin is consumed as a versioned sbt package and is optional for a pipeline plugin.

## Tests

| Test | Expected | Passed/Failed |
|---|---|---|
| Two plugins emit events; read console and SQLite | both sources present, persisted | Pending |
| Run renderer under a pseudo-TTY | ANSI sequences and animation frames present | Pending |
| Pipe renderer output through `cat` | no ANSI escapes | Pending |
| Kill the logger, keep emitting | pipeline continues, stderr fallback lines | Pending |
| Emit beyond buffer capacity | dropped counter grows, no blocking | Pending |
| `scripts/newspipe down` then process/db probe | no process, database closed | Pending |
| Dependency check on a pipeline plugin | logger optional, contract-only coupling | Pending |

## Edge cases

| Edge case | Handled? | How |
|---|---|---|
| Logger slow or paused | Planned | Bounded buffer drops oldest and counts drops. |
| Broken gRPC connection | Planned | Probe falls back to stderr and retries with backoff. |
| Non-UTF8 or huge message | Planned | Fixed truncation and replacement policy before sending. |
| Concurrent writers to SQLite | Planned | Single writer thread batches inserts; readers see committed rows. |
| Terminal resized during animation | Planned | Renderer re-reads width each frame. |
| Event burst at startup | Planned | Buffer drains in order; no reordering across sources. |

## Implementation status

Proposed. No baseline DTR, CU draft or ITR exists yet. It depends on the plugin packaging and orchestration delivered by feat-18; a fresh `dtr-builder` baseline is required before CU drafting. Record the DTR path and ITR directory here once produced. Move to In Progress when CUs are assigned; Implemented only after all waves finish and E2E verification is green.
