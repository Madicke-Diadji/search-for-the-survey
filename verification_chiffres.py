#!/usr/bin/env python3
"""
Recompute, from the files of this repository, the counts of the
supplementary search that no other script writes to a log.

This script was written on 15 December 2026, after the runs, to document the
steps that had been carried out without a dedicated script. It changes no
input file. It checks its results against the files used in the runs and
stops with an error if they differ.

  1. DBLP deduplication (472 -> 180 new records). The checks are applied in
     this order to each DBLP record whose title passes QV
     (dblp_qv_titres.csv):
       a. removed if its normalized title is identical to that of a QV
          record (notices_qv.csv);
       b. removed if it is the published version of a QV preprint found by
          dblp_export.py (statut_preprints.csv, status "publié",
          similarity >= 0.90);
       c. if its normalized title has a similarity of at least 0.90 with
          that of a QV record (difflib ratio, as in the QV deduplication),
          the pair was checked by hand. The three decisions are written in
          REVUE below with their reason;
       d. otherwise kept as a new record. A record matched to a preprint
          with status "à vérifier" (similarity 0.80 to 0.90) is kept.
     The result must equal the 180 DBLP records of couplage V2/candidats.csv.
     The other 1,450 records of candidats.csv must be the records of
     filtre_decisions.csv with code F or S and an empty cadre_du_corpus.

  2. Candidates with the working list of 93 publications (couplage V2/
     corpus.csv), used by the ranking and the citation links. This part
     reconciles the logs of the runs (fusion_resume.txt reports 43 corpus
     frameworks and 214 other records among the 257 retained):
       257 records retained by the ranking (top 200 + claimed improvements)
     - corpus frameworks among them (records flagged in cadre_du_corpus, plus
       DBLP records whose normalized title is that of a corpus.csv entry)
     + DBLP records without an abstract linked to at least 3 corpus
       frameworks (couplage_candidats.csv), corpus frameworks removed.

  3. Counts reported in the survey, on the 89 original frameworks
     (corpus_89.csv: corpus.csv without the six entries that are not original
     frameworks, plus CHEX-MIX and OLA, which the working list omitted).
     A record belongs to a framework if it is flagged in cadre_du_corpus or
     has the same normalized title. The ranking and the citation links are
     those of the runs (working list of 93); only membership of the corpus
     is counted on the 89. Computes Table 2, the frameworks in the top 200,
     and the candidates, the same way as part 2.

Inputs   notices_qv.csv, statut_preprints.csv, dblp_qv_titres.csv,
         filtre_decisions.csv, corpus_89.csv, couplage V2/candidats.csv,
         couplage V2/corpus.csv, couplage V2/couplage_candidats.csv,
         fusion + amelioration V2/notices_dblp.csv,
         fusion + amelioration V2/classement_fusion.csv
Outputs  dblp_deduplication.csv (one row per DBLP record: decision and match),
         corpus_89_recovery.csv (status and best rank of each framework),
         candidats_260.csv (the candidates, with their origin; the name
         carries the count),
         journal_verification.txt (counts, SHA-256 of inputs and outputs)
Usage    python verification_chiffres.py      (from the repository root)
Requires Python 3.8+ and the standard library.
"""
import csv, difflib, hashlib, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timezone

csv.field_size_limit(10**9)
SEUIL = 0.90
K = 3
N_TOP = 200
LOG = "journal_verification.txt"
open(LOG, "w", encoding="utf-8").close()

def log(m):
    l = f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC  {m}"
    print(l)
    open(LOG, "a", encoding="utf-8").write(l + "\n")

def lire(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))

def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for bloc in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()

def verifie(nom, obtenu, attendu):
    if obtenu != attendu:
        log(f"ERROR {nom}: {obtenu} != {attendu}")
        sys.exit(1)

# ---------------------------------------------------------------------------
# 1. DBLP deduplication
# ---------------------------------------------------------------------------
qv = lire("notices_qv.csv")
qv_titres = {}
for r in qv:
    qv_titres.setdefault(norm(r["titre"]), f'{r["source"]} {r["identifiant"]}')
qv_liste = list(qv_titres)

statut = lire("statut_preprints.csv")
publie = {r["dblp_key"]: f'{r["source"]} {r["identifiant"]}' for r in statut if r["statut"] == "publié"}
douteux = {r["dblp_key"]: f'{r["source"]} {r["identifiant"]}' for r in statut if r["statut"] == "à vérifier"}

