"""Check that notices_qv.csv is the union of the four sources of the Vn search.

Run from the repository root:  python recherche_vn/verification_sources.py

1. arXiv and ePrint: check the 47 raw API responses against the SHA-256 of
   journal.json, re-run vn_etape2_traitement.py on them in a temporary folder
   and compare the new registre.csv with the archived one, byte for byte.
2. IEEE Xplore: read ieee/ieee_qv_20261129.json (1,991 records) and account for
   each record that is not in notices_qv.csv: exact duplicate of an arXiv or
   ePrint record (same normalized title or DOI), near duplicate (title
   similarity >= 0.90), or issue date after 31 August 2026. The rest is listed.
3. notices_qv.csv: compare it with the "à trier" records of the arXiv/ePrint
   register, the IEEE records and the ScienceDirect register.

Outputs: ieee/ieee_hors_notices_qv.csv and journal_verification_sources.txt.
Changes no input file. Requires openpyxl, because vn_etape2_traitement.py also
writes its sorting workbook (not compared: it stores its creation time).
"""
import csv
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AE = os.path.join(HERE, "arxiv_eprint")

log = []
def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    log.append(s)

def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

def nz(s):
    return " ".join(re.sub(r"[^a-z0-9]", " ", unicodedata.normalize("NFKC", s or "").lower()).split())

def read(p, **kw):
    return list(csv.DictReader(open(p, encoding="utf-8-sig"), **kw))

# 1. arXiv and ePrint ----------------------------------------------------------
say("1. arXiv and ePrint (collection of 28/11/2026, 23:16-23:18 UTC)")
journal = json.load(open(os.path.join(AE, "journal.json"), encoding="utf-8"))
sys.path.insert(0, AE)
import vn_etape2_traitement as v2  # noqa: E402
bad = [v2.raw_name(r) for r in journal["requests"]
       if sha256(os.path.join(AE, "raw", v2.raw_name(r))) != r["sha256"]]
say(f"   raw responses: {len(journal['requests'])}, SHA-256 different from journal.json: {len(bad)} {bad or ''}")
assert not bad
with tempfile.TemporaryDirectory() as tmp:
    run = os.path.join(tmp, "vn")
    os.makedirs(run)
    shutil.copy(os.path.join(AE, "journal.json"), run)
    shutil.copytree(os.path.join(AE, "raw"), os.path.join(run, "raw"))
    p = subprocess.run([sys.executable, os.path.join(AE, "vn_etape2_traitement.py"), run],
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    same = open(os.path.join(run, "etape2", "registre.csv"), "rb").read() == \
        open(os.path.join(AE, "etape2", "registre.csv"), "rb").read()
say(f"   vn_etape2_traitement.py re-run: registre.csv identical to the archived file: {'yes' if same else 'NO'}")
assert same
reg = read(os.path.join(AE, "etape2", "registre.csv"), delimiter=";")
ae_sorted = {(r["source"], r["identifiant"]) for r in reg if r["etat"] == "à trier"}
say(f"   records to sort: {len(ae_sorted)} "
    f"(arXiv {sum(s == 'arXiv' for s, _ in ae_sorted)}, ePrint {sum(s == 'ePrint' for s, _ in ae_sorted)})")

# 2. IEEE Xplore ------------------------------------------------------------------
say("2. IEEE Xplore (ieee_qv_20261129.json)")
ieee = json.load(open(os.path.join(HERE, "ieee", "ieee_qv_20261129.json"), encoding="utf-8"))
recs = ieee["recs"]
say(f"   collection {ieee['start']} -> {ieee['end']}; results per query {ieee['totals']}; distinct records {len(recs)}")
qv = read(os.path.join(ROOT, "notices_qv.csv"))
qv_ieee = {r["identifiant"] for r in qv if r["source"] == "IEEE Xplore"}
assert qv_ieee <= set(recs)
fail = [a for a, r in recs.items()
        if not (v2.match(v2.norm(r["title"] + " " + (r.get("abstract") or "")), v2.NEURAL)
                and v2.match(v2.norm(r["title"] + " " + (r.get("abstract") or "")), v2.CRYPTO))]
say(f"   records failing Vn on title and abstract: {len(fail)} {fail} (no abstract exported)")

ae_reg = [r for r in reg if r["etat"] == "à trier"]
titles = {nz(r["titre"]): f"{r['source']} {r['identifiant']}" for r in ae_reg}
dois = {d.lower(): f"{r['source']} {r['identifiant']}" for r in ae_reg for d in r["doi"].split(" | ") if d}
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}

