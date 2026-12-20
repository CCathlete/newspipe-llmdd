#!/usr/bin/env python3
import json, sys
from pathlib import Path

ROOT = Path("/home/kcat/Repos/newspipe")

def emit(passed, detail):
    print(json.dumps({"passed": passed, "detail": detail}))

def sources():
    return [p for p in (ROOT / "pipelines").rglob("*.scala") if "target" not in p.parts]

def no_layer_dirs():
    missing = [name for name in ("bronze", "silver", "gold") if not (ROOT / "pipelines" / name).exists()]
    emit(len(missing) == 3, "no bronze/silver/gold grouping under pipelines" if len(missing) == 3 else "present: " + ",".join(set(("bronze","silver","gold")) - set(missing)))

def no_identity_grouping():
    hits = [str(p.relative_to(ROOT)) for p in sources() if "identity_grouping" in p.read_text() or "IdentityGroup" in p.read_text()]
    emit(not hits, "no identity grouping exists" if not hits else "found: " + ",".join(hits[:3]))

def no_content_table():
    hits = [str(p.relative_to(ROOT)) for p in sources() if "silver/content" in p.read_text() or "ContentTable" in p.read_text()]
    emit(not hits, "no silver content table exists" if not hits else "found: " + ",".join(hits[:3]))

def enrichment_reads_bronze():
    hits = [str(p.relative_to(ROOT)) for p in sources() if "BronzeReplaySource(" in p.read_text()]
    emit(bool(hits), "enrichment replays from bronze: " + ",".join(hits[:2]) if hits else "no bronze replay")

def ingestion_writes_delta_rows():
    hits = [p for p in sources() if 'mode("append").partitionBy' in p.read_text()]
    emit(bool(hits), "ingestion writes partitioned delta rows, not per-item files" if hits else "no delta row writer")

{"no_layer_dirs": no_layer_dirs, "no_identity_grouping": no_identity_grouping, "no_content_table": no_content_table,
 "enrichment_reads_bronze": enrichment_reads_bronze, "ingestion_writes_delta_rows": ingestion_writes_delta_rows}[sys.argv[1]]()
