#!/usr/bin/env python3
"""
Recherche de vérification (requête Vn) -- ÉTAPE 2 : traitement hors ligne.

Applique les règles de la §3 du protocole du 27/11/2026, sans réseau, aux
réponses brutes de l'étape 1 :

  1. lecture des fichiers bruts, contrôle des empreintes SHA-256 et des nombres
     de notices par rapport au journal ;
  2. fenêtre 2015-01-01 -> 2026-08-31 (arXiv : <published> = version 1 ;
     ePrint : date de dépôt = plus ancienne <dc:date>, à défaut l'année de
     l'identifiant, et pour 2026 sans date : étape 1b signalée) ;
  3. contrôle exact de la requête Vn (NFKC, minuscules, tout caractère hors
     [a-z0-9] -> espace, espaces successives réduites à une ; mot entier ;
     jokers = suite quelconque de [a-z0-9]) ; au moins un terme par bloc ;
  4. doublons arXiv / ePrint : titre normalisé identique ou même DOI ;
     paires de similarité >= 0,90 (difflib) listées pour décision ;
  5. sorties : registre.csv, tri_vn.xlsx, comptes_etape2.txt.

Ordre d'application des filtres (il ne fixe que la raison inscrite au
registre ; chaque filtre est évalué pour chaque notice) :
  notice supprimée (ePrint) -> fenêtre -> requête Vn -> doublon.

Usage :
    python vn_etape2_traitement.py vn_20261127_1538
Sorties dans vn_20261127_1538/etape2/.

Dépendance : openpyxl (pour tri_vn.xlsx uniquement).
"""

import csv
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

VERSION = "1.0 (2026-11-27)"

# ---------------------------------------------------------------------------
# Requête Vn, forme de référence (jokers notés *). Mêmes termes que le script
# de l'étape 1, où les jokers étaient écrits en entier pour l'API arXiv.
# ---------------------------------------------------------------------------
NEURAL_REF = [
    "neural network*", "deep learning", "machine learning", "transformer*",
    "ViT", "ViTs", "language model*", "LLM", "LLMs", "CNN", "CNNs",
    "convolutional", "generative adversarial", "GAN", "GANs",
    "Kolmogorov-Arnold", "KAN", "KANs",
]
CRYPTO_REF = [
    "homomorphic*", "FHE", "CKKS", "BFV", "BGV", "TFHE",
    "multi-party computation", "multiparty computation", "secure computation",
    "two-party", "three-party", "2-party", "3-party", "2PC", "3PC",
    "secret sharing", "secret-shared", "secret shares", "garbled", "garbling",
    "oblivious transfer", "functional encryption", "inner-product encryption",
    "inner product encryption", "secure inference", "private inference",
    "oblivious inference", "encrypted inference", "cryptographic inference",
    "secure prediction*", "private prediction*", "encrypted data",
]

WINDOW = ("2015-01-01", "2026-08-31")
SIM_THRESHOLD = 0.90

ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV_NS = "{http://arxiv.org/schemas/atom}"
OAI = "{http://www.openarchives.org/OAI/2.0/}"
DC = "{http://purl.org/dc/elements/1.1/}"
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>]+", re.I)


# ---------------------------------------------------------------------------
# Normalisation et correspondance
# ---------------------------------------------------------------------------
def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def compile_terms(terms):
    """Renvoie [(terme, forme normalisée, regex)]."""
    out = []
    for t in terms:
        wild = t.endswith("*")
        n = norm(t.rstrip("*"))
        pat = r"(?<![a-z0-9])" + re.escape(n) + (r"[a-z0-9]*" if wild else "") + r"(?![a-z0-9])"
        out.append((t, n + ("*" if wild else ""), re.compile(pat)))
    return out


NEURAL = compile_terms(NEURAL_REF)
CRYPTO = compile_terms(CRYPTO_REF)


def match(text_norm, block):
    return [t for t, _, rx in block if rx.search(text_norm)]


def norm_doi(d):
    return d.strip().rstrip(".,;").lower()


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def raw_name(req):
    if req["source"] == "arXiv":
        return f"arxiv_p{req['page']:02d}.xml"
    if "verb" in req:
        return f"eprint_{req['verb']}.xml"
    return f"eprint_p{req['page']:04d}.xml"


