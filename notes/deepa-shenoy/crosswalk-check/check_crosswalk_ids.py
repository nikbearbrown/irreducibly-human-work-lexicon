"""Check that the Jobs MCP crosswalk's Lexicon identifiers carry across both projects. Python 3 stdlib.

For each link in jobs-mcp-dataset's dataset/evidence/work-lexicon/crosswalk.jsonl (pinned commit below), check that:
  - the Lexicon ID resolves to an entry in this checkout, with the same key;
  - the linked Jobs MCP record file exists and carries that Lexicon ID.

This shows identifiers carrying across projects. It does not measure how accurately the Lexicon matches real text.

Run from the Lexicon repository root:
    python3 -I notes/deepa-shenoy/crosswalk-check/check_crosswalk_ids.py /path/to/jobs-mcp-dataset
"""
import glob
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

PINNED = "4412bfb4694273214ab051a91f009b411b48b33c"


def main(jm_root):
    jm = Path(jm_root)
    rev = subprocess.check_output(["git", "-C", str(jm), "rev-parse", "HEAD"], text=True).strip()
    if rev != PINNED:
        raise SystemExit(f"Jobs MCP checkout is at {rev}; check out {PINNED} first.")
    head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    entries = {}
    for f in glob.glob("entries/*.json"):
        e = json.load(open(f, encoding="utf-8"))
        entries[e["id"]] = e
    links = [json.loads(line) for line in open(jm / "dataset/evidence/work-lexicon/crosswalk.jsonl", encoding="utf-8")]
    resolved = same_key = record_present = record_has_id = 0
    for r in links:
        e = entries.get(r["lexicon_id"])
        if e:
            resolved += 1
            same_key += e["key"] == r["lexicon_key"]
        rec = jm / "dataset/records" / r["record_path"]
        if rec.exists():
            record_present += 1
            record_has_id += r["lexicon_id"] in rec.read_text(encoding="utf-8")
    basis = Counter(r["basis"] for r in links)
    print(f"Lexicon checkout {head}; Jobs MCP {PINNED[:7]}")
    print(f"links: {len(links)}  by basis: {dict(basis)}")
    print(f"Lexicon IDs resolving to an entry: {resolved}; with the same key: {same_key}")
    print(f"Jobs MCP record files present: {record_present}; carrying the Lexicon ID: {record_has_id}")


if __name__ == "__main__":
    main(sys.argv[1])
