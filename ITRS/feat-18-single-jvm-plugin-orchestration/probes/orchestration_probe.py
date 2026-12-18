#!/usr/bin/env python3
import json, sys
from pathlib import Path
ROOT = Path("/home/kcat/Repos/newspipe")

def emit(passed, detail):
    print(json.dumps({"passed": passed, "detail": detail}))

def read(rel):
    return (ROOT / rel).read_text()

def launcher():
    t = read("scripts/newspipe")
    emit('"both"' in t and "start(" in t, "launcher starts pipeline children (run both)")

def fork():
    a = read("pipelines/ingestion/build.sbt"); b = read("pipelines/enrichment/build.sbt")
    emit("run / fork := true" in a and "run / fork := true" in b, "both pipelines fork a separate JVM")

def sessions():
    a = read("pipelines/ingestion/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala")
    b = read("pipelines/enrichment/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala")
    emit("SparkSession.builder()" in a and "SparkSession.builder()" in b, "both containers build their own SparkSession")

def unbounded():
    t = read("conf/ingestion.conf") + read("conf/enrichment.conf")
    emit(t.count('master = "local[*]"') == 2, "both Spark configs use local[*]")

def kafka():
    t = read("scripts/newspipe") + read("conf/ingestion.conf")
    emit("kafka" in t.lower() and "9092" in t, "launcher/status and ingestion config are Kafka-coupled")

def greenfield():
    emit(not (ROOT / "plugins").exists() and not (ROOT / "orchestration").exists(),
         "no plugins/ or orchestration/ package exists yet")

def coordinates():
    dtr = read(".LLMDD/DTRS/feat-18-single-jvm-plugin-orchestration/newspipe.dtr")
    keys = ["FILE.scripts/newspipe", "FILE.pipelines/ingestion/build.sbt", "FILE.pipelines/enrichment/build.sbt",
            "FILE.conf/ingestion.conf", "FILE.conf/enrichment.conf",
            "FILE.pipelines/ingestion/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala",
            "FILE.pipelines/enrichment/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala"]
    missing = [k for k in keys if k + "=" not in dtr]
    emit(not missing, "all 7 orchestration coordinates present" if not missing else "missing " + ",".join(missing))

{"launcher": launcher, "fork": fork, "sessions": sessions, "unbounded": unbounded,
 "kafka": kafka, "greenfield": greenfield, "coordinates": coordinates}[sys.argv[1]]()