def read_arxiv(path):
    root = ET.parse(path).getroot()
    recs = []
    for e in root.findall(f"{ATOM}entry"):
        idurl = (e.findtext(f"{ATOM}id") or "").strip()
        if "api/errors" in idurl:
            raise RuntimeError(f"Entrée d'erreur de l'API arXiv dans {path}")
        m = re.search(r"arxiv\.org/abs/(.+?)(v\d+)?$", idurl)
        aid = m.group(1)
        doi = e.findtext(f"{ARXIV_NS}doi")
        recs.append({
            "source": "arXiv", "id": aid,
            "title": " ".join((e.findtext(f"{ATOM}title") or "").split()),
            "abstract": " ".join((e.findtext(f"{ATOM}summary") or "").split()),
            "date": (e.findtext(f"{ATOM}published") or "")[:10],
            "date_origine": "published (v1)",
            "dois": {norm_doi(doi)} if doi else set(),
            "link": f"https://arxiv.org/abs/{aid}",
            "deleted": False,
        })
    return recs


def read_eprint(path):
    root = ET.parse(path).getroot()
    recs = []
    for r in root.findall(f"{OAI}ListRecords/{OAI}record"):
        h = r.find(f"{OAI}header")
        oai_id = (h.findtext(f"{OAI}identifier") or "").strip()
        eid = oai_id.replace("oai:eprint.iacr.org:", "")
        rec = {"source": "ePrint", "id": eid, "title": "", "abstract": "", "date": "",
               "date_origine": "", "dois": set(), "link": f"https://eprint.iacr.org/{eid}",
               "deleted": h.get("status") == "deleted", "dates_oai": [], "id_year": eid.split("/")[0]}
        md = r.find(f"{OAI}metadata")
        if md is not None and len(md):
            dc = md[0]
            rec["title"] = " ".join(" ".join(x.text or "" for x in dc.findall(f"{DC}title")).split())
            rec["abstract"] = " ".join(" ".join(x.text or "" for x in dc.findall(f"{DC}description")).split())
            rec["dates_oai"] = [(x.text or "").strip() for x in dc.findall(f"{DC}date") if (x.text or "").strip()]
            for tag in ("identifier", "relation", "source"):
                for x in dc.findall(f"{DC}{tag}"):
                    for d in DOI_RE.findall(x.text or ""):
                        rec["dois"].add(norm_doi(d))
        if rec["dates_oai"]:
            rec["date"] = min(rec["dates_oai"])[:10]
            rec["date_origine"] = "dc:date (la plus ancienne)"
        recs.append(rec)
    return recs


