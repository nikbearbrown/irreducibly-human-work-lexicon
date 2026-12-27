"""Recount the Lexicon manuscript's numbers on the current checkout and set them beside the draft's pinned baseline.
Run from the repository root:  python3 -I notes/deepa-shenoy/recount_merged_main.py
Read-only; standard library plus tools/lexicon.py for the claim keys and the backing rule.

The baseline is the manuscript's audit pin, 3cd82a4. Unlike verify_paper_claims.py, which stops at the first
qualifying record for each claim, this script also counts every claim that has at least one named human check
among its qualifying records, so a claim backed by both a source match and a human check is counted once as
backed and once as human-checked."""
import glob
import json
import subprocess
import sys
from collections import Counter

sys.path.insert(0, "tools")
import lexicon as L

BASELINE = {"pin": "3cd82a4", "concepts": 3754, "skill": 1988, "knowledge": 550, "ability": 67, "language": 290,
            "certification": 859, "developed_skill_kind": 723, "machine_drafted": 3555, "proposed": 199,
            "reviewed": 0, "claims": 17229, "backed": 1455, "human_checked_claims": 0, "entries_with_human_check": 0}


def recount():
    es = [json.load(open(f)) for f in sorted(glob.glob("entries/*.json"))]
    classes = Counter(L.top_class(e) for e in es)
    st = Counter(e["status"] for e in es)
    claims = backed = human_claims = 0
    human_entries = 0
    by = Counter()
    for e in es:
        keys = set(L.claim_keys(e))
        claims += len(keys)
        backing = {}
        for ev in e.get("evidence", []):
            f = ev.get("field")
            if f in keys and L.backs(ev):
                backing.setdefault(f, []).append(ev)
        backed += len(backing)
        hc = {f for f, evs in backing.items() if any(str(v.get("by", "")).startswith("human:") for v in evs)}
        human_claims += len(hc)
        human_entries += bool(hc)
        for f, evs in backing.items():
            by[(f.split(":")[0], evs[0].get("verification") or evs[0].get("action"))] += 1
    return {"concepts": len(es), **{k: classes.get(k, 0) for k in ("skill", "knowledge", "ability", "language",
                                                                     "certification")},
            "developed_skill_kind": sum(e["kind"] == "skill" for e in es), "machine_drafted": st["machine-drafted"],
            "proposed": st["proposed"], "reviewed": st["reviewed"], "claims": claims, "backed": backed,
            "human_checked_claims": human_claims, "entries_with_human_check": human_entries}, by


def main():
    head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    now, by = recount()
    print(f"| Count | Draft baseline ({BASELINE['pin']}) | Merged main ({head}) | Change |")
    print("|---|---|---|---|")
    for k, v in now.items():
        b = BASELINE[k]
        print(f"| {k.replace('_', ' ')} | {b:,} | {v:,} | {v - b:+,} |")
    print(f"| backed % | {100 * BASELINE['backed'] / BASELINE['claims']:.2f} | {100 * now['backed'] / now['claims']:.2f} | |")
    print("\nBacked claims by field and first qualifying record:", dict(by))


if __name__ == "__main__":
    main()