def after_cutoff(r):
    """Issue date ('pubdate') starting in or after September 2026."""
    if r.get("year") != "2026":
        return False
    months = [MONTHS[w[:3]] for w in re.findall(r"[a-z]+", (r.get("pubdate") or "").lower()) if w[:3] in MONTHS]
    return bool(months) and min(months) >= 9

rows = []
for an, r in recs.items():
    if an in qv_ieee:
        continue
    k, doi = nz(r["title"]), (r.get("doi") or "").lower()
    if k in titles or doi in dois:
        why, other = "exact duplicate (title or DOI)", titles.get(k) or dois[doi]
    else:
        best = max(((difflib.SequenceMatcher(None, k, t).ratio(), o) for t, o in titles.items()), default=(0, ""))
        if best[0] >= 0.90:
            why, other = f"near duplicate (similarity {best[0]:.3f})", best[1]
        elif after_cutoff(r):
            why, other = "issue date after 31 August 2026", ""
        else:
            why, other = "not explained by this check", ""
    rows.append(dict(identifier=an, title=r["title"], year=r.get("year"), pubdate=r.get("pubdate"),
                     reason=why, duplicate_of=other))
c = Counter(x["reason"].split(" (")[0] for x in rows)
say(f"   records not in notices_qv.csv: {len(rows)}")
for k, n in c.most_common():
    say(f"      {k}: {n}")
for x in rows:
    if x["reason"] == "not explained by this check":
        say(f"      unexplained: {x['identifier']} {x['title'][:70]} ({x['pubdate']})")
late_kept = sorted(a for a in qv_ieee if after_cutoff(recs[a]))
say(f"   records of notices_qv.csv whose issue date starts after August 2026: {len(late_kept)} {late_kept}")
with open(os.path.join(HERE, "ieee", "ieee_hors_notices_qv.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

# 3. notices_qv.csv -----------------------------------------------------------------
say("3. notices_qv.csv")
sd = {r["identifiant"] for r in read(os.path.join(ROOT, "sciencedirect", "registre_sd.csv"), delimiter=";")
      if r["etat"] in ("à trier", "date à vérifier")}
qv_ae = {(r["source"], r["identifiant"]) for r in qv if r["source"] in ("arXiv", "ePrint")}
qv_sd = {r["identifiant"] for r in qv if r["source"] == "ScienceDirect"}
say(f"   records: {len(qv)} = {Counter(r['source'] for r in qv)}")
extra = sorted(ae_sorted - qv_ae)
say(f"   arXiv/ePrint: register 'à trier' minus notices_qv.csv: {extra}; "
    f"notices_qv.csv minus register: {sorted(qv_ae - ae_sorted)}")
assert qv_ae <= ae_sorted
for s, i in extra:
    r = next(x for x in reg if (x["source"], x["identifiant"]) == (s, i))
    say(f"      {s} {i}: pair flagged for decision in the register ({r['paires_douteuses']}); kept once")
say(f"   ScienceDirect: same set as registre_sd.csv: {'yes' if qv_sd == sd else 'NO'}")
assert qv_sd == sd
say(f"   IEEE Xplore: {len(qv_ieee)} records, all present in ieee_qv_20261129.json")

with open(os.path.join(HERE, "journal_verification_sources.txt"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(log) + "\n")