# ---------------------------------------------------------------------------
# Traitement
# ---------------------------------------------------------------------------
def window_status(rec):
    """Renvoie (statut, détail) : 'dans', 'hors' ou '1b'."""
    if rec["date"]:
        ok = WINDOW[0] <= rec["date"] <= WINDOW[1]
        return ("dans" if ok else "hors"), f"{rec['date']} ({rec['date_origine']})"
    if rec["source"] == "ePrint":
        y = rec["id_year"]
        if y == "2026":
            return "1b", "pas de dc:date, identifiant 2026 : date à lire sur la page (étape 1b)"
        ok = WINDOW[0][:4] <= y <= "2025"
        rec["date_origine"] = "année de l'identifiant"
        return ("dans" if ok else "hors"), f"année {y} (identifiant, pas de dc:date)"
    return "hors", "pas de date"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    vn = sys.argv[1].rstrip("/\\")
    raw = os.path.join(vn, "raw")
    out = os.path.join(vn, "etape2")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(vn, "journal.json"), encoding="utf-8") as f:
        journal = json.load(f)
    log = []          # lignes de comptes_etape2.txt
    P = log.append

    P(f"Étape 2 -- script {os.path.basename(__file__)} v{VERSION}")
    P(f"SHA-256 du script : {sha256(__file__)}")
    P(f"Exécuté le {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} (UTC), Python {sys.version.split()[0]}")
    P(f"Dossier de l'étape 1 : {os.path.abspath(vn)}")
    P(f"Collecte : {journal['summary'].get('start_utc')} -> {journal['summary'].get('end_utc')}, statut « {journal['summary'].get('status')} »")
    P("")

    # 1. Lecture et contrôles ------------------------------------------------
    P("1. LECTURE")
    sha_bad, count_bad = [], []
    arxiv, eprint = [], []
    for req in journal["requests"]:
        name = raw_name(req)
        path = os.path.join(raw, name)
        if sha256(path) != req["sha256"]:
            sha_bad.append(name)
        if req["source"] == "arXiv":
            recs = read_arxiv(path)
            if len(recs) != req["entries"]:
                count_bad.append((name, len(recs), req["entries"]))
            arxiv += recs
        elif "verb" not in req:
            recs = read_eprint(path)
            if len(recs) != req["records"]:
                count_bad.append((name, len(recs), req["records"]))
            eprint += recs
    n_files = len(journal["requests"])
    P(f"   Fichiers bruts contrôlés : {n_files} ; empreintes différentes du journal : {len(sha_bad)} {sha_bad or ''}")
    P(f"   arXiv : notices lues {len(arxiv)} ; journal {journal['summary']['arxiv_entries_retrieved']} ; totalResults {journal['summary']['arxiv_totalResults']}")
    P(f"   ePrint : notices lues {len(eprint)} ; journal {journal['summary']['eprint_records_harvested']} ; completeListSize {journal['summary']['eprint_completeListSize']}")
    P(f"   Écarts de comptage par fichier : {count_bad or 'aucun'}")
    if sha_bad or count_bad or len(arxiv) != journal["summary"]["arxiv_entries_retrieved"] \
            or len(eprint) != journal["summary"]["eprint_records_harvested"]:
        P("   ARRÊT : la lecture ne correspond pas au journal.")
        open(os.path.join(out, "comptes_etape2.txt"), "w", encoding="utf-8").write("\n".join(log))
        sys.exit("\n".join(log))

    # Identifiants répétés dans une même source (ne devrait pas arriver)
    for src, recs in (("arXiv", arxiv), ("ePrint", eprint)):
        c = Counter(r["id"] for r in recs)
        rep = {k: v for k, v in c.items() if v > 1}
        P(f"   {src} : identifiants répétés dans le moissonnage : {len(rep)} {sorted(rep)[:10] if rep else ''}")
        seen = set()
        for r in recs:
            r["repetition"] = r["id"] in seen
            seen.add(r["id"])
    P("")

    records = arxiv + eprint

    # 2-3. Fenêtre et requête --------------------------------------------------
    for r in records:
        r["fen"], r["fen_detail"] = window_status(r) if not r["deleted"] else ("", "")
        tn = norm(r["title"] + " " + r["abstract"])
        r["neural"] = match(tn, NEURAL)
        r["crypto"] = match(tn, CRYPTO)
        r["vn"] = bool(r["neural"]) and bool(r["crypto"])
        r["year"] = r["date"][:4] if r["date"] else r.get("id_year", "")

    # Cascade jusqu'aux doublons
    for r in records:
        if r["deleted"]:
            r["etat"], r["raison"] = "exclue", "notice supprimée (OAI-PMH, sans métadonnées)"
        elif r["repetition"]:
            r["etat"], r["raison"] = "exclue", "identifiant déjà lu dans le moissonnage"
        elif r["fen"] == "1b":
            r["etat"], r["raison"] = "en attente", "date à lire sur la page (étape 1b)"
        elif r["fen"] == "hors":
            r["etat"], r["raison"] = "exclue", f"hors fenêtre : {r['fen_detail']}"
        elif not r["vn"]:
            missing = [b for b, ok in (("neuronal", r["neural"]), ("cryptographique", r["crypto"])) if not ok]
            r["etat"], r["raison"] = "exclue", "requête Vn non satisfaite : aucun terme " + " ni ".join(missing)
        else:
            r["etat"], r["raison"] = "candidate", ""

    # 4. Doublons ---------------------------------------------------------------
    cand = [r for r in records if r["etat"] == "candidate"]
    ca = [r for r in cand if r["source"] == "arXiv"]
    ce = [r for r in cand if r["source"] == "ePrint"]
    for r in cand:
        r["tnorm"] = norm(r["title"])
    exact_pairs, doubtful = [], []
    by_title = defaultdict(list)
    by_doi = defaultdict(list)
    for r in ce:
        by_title[r["tnorm"]].append(r)
        for d in r["dois"]:
            by_doi[d].append(r)
    exact_keys = set()
    for a in ca:
        hits = {}
        for e in by_title.get(a["tnorm"], []):
            hits[e["id"]] = (e, "titre normalisé identique")
        for d in a["dois"]:
            for e in by_doi.get(d, []):
                prev = hits.get(e["id"], (e, ""))[1]
                hits[e["id"]] = (e, (prev + " ; " if prev else "") + f"même DOI {d}")
        for e, why in hits.values():
            exact_pairs.append((a, e, why))
            exact_keys.add((a["id"], e["id"]))
    for a in ca:
        for e in ce:
            if (a["id"], e["id"]) in exact_keys:
                continue
            sm = difflib.SequenceMatcher(None, a["tnorm"], e["tnorm"])
            if sm.real_quick_ratio() < SIM_THRESHOLD or sm.quick_ratio() < SIM_THRESHOLD:
                continue
            ratio = sm.ratio()
            if ratio >= SIM_THRESHOLD:
                doubtful.append((a, e, ratio))
    doubtful.sort(key=lambda x: -x[2])

    # Notice conservée pour un doublon exact : la plus ancienne (date de première
    # version), arXiv en cas d'égalité. Le choix ne change aucun compte.
    for a, e, why in exact_pairs:
        keep, drop = (a, e) if a["date"] <= e["date"] else (e, a)
        if drop["etat"] == "candidate":
            drop["etat"] = "exclue"
            drop["raison"] = f"doublon de {keep['source']} {keep['id']} ({why})"
    for a, e, ratio in doubtful:
        for x, y in ((a, e), (e, a)):
            x.setdefault("douteux", []).append(f"{y['source']} {y['id']} ({ratio:.3f})")
    for r in records:
        if r["etat"] == "candidate":
            r["etat"], r["raison"] = "à trier", ""

    # 5a. registre.csv -------------------------------------------------------------
    cols = ["source", "identifiant", "titre", "date_premiere_version", "origine_date", "annee",
            "supprimee", "fenetre", "termes_neuronaux", "termes_cryptographiques", "requete_Vn",
            "paires_douteuses", "etat", "raison", "doi", "lien"]
    with open(os.path.join(out, "registre.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(cols)
        for r in records:
            w.writerow([r["source"], r["id"], r["title"], r["date"], r["date_origine"], r["year"],
                        "oui" if r["deleted"] else "non", r["fen_detail"] and f"{r['fen']} : {r['fen_detail']}",
                        " | ".join(r["neural"]), " | ".join(r["crypto"]),
                        "" if r["deleted"] else ("oui" if r["vn"] else "non"),
                        " | ".join(r.get("douteux", [])), r["etat"], r["raison"],
                        " | ".join(sorted(r["dois"])), r["link"]])

    # 5b. tri_vn.xlsx --------------------------------------------------------------
    to_sort = sorted((r for r in records if r["etat"] == "à trier"),
                     key=lambda r: (r["source"] != "arXiv", r["date"], r["id"]))
    write_xlsx(os.path.join(out, "tri_vn.xlsx"), to_sort, doubtful)

    # 5c. comptes ---------------------------------------------------------------------
    def cnt(src, pred):
        return sum(1 for r in records if r["source"] == src and pred(r))

    P("2. CASCADE (chaque notice n'est comptée qu'à son premier filtre)")
    for src in ("arXiv", "ePrint"):
        n = cnt(src, lambda r: True)
        dele = cnt(src, lambda r: r["deleted"])
        rep = cnt(src, lambda r: not r["deleted"] and r["repetition"])
        b1 = cnt(src, lambda r: r["etat"] == "en attente")
        hors = cnt(src, lambda r: r["raison"].startswith("hors fenêtre"))
        novn = cnt(src, lambda r: r["raison"].startswith("requête Vn"))
        dup = cnt(src, lambda r: r["raison"].startswith("doublon"))
        keep = cnt(src, lambda r: r["etat"] == "à trier")
        P(f"   {src}")
        P(f"      notices lues ........................... {n}")
        if src == "ePrint":
            P(f"      supprimées (sans métadonnées) .......... {dele}")
        P(f"      identifiant répété ..................... {rep}")
        P(f"      en attente de l'étape 1b ............... {b1}")
        P(f"      hors fenêtre ........................... {hors}")
        P(f"      requête Vn non satisfaite .............. {novn}"
          + ("   (= retirées par le contrôle exact)" if src == "arXiv" else "   (le contrôle exact définit le résultat ePrint)"))
        P(f"      satisfont Vn dans la fenêtre ........... {n - dele - rep - b1 - hors - novn}")
        P(f"      doublons retirés ....................... {dup}")
        P(f"      à trier ................................ {keep}")
    P(f"   TOTAL à trier : {len(to_sort)}")
    P("")
    P("3. DÉTAILS")
    for src in ("arXiv", "ePrint"):
        nn = cnt(src, lambda r: r["raison"].startswith("requête Vn") and not r["neural"] and r["crypto"])
        nc = cnt(src, lambda r: r["raison"].startswith("requête Vn") and r["neural"] and not r["crypto"])
        nb = cnt(src, lambda r: r["raison"].startswith("requête Vn") and not r["neural"] and not r["crypto"])
        P(f"   {src}, Vn non satisfaite : sans terme neuronal seulement {nn} ; sans terme crypto seulement {nc} ; aucun des deux {nb}")
    act = [r for r in eprint if not r["deleted"]]
    nodate = [r for r in act if not r["dates_oai"]]
    mism = [r for r in act if r["dates_oai"] and r["date"][:4] != r["id_year"]]
    firstnotmin = [r for r in act if r["dates_oai"] and r["dates_oai"][0] != min(r["dates_oai"])]
    P(f"   ePrint, notices actives : {len(act)} ; sans dc:date : {len(nodate)} ; "
      f"première dc:date différente de la plus ancienne : {len(firstnotmin)}")
    P(f"   ePrint, année de dépôt différente de l'année de l'identifiant : {len(mism)}"
      + (" -> " + ", ".join(f"{r['id']} ({r['date']})" for r in mism[:15]) if mism else ""))
    mism_in = [r for r in mism if r["vn"]]
    P(f"      dont satisfaisant Vn : {len(mism_in)}"
      + (" -> " + ", ".join(f"{r['id']} ({r['date']})" for r in mism_in) if mism_in else ""))
    outa = [r for r in arxiv if r["raison"].startswith("hors fenêtre")]
    if outa:
        P("   arXiv hors fenêtre malgré submittedDate : " + ", ".join(f"{r['id']} ({r['date']})" for r in outa))
    P(f"   DOI disponibles parmi les candidates : arXiv {sum(1 for r in ca if r['dois'])}/{len(ca)} ; "
      f"ePrint {sum(1 for r in ce if r['dois'])}/{len(ce)}")
    P(f"   Doublons exacts arXiv/ePrint : {len(exact_pairs)}")
    for a, e, why in exact_pairs:
        P(f"      arXiv {a['id']} = ePrint {e['id']} ({why})")
    P(f"   Paires douteuses (similarité >= {SIM_THRESHOLD}) à décider : {len(doubtful)}")
    for a, e, ratio in doubtful:
        P(f"      {ratio:.3f}  arXiv {a['id']} / ePrint {e['id']}")
    P("")

    P("4. TERMES (notices qui satisfont Vn dans la fenêtre, avant doublons)")
    base = [r for r in records if not r["deleted"] and not r["repetition"] and r["fen"] == "dans" and r["vn"]]
    P(f"   Bloc neuronal : {len(NEURAL_REF)} termes ; bloc cryptographique : {len(CRYPTO_REF)} termes")
    for label, block, key in (("neuronal", NEURAL, "neural"), ("cryptographique", CRYPTO, "crypto")):
        forms = defaultdict(list)
        for t, n, _ in block:
            forms[n].append(t)
        merged = {n: ts for n, ts in forms.items() if len(ts) > 1}
        P(f"   Bloc {label} : {len(forms)} formes normalisées distinctes"
          + (" ; termes confondus après normalisation : " + " ; ".join(" = ".join(ts) for ts in merged.values()) if merged else ""))
        P(f"      {'terme':<28}{'arXiv':>8}{'ePrint':>8}   seul terme du bloc (arXiv / ePrint)")
        t2n = {t: n for t, n, _ in block}
        for t, n, _ in block:
            tot = [sum(1 for r in base if r["source"] == s and t in r[key]) for s in ("arXiv", "ePrint")]
            only = [sum(1 for r in base if r["source"] == s and {t2n[x] for x in r[key]} == {n}) for s in ("arXiv", "ePrint")]
            P(f"      {t:<28}{tot[0]:>8}{tot[1]:>8}   {only[0]} / {only[1]}")
    P("")
    P("5. FICHIERS PRODUITS")
    for name in ("registre.csv", "tri_vn.xlsx"):
        P(f"   {name}  SHA-256 {sha256(os.path.join(out, name))}")

    with open(os.path.join(out, "comptes_etape2.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))


# ---------------------------------------------------------------------------
# Classeur de tri
# ---------------------------------------------------------------------------
CONSIGNES = [
    "Tri de la recherche de vérification Vn (étape 3 du protocole du 27/11/2026). Évaluateur : l'auteur seul.",
    "",
    "Onglet « Tri »",
    "  - Lire le titre et le résumé, et appliquer les critères de la §2.3.",
    "  - Colonne « décision » : 1 = pertinent, 0 = non pertinent.",
    "  - Colonne « code » (facultative, pour les 0) :",
    "       E1 non neuronal",
    "       E2 survey",
    "       E3 pas de protection cryptographique du calcul",
    "       E4 cryptographie hors sujet",
    "  - Tri inclusif : en cas de doute, 1.",
    "  - Colonne « commentaire » : libre.",
    "  - Le statut « déjà dans le corpus » n'est volontairement pas affiché.",
    "",
    "Onglet « Doublons à vérifier »",
    "  - Paires arXiv / ePrint dont les titres ont une similarité >= 0,90 sans être identiques.",
    "  - Colonne « même travail » : 1 = même travail (doublon), 0 = travaux différents.",
    "  - Les deux notices de chaque paire figurent dans l'onglet « Tri » : les trier normalement.",
    "",
    "Ne pas modifier les autres colonnes, ni l'ordre ou le nombre des lignes.",
]


def write_xlsx(path, rows, doubtful):
    from openpyxl import Workbook
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    from openpyxl.styles import Alignment, Font
    from openpyxl.worksheet.datavalidation import DataValidation

    def put(ws, row, col, value):
        if isinstance(value, str):
            value = ILLEGAL_CHARACTERS_RE.sub("", value)[:32000]
        c = ws.cell(row=row, column=col, value=value)
        if isinstance(value, str) and value.startswith("="):
            c.data_type = "s"
        return c

    wb = Workbook()
    ws = wb.active
    ws.title = "Tri"
    head = ["identifiant", "source", "titre", "résumé", "année", "lien", "décision", "code", "commentaire"]
    widths = [14, 8, 50, 100, 7, 34, 10, 8, 30]
    for j, (h, wd) in enumerate(zip(head, widths), 1):
        put(ws, 1, j, h).font = Font(bold=True)
        ws.column_dimensions[chr(64 + j)].width = wd
    wrap = Alignment(wrap_text=True, vertical="top")
    top = Alignment(vertical="top")
    for i, r in enumerate(rows, 2):
        vals = [r["id"], r["source"], r["title"], r["abstract"], int(r["year"]) if r["year"].isdigit() else r["year"],
                r["link"], None, None, None]
        for j, v in enumerate(vals, 1):
            c = put(ws, i, j, v)
            c.alignment = wrap if j in (3, 4) else top
        ws.cell(row=i, column=6).hyperlink = r["link"]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{len(rows) + 1}"
    last = len(rows) + 1
    dv1 = DataValidation(type="list", formula1='"0,1"', allow_blank=True)
    dv2 = DataValidation(type="list", formula1='"E1,E2,E3,E4"', allow_blank=True)
    ws.add_data_validation(dv1)
    ws.add_data_validation(dv2)
    dv1.add(f"G2:G{last}")
    dv2.add(f"H2:H{last}")

    wd = wb.create_sheet("Doublons à vérifier")
    head = ["identifiant arXiv", "titre arXiv", "lien arXiv", "identifiant ePrint", "titre ePrint",
            "lien ePrint", "similarité", "même travail (1/0)", "commentaire"]
    widths = [14, 60, 34, 14, 60, 34, 10, 12, 30]
    for j, (h, w) in enumerate(zip(head, widths), 1):
        put(wd, 1, j, h).font = Font(bold=True)
        wd.column_dimensions[chr(64 + j)].width = w
    for i, (a, e, ratio) in enumerate(doubtful, 2):
        for j, v in enumerate([a["id"], a["title"], a["link"], e["id"], e["title"], e["link"], round(ratio, 3)], 1):
            put(wd, i, j, v).alignment = wrap if j in (2, 5) else top
    wd.freeze_panes = "A2"
    if doubtful:
        dv3 = DataValidation(type="list", formula1='"0,1"', allow_blank=True)
        wd.add_data_validation(dv3)
        dv3.add(f"H2:H{len(doubtful) + 1}")

    wc = wb.create_sheet("Consignes")
    wc.column_dimensions["A"].width = 110
    for i, line in enumerate(CONSIGNES, 1):
        put(wc, i, 1, line)
    wc["A1"].font = Font(bold=True)
    wb.save(path)


if __name__ == "__main__":
    main()
