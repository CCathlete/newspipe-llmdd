#!/usr/bin/env python3
import json, sys
from pathlib import Path

ROOT = Path("/home/kcat/Repos/newspipe")

def emit(passed, detail):
    print(json.dumps({"passed": passed, "detail": detail}))

def read(rel):
    return (ROOT / rel).read_text()

def enrichment_writes_bronze():
    text = read("pipelines/gold/inner_layer/enrichment/src/main/scala/newspipe/enrichment/control/dependencyInjection/AppContainer.scala")
    passed = "DeltaEnrichmentSink(spark, env.bronzePath)" in text
    emit(passed, "enrichment still constructs a bronze merge sink" if passed else "no bronze sink in enrichment")

def service_takes_three_sinks():
    hits = [str(p.relative_to(ROOT)) for p in (ROOT / "pipelines/gold/inner_layer/enrichment/src/main").rglob("*.scala") if "BronzeMergeSink" in p.read_text() and "SilverSink" in p.read_text()]
    emit(bool(hits), "EnrichmentService still needs bronze and silver sinks" if hits else "service already gold-only")

def no_stage_metrics():
    hits = [str(p.relative_to(ROOT)) for base in ("plugins/runtime-contract/src", "orchestration/src") for p in (ROOT / base).rglob("*.scala") if "StageMetrics" in p.read_text()]
    emit(not hits, "no per-stage metrics exist" if not hits else "found: " + ",".join(hits))

def status_queue_only():
    text = read("orchestration/src/main/scala/newspipe/orchestration/Orchestrator.scala")
    passed = "queue=" in text and "pending=" not in text
    emit(passed, "the status line still shows only the aggregate queue number" if passed else "status already has per-stage pending")

def no_stage_colours():
    hits = [str(p.relative_to(ROOT)) for p in (ROOT / "plugins/logger/src/main").rglob("*.scala") if "stageColor" in p.read_text() or "palette" in p.read_text()]
    emit(not hits, "no per-stage colour logic exists" if not hits else "found: " + ",".join(hits))

{"enrichment_writes_bronze": enrichment_writes_bronze, "service_takes_three_sinks": service_takes_three_sinks,
 "no_stage_metrics": no_stage_metrics, "status_queue_only": status_queue_only, "no_stage_colours": no_stage_colours}[sys.argv[1]]()