# Pairs with a title similarity >= 0.90 that are not covered by checks a and b,
# checked by hand when candidats.csv was prepared: DBLP key -> (removed?, reason)
REVUE = {
    "conf/ccs/MishraLSZP20": (True, "same work and authors as ePrint 2020/050 (workshop version of Delphi)"),
    "journals/iotj/HeY26a": (False, "erratum, a separate document from IEEE Xplore 11411812"),
    "phd/dnb/Jiang26": (False, "2026 PhD thesis, a different work from the 2022 ScienceDirect paper"),
}

dblp = lire("dblp_qv_titres.csv")
sortie, nouvelles, revus = [], set(), []
for r in dblp:
    t = norm(r["titre"])
    proche = None
    if t in qv_titres:
        dec, avec = "removed: same normalized title as a QV record", qv_titres[t]
    elif r["key"] in publie:
        dec, avec = "removed: published version of a QV preprint", publie[r["key"]]
    elif (proche := difflib.get_close_matches(t, qv_liste, n=1, cutoff=SEUIL)):
        sim = difflib.SequenceMatcher(None, t, proche[0]).ratio()
        if r["key"] not in REVUE:
            log(f"ERROR {r['key']}: title similarity {sim:.3f} with {qv_titres[proche[0]]}, no manual decision")
            sys.exit(1)
        retire, raison = REVUE[r["key"]]
        dec = f"{'removed' if retire else 'new'}: manual check, {raison}"
        avec = f"{qv_titres[proche[0]]} (similarity {sim:.3f})"
        revus.append(f"{r['key']} -> {'removed' if retire else 'kept'} ({raison})")
        if not retire:
            nouvelles.add(r["key"])
    else:
        dec = "new"
        avec = f'preprint match to check (0.80-0.90): {douteux[r["key"]]}' if r["key"] in douteux else ""
        nouvelles.add(r["key"])
    sortie.append({"key": r["key"], "title": r["titre"], "year": r["annee"], "decision": dec, "qv_match": avec})

