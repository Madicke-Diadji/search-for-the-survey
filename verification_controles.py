"""Check controle_qv_titre_resume.csv and dates_sciencedirect_apres_cutoff.csv.

Run from the repository root:  python verification_controles.py

Both files were prepared by hand from the archive. This script recomputes
their rows from the archived inputs and stops with an error if they differ.
It changes no file.

- controle_qv_titre_resume.csv: the records of notices_qv.csv whose title and
  abstract do not satisfy QV (exact check of dblp_export.py).
- dates_sciencedirect_apres_cutoff.csv: the ScienceDirect records whose
  exported date (issue date) falls after 31 August 2026 ("date à vérifier" in
  sciencedirect/registre_sd.csv).

For both, the columns filter_retained, rank and in_260_candidates are compared
with filtre_decisions.csv, the final ranking and candidats_260.csv.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dblp_export import CRYPTO, NEURAL, norm  # noqa: E402


def read(path, **kw):
    return list(csv.DictReader(open(path, encoding="utf-8-sig"), **kw))


def qv(text):
    t = norm(text)
    return any(rx.search(t) for _, rx in NEURAL) and any(rx.search(t) for _, rx in CRYPTO)


qv_rows = read("notices_qv.csv")
retained = {(r["source"], r["identifiant"]): r["retenu"] for r in read("filtre_decisions.csv")}
rank = {(r["source"], r["identifiant"]): r["rang"]
        for r in read("fusion + amelioration V2/classement_fusion.csv")}
cand = {(r["source"], r["identifier"]) for r in read("candidats_260.csv")}
reg_sd = {r["identifiant"]: r for r in read("sciencedirect/registre_sd.csv", delimiter=";")}


def check_columns(name, rows):
    for r in rows:
        k = (r["source"], r["identifier"])
        assert r["filter_retained"] == retained[k], (name, k, "filter_retained")
        assert r["rank"] == (rank.get(k, "") if retained[k] == "oui" else ""), (name, k, "rank")
        assert r["in_260_candidates"] == ("yes" if k in cand else "no"), (name, k, "in_260_candidates")


# 1. Records whose title and abstract fail QV
ctrl = read("controle_qv_titre_resume.csv")
expected = {(r["source"], r["identifiant"]) for r in qv_rows if not qv(r["titre"] + " " + r["resume"])}
listed = {(r["source"], r["identifier"]) for r in ctrl}
assert listed == expected, (sorted(listed - expected), sorted(expected - listed))
check_columns("controle_qv_titre_resume.csv", ctrl)
by_source = {}
for s, _ in listed:
    by_source[s] = by_source.get(s, 0) + 1
print(f"controle_qv_titre_resume.csv: {len(ctrl)} rows, same set as recomputed "
      f"({', '.join(f'{s} {n}' for s, n in sorted(by_source.items()))}); columns match")

# 2. ScienceDirect records dated after 31 August 2026
dates = read("dates_sciencedirect_apres_cutoff.csv")
expected = {k for k, r in reg_sd.items() if r["etat"] == "date à vérifier"}
listed = {r["identifier"] for r in dates}
assert listed == expected, (sorted(listed - expected), sorted(expected - listed))
for r in dates:
    assert r["date"] == reg_sd[r["identifier"]]["date_numero"] > "2026-08-31", r["identifier"]
check_columns("dates_sciencedirect_apres_cutoff.csv", dates)
print(f"dates_sciencedirect_apres_cutoff.csv: {len(dates)} rows, same set as the "
      f"'date à vérifier' rows of registre_sd.csv; dates and columns match")
