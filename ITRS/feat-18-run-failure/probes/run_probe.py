#!/usr/bin/env python3
import json, sys, zipfile
from pathlib import Path
ROOT = Path("/home/kcat/Repos/newspipe")

def emit(passed, detail):
    print(json.dumps({"passed": passed, "detail": detail}))

def read(rel):
    return (ROOT / rel).read_text()

def launcher_no_logback():
    script = Path.home() / ".local" / "bin" / "newspipe"
    text = script.read_text() if script.exists() else ""
    emit("logback" not in text, "launcher passes no logback configuration" if "logback" not in text else "launcher passes logback")

def logback_warn():
    t = read("conf/logback.xml")
    emit('<root level="WARN">' in t, "repository logback root is WARN" if '<root level="WARN">' in t else "repository logback root is not WARN")

def jar_logback():
    jar = ROOT / "orchestration/target/newspipe-orchestrator.jar"
    names = zipfile.ZipFile(jar).namelist() if jar.exists() else []
    embedded = [n for n in names if n.endswith("logback.xml")]
    emit(not embedded, "jar embeds no logback.xml, so logback defaults to DEBUG" if not embedded else "jar embeds " + ",".join(embedded[:3]))

def s3a_before_replay():
    t = read("pipelines/enrichment/src/main/scala/newspipe/control/dependencyInjection/AppContainer.scala")
    s3a = t.find("S3AConfiguration(")
    replay = t.find("BronzeReplaySource(")
    emit(0 <= s3a < replay, "S3AConfiguration is applied before BronzeReplaySource")

def debug_visible():
    t = read("conf/logback.xml")
    emit('level="DEBUG"' in t or "DEBUG" in t, "DEBUG appears in logback config" if "DEBUG" in t else "no DEBUG in logback config")

{"launcher_no_logback": launcher_no_logback, "logback_warn": logback_warn, "jar_logback": jar_logback,
 "s3a_before_replay": s3a_before_replay, "debug_visible": debug_visible}[sys.argv[1]]()