with open("dblp_deduplication.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(sortie[0].keys()), lineterminator="\r\n")
    w.writeheader(); w.writerows(sortie)

n_ident = sum(1 for s in sortie if s["decision"].startswith("removed: same"))
n_pub = sum(1 for s in sortie if s["decision"].startswith("removed: published"))
n_man = sum(1 for s in sortie if s["decision"].startswith("removed: manual"))
log(f"[1] DBLP records whose title passes QV (dblp_qv_titres.csv): {len(dblp)}")
log(f"[1]   a. removed, same normalized title as a QV record: {n_ident}")
log(f"[1]   b. removed, published version of a QV preprint (statut_preprints.csv): {n_pub}")
log(f"[1]   c. title similarity >= {SEUIL:.2f} with a QV record, checked by hand: {len(revus)} "
    f"(removed: {n_man}; kept: {len(revus) - n_man})")
for x in revus:
    log(f"[1]      {x}")
log(f"[1]   d. new records: {len(nouvelles)} (of which matched to a preprint with status "
    f"'à vérifier', kept: {sum(1 for k in nouvelles if k in douteux)})")
log(f"[1]   {len(dblp)} - {n_ident} - {n_pub} - {n_man} = {len(dblp) - n_ident - n_pub - n_man}")
candidats = lire("couplage V2/candidats.csv")
cand = {r["identifiant"] for r in candidats if r["source"] == "DBLP"}
verifie("new DBLP records vs candidats.csv", nouvelles, cand)
log(f"[1] Identical to the {len(cand)} DBLP records of couplage V2/candidats.csv. Details: dblp_deduplication.csv")
autres = {(r["source"], r["identifiant"]) for r in candidats if r["source"] != "DBLP"}
fs = {(r["source"], r["identifiant"]) for r in lire("filtre_decisions.csv")
      if r["code"] in ("F", "S") and not r["cadre_du_corpus"]}
verifie("other records of candidats.csv vs filtre_decisions.csv (F or S, outside the corpus)", autres, fs)
log(f"[1] The other {len(autres)} records of candidats.csv are the records of filtre_decisions.csv "
    f"with code F or S and an empty cadre_du_corpus ({len(fs)}). candidats.csv: {len(autres)} + {len(cand)} = {len(candidats)}")

# ---------------------------------------------------------------------------
# 2. Candidates
# ---------------------------------------------------------------------------
corpus = lire("couplage V2/corpus.csv")
corpus_titres = {norm(r["titre"]): r["cadre"] for r in corpus}
dblp_resume = {r["identifiant"]: bool(r["resume"]) for r in lire("fusion + amelioration V2/notices_dblp.csv")}
log(f"[2] DBLP records: {len(dblp_resume)}; with an abstract from Crossref: {sum(dblp_resume.values())}; "
    f"without: {len(dblp_resume) - sum(dblp_resume.values())}")

cl = lire("fusion + amelioration V2/classement_fusion.csv")
dblp_cl = [r for r in cl if r["source"] == "DBLP"]
log(f"[2] Ranked records: {len(cl)}; DBLP records with an abstract retained by the filter: {len(dblp_cl)} "
    f"(excluded: {sum(dblp_resume.values()) - len(dblp_cl)})")
ret = [r for r in cl if r["retenu"] == "oui"]
top = [r for r in ret if int(r["rang"]) <= N_TOP]
saf = [r for r in ret if r["sauvegarde"] == "oui"]
log(f"[2] Retained by the ranking: {len(ret)} (top {N_TOP}: {len(top)}; claimed improvements: {len(saf)}, "
    f"of which {sum(1 for r in saf if int(r['rang']) > N_TOP)} below the top {N_TOP})")
corp_flag = [r for r in ret if r["cadre_du_corpus"]]
corp_dblp = [r for r in ret if not r["cadre_du_corpus"] and r["source"] == "DBLP" and norm(r["titre"]) in corpus_titres]
log(f"[2]   corpus frameworks among them: {len(corp_flag)} flagged in cadre_du_corpus + {len(corp_dblp)} DBLP record(s) "
    f"of a corpus framework ({'; '.join(corpus_titres[norm(r['titre'])] + ' = ' + r['identifiant'] for r in corp_dblp)}) "
    f"= {len(corp_flag) + len(corp_dblp)}")
reste = len(ret) - len(corp_flag) - len(corp_dblp)
log(f"[2]   retained records outside the corpus: {reste}")

cc = [r for r in lire("couplage V2/couplage_candidats.csv") if r["source"] == "DBLP" and not dblp_resume.get(r["identifiant"])]
lies = [r for r in cc if int(r["n_liens"] or 0) >= K]
lies_corpus = [r for r in lies if norm(r["titre"]) in corpus_titres]
log(f"[2] DBLP records without an abstract: {len(cc)}; linked to at least {K} corpus frameworks: {len(lies)}; "
    f"corpus frameworks among them: {len(lies_corpus)} ({'; '.join(corpus_titres[norm(r['titre'])] for r in lies_corpus)}); "
    f"outside the corpus: {len(lies) - len(lies_corpus)}")
log(f"[2] Candidates with the working list of 93: {reste} + {len(lies) - len(lies_corpus)} = "
    f"{reste + len(lies) - len(lies_corpus)} (superseded by the count on the 89 original frameworks, part 3)")

# ---------------------------------------------------------------------------
# 3. Counts on the 89 original frameworks (Table 2, Sections 2.4.2, 2.6, 2.7)
# ---------------------------------------------------------------------------
c89 = lire("corpus_89.csv")
noms93 = {r["cadre"] for r in corpus}
noms89 = {r["framework"] for r in c89}
verifie("frameworks in corpus_89.csv", len(noms89), 89)
log(f"[3] corpus_89.csv: {len(noms89)} original frameworks = {len(noms93)} entries of corpus.csv "
    f"- {len(noms93 - noms89)} ({'; '.join(sorted(noms93 - noms89))}) "
    f"+ {len(noms89 - noms93)} ({'; '.join(sorted(noms89 - noms93))})")
log("[3]   Records are matched to a framework by the cadre_du_corpus flag or by an identical normalized title. "
    "The ranking and the citation links were computed with the working list of 93 (corpus.csv).")
titres89 = {norm(r["title"]): r["framework"] for r in c89}

def cadre89(r):
    f = r.get("cadre_du_corpus") or ""
    if f:
        return f if f in noms89 else ""
    return titres89.get(norm(r["titre"]), "")

# Table 2
qv89 = {}
for r in lire("filtre_decisions.csv"):
    f = cadre89(r)
    if f:
        qv89.setdefault(f, set()).add(r["code"] in ("F", "S"))
dblp89 = {cadre89(r) for r in dblp} - {""}
rang89 = {}
for r in cl:
    f = cadre89(r)
    if f:
        rang89[f] = min(rang89.get(f, 10**9), int(r["rang"]))
etat = {}
for f in noms89:
    if f in qv89:
        etat[f] = "retrieved in the four sources, retained by the filter" if True in qv89[f] \
            else "retrieved in the four sources, excluded by the filter"
    elif f in dblp89:
        etat[f] = "retrieved through DBLP titles only (not screened)"
    else:
        etat[f] = "not retrieved"
lignes89 = [{"framework": r["framework"], "status": etat[r["framework"]],
             "best_rank": rang89.get(r["framework"], ""),
             "in_top_200": "yes" if rang89.get(r["framework"], 10**9) <= N_TOP else "no"} for r in c89]
with open("corpus_89_recovery.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(lignes89[0].keys()), lineterminator="\r\n")
    w.writeheader(); w.writerows(lignes89)
log("[3] Table 2 (89 original frameworks):")
for e in ("retrieved in the four sources, retained by the filter", "retrieved in the four sources, excluded by the filter",
          "retrieved through DBLP titles only (not screened)", "not retrieved"):
    n = sum(1 for v in etat.values() if v == e)
    log(f"[3]   {e}: {n} ({100 * n / len(noms89):.1f}%)"
        + (f" ({'; '.join(sorted(f for f, v in etat.items() if v == e))})" if n <= 20 else ""))
retenus89 = [f for f, v in etat.items() if v.endswith("retained by the filter")]
top89 = [f for f in retenus89 if rang89.get(f, 10**9) <= N_TOP]
log(f"[3]   retrieved: {sum(1 for v in etat.values() if v != 'not retrieved')}; "
    f"retained frameworks ranked in the top {N_TOP}: {len(top89)} of {len(retenus89)}. Details: corpus_89_recovery.csv")

# Candidates
corp89 = [r for r in ret if cadre89(r)]
reste89 = len(ret) - len(corp89)
log(f"[3] Retained by the ranking: {len(ret)}; records of the 89 frameworks among them: {len(corp89)} "
    f"({sum(1 for r in corp89 if r['cadre_du_corpus'])} flagged + "
    f"{'; '.join(cadre89(r) + ' = ' + r['source'] + ' ' + r['identifiant'] for r in corp89 if not r['cadre_du_corpus'])}); "
    f"outside the corpus: {reste89}")
lies89 = [r for r in lies if cadre89(r)]
log(f"[3] DBLP records without an abstract linked to at least {K} frameworks: {len(lies)}; of the 89 frameworks: "
    f"{len(lies89)} ({'; '.join(cadre89(r) for r in lies89)}); outside the corpus: {len(lies) - len(lies89)}")
hors = noms93 - noms89
via = []
for r in lies:
    if cadre89(r):
        continue
    liens = {x.strip() for x in (r["cite_corpus"] + ";" + r["cite_par_corpus"]).split(";") if x.strip()}
    if len(liens - hors) < K:
        via.append(f"{r['identifiant']} (via {'; '.join(sorted(liens & hors))})")
log(f"[3]   of these, records that reach {K} links only through an entry of the working list that is not "
    f"an original framework: {len(via)} ({'; '.join(via)})")
n89 = reste89 + len(lies) - len(lies89)
log(f"[3] Candidates: {reste89} + {len(lies) - len(lies89)} = {n89}")

liste = []
for r in ret:
    if cadre89(r):
        continue
    origine = "ranking: top 200" if int(r["rang"]) <= N_TOP else "ranking: claimed improvement below the top 200"
    liste.append({"source": r["source"], "identifier": r["identifiant"], "year": r["annee"], "title": r["titre"],
                  "origin": origine, "rank": r["rang"], "corpus_links": r["liens"]})
for r in lies:
    if cadre89(r):
        continue
    liste.append({"source": r["source"], "identifier": r["identifiant"], "year": r["annee"], "title": r["titre"],
                  "origin": f"DBLP record without an abstract, at least {K} corpus links", "rank": "",
                  "corpus_links": r["n_liens"]})
verifie("candidates in the list", len(liste), n89)
verifie("unique candidates", len({(c["source"], c["identifier"]) for c in liste}), len(liste))
LISTE = f"candidats_{n89}.csv"
with open(LISTE, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(liste[0].keys()), lineterminator="\r\n")
    w.writeheader(); w.writerows(liste)
log(f"[3] List of the {len(liste)} candidates: {LISTE} "
    f"({', '.join(f'{v} {k}' for k, v in sorted(Counter(c['origin'] for c in liste).items()))})")

ENTREES = ["notices_qv.csv", "statut_preprints.csv", "dblp_qv_titres.csv", "filtre_decisions.csv", "corpus_89.csv",
           "couplage V2/candidats.csv", "couplage V2/corpus.csv", "couplage V2/couplage_candidats.csv",
           "fusion + amelioration V2/notices_dblp.csv", "fusion + amelioration V2/classement_fusion.csv"]
for nom in ENTREES:
    log(f"[input]  {nom}  SHA-256 {sha256(nom)}")
for nom in ("dblp_deduplication.csv", "corpus_89_recovery.csv", LISTE):
    log(f"[output] {nom}  SHA-256 {sha256(nom)}")
log("End")
