"""Check that the ScienceDirect Vn test read the author keywords.

Run from the repository root:  python sciencedirect/verification_mots_cles_sd.py

Inputs (all in this folder unless noted):
  sd_traite.py                    script that processed the RIS exports on 29/11/2026
  empreintes_exports_sd.txt       SHA-256 of the 25 RIS files it read
  final/*.ris                     the 22 RIS files recovered (SD-1_p01, SD-22, SD-24 lost)
  registre_sd.csv                 its output, one row per ScienceDirect record (529)
  mots_cles_pages_sd_20261220.tsv author keywords copied from the article pages on 20/12/2026
  ../notices_qv.csv               the records of the archive

Steps:
  1. hash the RIS files and compare them with empreintes_exports_sd.txt;
  2. re-run the term test of sd_traite.py (title + abstract + keywords) on those
     files and compare the terms with registre_sd.csv;
  3. find the ScienceDirect records of notices_qv.csv whose title + abstract alone
     fail Vn, and show where the missing terms come from.

Outputs: controle_qv_mots_cles_52.csv and journal_verification_sd.txt.
"""
import csv
import glob
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Reuse the term lists and functions of sd_traite.py exactly as written. The part
# after "rows = []" reads files at paths of the original environment, so only the
# definitions before it are executed.
src = open(os.path.join(HERE, "sd_traite.py"), encoding="utf-8").read()
defs = src.split("rows = []")[0].replace(
    "SRC, REG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]", "")
ns = {}
exec(defs, ns)
nz, hits, RN, RC, parse = ns["nz"], ns["hits"], ns["RN"], ns["RC"], ns["parse"]

log = []
def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    log.append(s)

def vn(text):
    return bool(hits(text, RN)) and bool(hits(text, RC))

# 1. hashes
expected = {}
for line in open(os.path.join(HERE, "empreintes_exports_sd.txt"), encoding="utf-8"):
    h, name = line.split()
    expected[os.path.basename(name)] = h
found = {}
for f in sorted(glob.glob(os.path.join(HERE, "final", "*.ris"))):
    found[os.path.basename(f)] = hashlib.sha256(open(f, "rb").read()).hexdigest()
say("1. RIS files")
ok = [n for n in expected if found.get(n) == expected[n]]
bad = [n for n in found if found[n] != expected.get(n)]
say(f"   listed in empreintes_exports_sd.txt: {len(expected)}")
say(f"   present with the same SHA-256:       {len(ok)}")
say(f"   missing: {', '.join(sorted(set(expected) - set(found)))}")
assert not bad, f"files whose hash does not match: {bad}"

# 2. re-run the term test
recs = {}
for name in sorted(ok):
    for r in parse(os.path.join(HERE, "final", name)):
        g = lambda k: " ".join(r.get(k, []))
        m = re.search(r"/pii/(\w+)", g("UR"))
        if m:
            recs.setdefault(m.group(1), r)
reg = {r["identifiant"]: r for r in csv.DictReader(
    open(os.path.join(HERE, "registre_sd.csv"), encoding="utf-8-sig"), delimiter=";")}

def texts(r):
    g = lambda k: " ".join(r.get(k, []))
    kw = r.get("KW", [])
    return nz(g("T1") + " " + g("AB")), nz(g("T1") + " " + g("AB") + " " + " ".join(kw)), kw

same, diff = 0, []
for pii, r in recs.items():
    _, tk, _ = texts(r)
    R = reg[pii]
    if ("|".join(hits(tk, RN)), "|".join(hits(tk, RC))) == (R["termes_neuronaux"], R["termes_cryptographiques"]):
        same += 1
    else:
        diff.append(pii)
say("2. Term test of sd_traite.py re-run on these files")
say(f"   records in registre_sd.csv:            {len(reg)}")
say(f"   records found in the recovered files:  {len(recs)}")
say(f"   same terms as registre_sd.csv:         {same}")
say(f"   different:                             {len(diff)} {diff}")
assert not diff

# 3. records of the archive that fail Vn on title + abstract
qv = [r for r in csv.DictReader(open(os.path.join(ROOT, "notices_qv.csv"), encoding="utf-8-sig"))
      if r["source"] == "ScienceDirect"]
sorted_ids = {k for k, r in reg.items() if r["etat"] in ("à trier", "date à vérifier")}
say("3. ScienceDirect records of notices_qv.csv")
say(f"   records: {len(qv)} | equal to the 'à trier' + 'date à vérifier' rows of registre_sd.csv: "
    f"{'yes' if {r['identifiant'] for r in qv} == sorted_ids else 'NO'}")
page_kw = {}
for line in open(os.path.join(HERE, "mots_cles_pages_sd_20261220.tsv"), encoding="utf-8"):
    parts = line.rstrip("\n").split("\t")
    page_kw[parts[0].strip()] = parts[1].strip() if len(parts) > 1 else ""

rows = []
for q in qv:
    pii = q["identifiant"]
    ta = nz(q["titre"] + " " + q["resume"])
    if vn(ta):
        continue
    R = reg[pii]
    terms_reg = R["termes_neuronaux"].split("|") + R["termes_cryptographiques"].split("|")
    only_kw = [t for t in terms_reg if t and t not in hits(ta, RN) + hits(ta, RC)]
    if pii in recs:
        _, tk, kw = texts(recs[pii])
        source, kw_text, ok_kw = "RIS", "; ".join(kw), vn(tk)
    else:
        source, kw_text, ok_kw = "page ScienceDirect (RIS SD-1_p01 lost)", page_kw.get(pii, ""), vn(nz(q["titre"] + " " + q["resume"] + " " + page_kw.get(pii, "")))
    rows.append(dict(identifiant=pii, titre=q["titre"],
                     termes_neuronaux_titre_resume="|".join(hits(ta, RN)),
                     termes_crypto_titre_resume="|".join(hits(ta, RC)),
                     termes_registre_sd="|".join(t for t in terms_reg if t),
                     termes_absents_titre_resume=" | ".join(only_kw),
                     source_mots_cles=source, mots_cles_auteur=kw_text,
                     mots_cles_page_20261220=page_kw.get(pii, ""),
                     requete_Vn_registre=R["requete_Vn"],
                     satisfait_Vn_avec_mots_cles="oui" if ok_kw else "non"))
n_ris = sum(r["source_mots_cles"] == "RIS" for r in rows)
say(f"   fail Vn on title + abstract alone:     {len(rows)}")
say(f"   requete_Vn = oui in registre_sd.csv:   {sum(r['requete_Vn_registre'] == 'oui' for r in rows)}")
say(f"   keywords from the RIS files:           {n_ris}, "
    f"of which satisfy Vn with keywords: {sum(r['satisfait_Vn_avec_mots_cles'] == 'oui' and r['source_mots_cles'] == 'RIS' for r in rows)}")
say(f"   RIS lost, keywords from the page:      {len(rows) - n_ris}, "
    f"of which satisfy Vn with keywords: {sum(r['satisfait_Vn_avec_mots_cles'] == 'oui' and r['source_mots_cles'] != 'RIS' for r in rows)}")
say("   For every record, registre_sd.csv holds at least one term absent from the title")
say(f"   and abstract (column termes_absents_titre_resume): "
    f"{'yes' if all(r['termes_absents_titre_resume'] for r in rows) else 'NO'}")

with open(os.path.join(HERE, "controle_qv_mots_cles_52.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
with open(os.path.join(HERE, "journal_verification_sd.txt"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(log) + "\n")
