#!/usr/bin/env python3
import json, sys
from pathlib import Path

ROOT = Path("/home/kcat/Repos/newspipe")

def emit(passed, detail):
    print(json.dumps({"passed": passed, "detail": detail}))

def read(rel):
    return (ROOT / rel).read_text()

def run_selection_single():
    text = read("orchestration/src/main/scala/newspipe/orchestration/cli/RunSelection.scala")
    passed = 'case RunSelection.Ingestion => List("ingestion")' in text and "identity-grouping" not in text
    emit(passed, "ingestion selects one plugin and no flow exists" if passed else "ingestion already selects a flow")

def no_flow_type():
    hits = [str(p.relative_to(ROOT)) for p in (ROOT / "orchestration/src").rglob("*.scala") if "case class Flow" in p.read_text() or "object Flow" in p.read_text()]
    emit(not hits, "no Flow type in orchestration" if not hits else "found: " + ",".join(hits))

def no_standalone_main():
    hits = [str(p.relative_to(ROOT)) for p in (ROOT / "pipelines").rglob("Main.scala") if "target" not in p.parts]
    emit(not hits, "no standalone entry point in any pipeline" if not hits else "found: " + ",".join(hits))

def pipelines_are_modules():
    text = read("orchestration/build.sbt")
    names = ["newspipe-ingestion", "newspipe-enrichment", "newspipe-identity-grouping", "newspipe-to-silver"]
    missing = [n for n in names if n not in text]
    emit(not missing, "the launcher imports all four pipelines as modules" if not missing else "missing: " + ",".join(missing))

def every_pipeline_has_build():
    builds = [p for p in (ROOT / "pipelines").rglob("build.sbt") if "target" not in p.parts]
    emit(len(builds) == 4, "four pipeline builds found: " + str(len(builds)))

{"run_selection_single": run_selection_single, "no_flow_type": no_flow_type, "no_standalone_main": no_standalone_main,
 "pipelines_are_modules": pipelines_are_modules, "every_pipeline_has_build": every_pipeline_has_build}[sys.argv[1]]()
