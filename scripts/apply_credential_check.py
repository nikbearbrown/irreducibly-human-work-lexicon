"""Apply a hand-checked credential check to the entries it names.

    python3 -I scripts/apply_credential_check.py notes/deepa-shenoy/credential-check/results.jsonl

The results file has one object per credential: {"id", "preferred_name", "evidence": [...], "credential": {...}},
built and checked against the schemas by notes/deepa-shenoy/credential-check/build_results.py. For each record that
names an entry this:
  - adds its evidence records (the issuer's `matched_source` and the reviewer's `checked`);
  - sets the entry's `credential` block. Where the entry already has one (from an earlier web check), the new values
    for official name, type, issuers, specificity, status, status note and related credentials replace the old ones,
    the new issuer page is put first in `sources`, and every other field and source already there is kept.
Records with no `credential` (umbrella names, generic programmes, issuers with no page) leave the entry unchanged.
Running it again changes nothing: an entry that already has evidence from the same run is skipped.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import lexicon as L  # noqa: E402

REPLACE = ("official_name", "credential_type", "issuers", "specificity", "status", "status_note", "related")


def merge(old, new):
    """The new block's checked values over the old block; all other old fields kept; sources de-duplicated by URL."""
    out = dict(old or {})
    for k in REPLACE:
        if k in new:
            out[k] = new[k]
    srcs, seen = [], set()
    for s in new.get("sources", []) + (old or {}).get("sources", []):
        if s.get("url") not in seen:
            seen.add(s.get("url"))
            srcs.append(s)
    out["sources"] = srcs
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results")
    ap.add_argument("--root", default=str(L.ROOT))
    a = ap.parse_args(argv)
    root = Path(a.root)
    recs = [json.loads(x) for x in Path(a.results).read_text("utf-8").splitlines() if x.strip()]
    entries, _ = L.load(root / "entries")
    by_id = {e.get("id"): e for e in entries}
    updated, merged, skipped, unchanged, missing = 0, 0, 0, [], []
    for r in recs:
        e = by_id.get(r["id"])
        if e is None:
            missing.append(r["preferred_name"])
            continue
        if "credential" not in r and not r.get("evidence"):
            unchanged.append(r["preferred_name"])
            continue
        runs = {ev.get("run") for ev in r.get("evidence", [])}
        if any(ev.get("run") in runs for ev in e.get("evidence", [])):
            skipped += 1
            continue
        e.setdefault("evidence", []).extend(r.get("evidence", []))
        if "credential" in r:
            if e.get("credential"):
                merged += 1
            e["credential"] = merge(e.get("credential"), r["credential"])
        (root / "entries" / e["_file"]).write_text(
            json.dumps({k: v for k, v in e.items() if not k.startswith("_")}, indent=1, ensure_ascii=False) + "\n", "utf-8")
        updated += 1
    print(f"updated {updated} entries ({merged} had an earlier credential block, merged); "
          f"already applied {skipped}; left unchanged {len(unchanged)}; not found {len(missing)}")
    for n in unchanged:
        print("  unchanged (no issuer page or not a single credential):", n)
    for n in missing:
        print("  NOT FOUND:", n)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
