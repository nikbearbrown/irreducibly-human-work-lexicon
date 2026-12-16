"""Turn the credential check table into hand-back records and check them against the repo schemas.

    python3 -I notes/deepa-shenoy/credential-check/build_results.py

Reads   results.tsv    one row per credential (what was found, and the issuer link)
        confirmed.txt  written and committed by Deepa herself: a `date:` line, then the entry names whose
                       issuer link she opened and confirmed, one per line. Rows not listed stay unconfirmed.
Writes  results.jsonl  one object per row: {"id", "evidence": [...], "credential": {...}}
        summary.md     counts and the table of findings

Rules
  - A row Deepa has not opened stays `search-results-only` and gets no `checked` record by her.
  - A row she opened and confirmed gets `page-read`, the retrieved date, and a `checked` record by human:deepa-shenoy.
  - `matched_source` is written as by: source:<issuer>, as schemas/evidence.schema.json requires.
  - Umbrella names (a vendor's whole programme) and level names get no issuer match: status unknown, a note only.
Exits 1 if any record breaks the schemas.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import jsonschema

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUN = "2026-12-credential-check-deepa"
TODAY = "2026-12-06"

ORG = {  # issuer -> (organization type, country)
    "CompTIA": ("industry-association", "US"),
    "GIAC (Global Information Assurance Certification)": ("professional-body", "US"),
    "Google": ("vendor", "US"), "Google Cloud": ("vendor", "US"), "Microsoft": ("vendor", "US"),
    "Cisco": ("vendor", "US"), "Red Hat": ("vendor", "US"), "Oracle University": ("vendor", "US"),
    "Oracle University (Japan)": ("vendor", "JP"), "PeopleCert (owner of ITIL)": ("other", "GB"),
    "NI (National Instruments)": ("vendor", "US"), "INFORMS": ("professional-body", "US"),
    "OpenEDG Python Institute": ("nonprofit", "INT"),
    "International Association of Computer Investigative Specialists (IACIS)": ("nonprofit", "US"),
    "American Health Information Management Association (AHIMA)": ("professional-body", "US"),
    "EC-Council": ("other", "US"), "Quality Assurance Institute (QAI) / Software Certifications": ("other", "US"),
    "Crestron Technical Institute (Crestron Electronics)": ("vendor", "US"), "ICDL Foundation": ("nonprofit", "INT"),
    "Smart Automation Certification Alliance (SACA)": ("nonprofit", "US"),
    "Security Certified Program (SCP)": ("other", "US"),
}
UMBRELLA = {"GIAC certification", "Red Hat certification", "Microsoft Azure certification",
            "Oracle Certified Associate", "Oracle Certified Master"}
GENERIC = {"Web programming certificate", "Web technologies certificate"}
NO_ISSUER_PAGE = {"Security Certified Network Architect"}
NAME_DIFFERS = {  # the issuer's page uses a different name from the entry (not just an added acronym)
    "CompTIA Advanced Security Practitioner (CASP+)", "CompTIA Security Infrastructure Expert (CSIE)",
    "GIAC Global Industrial Cyber Security Professional", "GIAC Web Application Defender",
    "Google Data Analytics Professional Certificate", "Google Advanced Data Analytics Professional Certificate",
    "Google Business Intelligence Professional Certificate", "Google Cybersecurity Professional Certificate",
    "Google IT Support Professional Certificate", "Google IT Automation with Python Professional Certificate",
    "Certified Associate in Python Programming", "Certified Network Defense Architect",
    "Certified Software Test Engineer", "International Computer Driving Licence", "ITIL Foundation",
    "ITIL Practitioner", "Microsoft Dynamics 365 Field Service certification",
    "SACA Certified Industry 4.0 IIoT Net Data", "CompTIA Instructor+"}
REPLACED_BY = {  # entry -> what the issuer says replaced it
    "CompTIA Advanced Security Practitioner (CASP+)": "CompTIA SecurityX", "CompTIA IT Fundamentals+": "CompTIA Tech+",
    "CCNA Security": "Cisco Certified Network Associate (CCNA)",
    "Microsoft Certified Systems Administrator": "Microsoft role-based certifications",
    "ITIL Expert": "ITIL Managing Professional Transition (Version 5)",
    "ITIL Foundation": "ITIL Foundation (Version 5)",
    "Microsoft Dynamics 365 Field Service certification": "none named",
}


def load_schemas():
    ev = json.load(open(REPO / "schemas/evidence.schema.json"))
    cert = json.load(open(REPO / "schemas/certification.schema.json"))
    cred = {"$schema": cert["$schema"], "$defs": cert["$defs"], "$ref": "#/$defs/credential"}
    return jsonschema.Draft202012Validator(ev), jsonschema.Draft202012Validator(cred)


def confirmations():
    f = HERE / "confirmed.txt"
    if not f.exists():
        return None, set()
    date, names = None, set()
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("date:"):
            date = line.split(":", 1)[1].strip()
        else:
            names.add(line)
    return date, names


CONF_DATE, CONFIRMED = confirmations()


def record(r):
    name, issuer, ref = r["preferred_name"], r["issuer"], r["ref"]
    opened = name in CONFIRMED and bool(CONF_DATE)
    when = CONF_DATE if opened else TODAY
    ver = "page-read" if opened else "search-results-only"
    out = {"id": r["id"], "preferred_name": name, "evidence": []}
    if name in UMBRELLA or name in GENERIC or name in NO_ISSUER_PAGE or not issuer or not ref:
        out["note"] = r["status_note"]
        return out
    typ, country = ORG[issuer]
    org = {"name": issuer, "url": f"{urlparse(r['issuer_url']).scheme}://{urlparse(r['issuer_url']).netloc}/",
           "type": typ, "country": country}
    ms = {"field": "certification", "by": f"source:{issuer}", "action": "matched_source", "kind": "issuer",
          "verification": ver, "outcome": "supports", "ref": ref, "date": when, "run": RUN, "organization": org}
    if r["quote"]:
        ms["note"] = r["quote"][:200]
    out["evidence"].append(ms)
    if opened:
        out["evidence"].append({"field": "certification", "by": "human:deepa-shenoy", "action": "checked",
                                "outcome": "supports", "date": when, "run": RUN,
                                "note": f"Opened {ref}; status {r['status']}."[:200]})
    src = {"kind": "issuer", "url": ref, "verification": ver}
    if opened:
        src["retrieved"] = when
    if r["quote"]:
        src["snippet"] = r["quote"][:200]
    cred = {"official_name": r["official_name"], "credential_type": r["credential_type"],
            "issuers": [{"name": issuer, "type": typ, "country": country, "url": org["url"]}],
            "specificity": "specific-credential", "status": r["status"], "sources": [src]}
    if r["status_note"]:
        cred["status_note"] = r["status_note"]
    if name in REPLACED_BY and REPLACED_BY[name] != "none named":
        cred["related"] = [{"relation": "replaced-by", "name": REPLACED_BY[name]}]
    out["credential"] = cred
    return out


def main():
    rows = list(csv.DictReader(open(HERE / "results.tsv"), delimiter="\t"))
    ev_v, cred_v = load_schemas()
    recs, bad = [record(r) for r in rows], 0
    for rec in recs:
        for e in rec["evidence"]:
            for err in ev_v.iter_errors(e):
                bad += 1
                print("evidence", rec["preferred_name"], err.message)
        if "credential" in rec:
            for err in cred_v.iter_errors(rec["credential"]):
                bad += 1
                print("credential", rec["preferred_name"], err.message)
    with open(HERE / "results.jsonl", "w") as f:
        for rec in recs:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    st = Counter(r["status"] for r in rows)
    renamed = [r for r in rows if r["preferred_name"] in NAME_DIFFERS]
    opened = sum(r["preferred_name"] in CONFIRMED and bool(CONF_DATE) for r in rows)
    unknown = CONFIRMED - {r["preferred_name"] for r in rows}
    for n in sorted(unknown):
        bad += 1
        print("confirmed.txt names an entry not in results.tsv:", n)
    lines = ["# Credential check: results", "",
             f"{len(rows)} data and IT credentials, each looked up on the issuer's own site. Links opened and confirmed by hand: {opened} of {len(rows)}.", "",
             "| Status | Count |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in st.most_common()]
    lines += ["", f"Name on the issuer's page differs from the entry's name: {len(renamed)}.", "",
              "| Entry | Issuer | Name the issuer uses | Status | Note | Link |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['preferred_name']} | {r['issuer'] or '-'} | {r['official_name'] or '-'} | {r['status']} | "
                     f"{r['status_note'].replace('|', '/')} | {r['ref'] or '-'} |")
    (HERE / "summary.md").write_text("\n".join(lines) + "\n")
    print(f"{len(recs)} records, {sum(len(r['evidence']) for r in recs)} evidence, {bad} schema errors; "
          f"status {dict(st)}; renamed {len(renamed)}; opened {opened}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
