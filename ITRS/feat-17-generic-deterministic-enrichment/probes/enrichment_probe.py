#!/usr/bin/env python3
"""Deterministic probes for the feat-17 enrichment redesign hypothesis."""
import json
import sys
from pathlib import Path

ROOT = Path("/home/kcat/Repos/newspipe")


def emit(passed: bool, detail: str) -> None:
    print(json.dumps({"passed": passed, "detail": detail}))


def read(rel: str) -> str:
    return (ROOT / rel).read_text()


def fixed_schema() -> None:
    text = read("pipelines/enrichment/src/main/scala/newspipe/domain/models/Enrichment.scala")
    fields = [f for f in ["summary", "countries", "geoArea", "topics", "actors", "urgency", "language"] if f in text]
    emit(len(fields) == 7, "Enrichment.scala hard-codes " + ",".join(fields))


def llm_coupling() -> None:
    client = ROOT / "pipelines/enrichment/src/main/scala/newspipe/infrastructure/llm-data-enricher/OpenCodeCliClient.scala"
    ports = read("pipelines/enrichment/src/main/scala/newspipe/application/ports/Ports.scala")
    container = read("pipelines/enrichment/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala")
    emit(client.is_file() and "EnrichmentPort" in ports and "OpenCodeCliClient" in container,
         "OpenCodeCliClient implements EnrichmentPort and is wired in AppContainer")


def deps() -> None:
    text = read("pipelines/enrichment/build.sbt")
    have = [d for d in ["spark-sql", "circe", "scalatest"] if d in text]
    emit(len(have) == 3, "build.sbt already provides " + ",".join(have))


def delta_schema() -> None:
    text = read("pipelines/enrichment/src/main/scala/newspipe/infrastructure/bronze/DeltaMergeSink.scala")
    cols = [c for c in ["summary", "countries", "geo_area", "topics", "actors", "urgency", "language"] if c in text]
    emit(len(cols) == 7, "Delta sink writes fixed enrichment columns " + ",".join(cols))


def tests() -> None:
    files = sorted((ROOT / "pipelines/enrichment/src/test").rglob("*.scala"))
    emit(len(files) >= 5, str(len(files)) + " enrichment test files form the regression baseline")


def coordinates() -> None:
    dtr = read(".LLMDD/DTRS/feat-17-generic-deterministic-enrichment/newspipe.dtr")
    keys = [
        "FILE.pipelines/enrichment/src/main/scala/newspipe/domain/models/Enrichment.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/domain/models/BronzeUnit.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/application/services/EnrichmentService.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/application/ports/Ports.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/infrastructure/bronze/DeltaMergeSink.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/infrastructure/llm-data-enricher/OpenCodeCliClient.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala",
        "FILE.pipelines/enrichment/src/main/scala/newspipe/control/entryPoint/Main.scala",
        "FILE.pipelines/enrichment/build.sbt",
    ]
    missing = [k for k in keys if k + "=" not in dtr]
    emit(not missing, "all 9 redesign coordinates present in the feat-17 DTR" if not missing else "missing " + ",".join(missing))


def multilingual() -> None:
    text = read("pipelines/enrichment/src/main/scala/newspipe/domain/models/Enrichment.scala")
    build = read("pipelines/enrichment/build.sbt")
    detector = [k for k in ["lingua", "langdetect", "language-detector"] if k in build]
    emit('"en"' in text and not detector,
         "language is hard-coded to en and no language detector dependency exists")


HANDLERS = {
    "schema": fixed_schema,
    "llm": llm_coupling,
    "deps": deps,
    "delta": delta_schema,
    "tests": tests,
    "coordinates": coordinates,
    "multilingual": multilingual,
}

if __name__ == "__main__":
    HANDLERS[sys.argv[1]]()
