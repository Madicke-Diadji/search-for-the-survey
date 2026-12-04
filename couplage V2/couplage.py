#!/usr/bin/env python3
"""
Snowballing automatisé par liens de citation avec le corpus (sans IA, déterministe).

Idée : un candidat appartient au cœur du domaine s'il cite plusieurs frameworks du
corpus, ou s'il est cité par plusieurs d'entre eux. Le nombre total de citations
et le prestige du lieu de publication n'interviennent pas.

Entrées : corpus.csv (93 frameworks : cadre, titre, annee, doi éventuel)
          candidats.csv (1 450 notices retenues par le filtre sans IA, hors corpus)
Sources : Crossref (DOI par titre, références déposées) et OpenCitations Index v2
          (références et citations ouvertes, licence CC0). Pas d'OpenAlex.

Étapes :
  1. doi       : trouve le DOI des frameworks et des candidats qui n'en ont pas
                 (recherche Crossref par titre, similarité de titre >= 0,90 ;
                 pour un préprint, le DOI de sa version publiée s'il existe)
  2. liens     : récupère références et citations de chaque DOI
  3. analyse   : calcule les liens candidat <-> corpus et écrit les résultats

Usage :
    python3 couplage.py doi     --contact ton.adresse@...
    python3 couplage.py liens   --contact ton.adresse@...
    python3 couplage.py analyse --k 3
    python3 couplage.py tout    --contact ton.adresse@... --k 3

Le seuil k est à fixer AVANT de lancer « analyse » et à déclarer ; l'analyse
écrit aussi les résultats pour k = 1 à 5 (analyse de sensibilité).
Cache dans ./cache_couplage/ (reprise automatique). Journal : journal_couplage.txt.
Bibliothèque standard de Python 3.8+ uniquement.
"""
import argparse, csv, difflib, hashlib, json, os, re, sys, time, unicodedata
import urllib.parse, urllib.request, urllib.error
from collections import defaultdict
from datetime import datetime, timezone

SEUIL = 0.90
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>]+", re.I)

def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def ndoi(d):
    d = (d or "").strip().lower()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d)
    return d.rstrip(".")

class Web:
    def __init__(self, contact, delai, log):
        self.ua = f"PPNN-survey-revision/1.0 (mailto:{contact})"
        self.contact, self.delai, self.log = contact, delai, log
        self.last = 0.0
        os.makedirs("cache_couplage", exist_ok=True)

    def get(self, url):
        path = os.path.join("cache_couplage", hashlib.sha1(url.encode()).hexdigest() + ".json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        for essai in range(8):
            w = self.delai - (time.time() - self.last)
            if w > 0:
                time.sleep(w)
            self.last = time.time()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": self.ua, "Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8") or "null")
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                return data
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    with open(path, "w", encoding="utf-8") as fh:
                        json.dump(None, fh)
                    return None
                if e.code in (429, 500, 502, 503, 504):
                    ra = e.headers.get("Retry-After")
                    p = int(ra) if ra and ra.isdigit() else min(30 * (essai + 1), 300)
                    self.log(f"HTTP {e.code} ; pause {p} s : {url[:120]}")
                    time.sleep(p); continue
                if e.code == 403:
                    raise SystemExit("Accès refusé (403) : arrêt. Ne pas contourner ; réessayer plus tard "
                                     "ou augmenter --delai.")
                raise
            except (urllib.error.URLError, TimeoutError) as e:
                self.log(f"Erreur réseau {e} ; pause 30 s"); time.sleep(30)
        raise RuntimeError("échec répété : " + url)

    # Crossref : recherche par titre
    def doi_par_titre(self, titre):
        q = urllib.parse.urlencode({"query.bibliographic": titre, "rows": "5",
                                    "select": "DOI,title,type,container-title,issued",
                                    "mailto": self.contact})
        data = self.get("https://api.crossref.org/works?" + q) or {}
        best, bs = None, 0.0
        for it in data.get("message", {}).get("items", []):
            t = (it.get("title") or [""])[0]
            s = difflib.SequenceMatcher(None, norm(titre), norm(t)).ratio()
            if s > bs:
                best, bs = it, s
        if best and bs >= SEUIL:
            return ndoi(best["DOI"]), bs, (best.get("container-title") or [""])[0]
        return "", bs, ""

    # Références (Crossref + OpenCitations) et citations (OpenCitations)
    def references(self, doi):
        """Renvoie (DOI cités, textes des références) : les textes servent à reconnaître
        les travaux cités sans DOI (USENIX, NeurIPS, ICML, arXiv...)."""
        refs, txt = set(), []
        cr = self.get("https://api.crossref.org/works/" + urllib.parse.quote(doi) +
                      "?mailto=" + urllib.parse.quote(self.contact)) or {}
        for r in (cr.get("message", {}) or {}).get("reference", []) or []:
            if r.get("DOI"):
                refs.add(ndoi(r["DOI"]))
            t = " ".join(x for x in (r.get("article-title"), r.get("unstructured"), r.get("volume-title")) if x)
            if t:
                txt.append(norm(t))
        oc = self.get("https://api.opencitations.net/index/v2/references/doi:" + urllib.parse.quote(doi)) or []
        for r in oc:
            for d in DOI_RE.findall(r.get("cited", "")):
                refs.add(ndoi(d))
        return refs, txt

    def citations(self, doi):
        cits = set()
        oc = self.get("https://api.opencitations.net/index/v2/citations/doi:" + urllib.parse.quote(doi)) or []
        for r in oc:
            for d in DOI_RE.findall(r.get("citing", "")):
                cits.add(ndoi(d))
        return cits

def lire(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

def ecrire(p, rows):
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# ---------------------------------------------------------------------------
def etape_doi(web, log):
    for nom in ("corpus.csv", "candidats.csv"):
        rows = lire(nom)
        n_avant = sum(1 for r in rows if r.get("doi"))
        for i, r in enumerate(rows, 1):
            r.setdefault("doi_publie", "")
            r.setdefault("sim_titre", "")
            # préprints (arXiv, ePrint) et notices sans DOI : chercher la version publiée
            if not r.get("doi_dblp") and (not r.get("doi") or r["doi"].lower().startswith("10.48550/")):
                d, s, lieu = web.doi_par_titre(r["titre"])
                r["doi_publie"], r["sim_titre"] = d, f"{s:.3f}"
            if i % 100 == 0:
                log(f"[doi] {nom} : {i}/{len(rows)}")
        ecrire(nom.replace(".csv", "_doi.csv"), rows)
        n_apres = sum(1 for r in rows if r.get("doi_publie") or (r.get("doi") and not r["doi"].lower().startswith("10.48550/")))
        log(f"[doi] {nom} : {len(rows)} notices ; DOI publié connu avant {n_avant}, après {n_apres}")

def dois_de(r):
    s = set()
    for k in ("doi", "doi_dblp", "doi_publie"):
        if r.get(k):
            s.add(ndoi(r[k]))
    return s

def etape_liens(web, log):
    tous = set()
    for nom in ("corpus_doi.csv", "candidats_doi.csv"):
        for r in lire(nom):
            tous |= dois_de(r)
    log(f"[liens] {len(tous)} DOI à interroger")
    graphe = {}
    for i, d in enumerate(sorted(tous), 1):
        rf, tx = web.references(d)
        graphe[d] = {"refs": sorted(rf), "refs_txt": tx, "cits": sorted(web.citations(d))}
        if i % 100 == 0:
            log(f"[liens] {i}/{len(tous)}")
    with open("graphe_citations.json", "w", encoding="utf-8") as fh:
        json.dump(graphe, fh)
    log(f"[liens] graphe écrit : {len(graphe)} DOI")

def etape_analyse(k, log):
    with open("graphe_citations.json", encoding="utf-8") as fh:
        g = json.load(fh)
    corpus = lire("corpus_doi.csv")
    cand = lire("candidats_doi.csv")
    fw_dois = {r["cadre"]: dois_de(r) for r in corpus}
    fw_titre = {r["cadre"]: norm(r["titre"]) for r in corpus}
    doi2fw = {d: f for f, ds in fw_dois.items() for d in ds}
    if "refs_txt" not in next(iter(g.values()), {}):
        log("[analyse] ATTENTION : graphe sans textes de références (ancienne version) ; "
            "relancer l'étape « liens » (cache réutilisé) pour reconnaître les travaux sans DOI")

    def cites_par_titre(textes):
        """Frameworks reconnus par leur titre (au moins 4 mots) dans les textes de références."""
        out = set()
        for f, tf in fw_titre.items():
            if len(tf.split()) < 4:
                continue
            for t in textes:
                if tf in t:
                    out.add(f); break
        return out

    def liens(dois, exclure=None):
        cites, cite_par, textes = set(), set(), []
        for d in dois:
            e = g.get(d, {})
            textes += e.get("refs_txt", [])
            for x in e.get("refs", []):
                if x in doi2fw: cites.add(doi2fw[x])
            for x in e.get("cits", []):
                if x in doi2fw: cite_par.add(doi2fw[x])
        cites |= cites_par_titre(textes)
        for f, ds in fw_dois.items():
            for d2 in ds:
                e2 = g.get(d2, {})
                if set(e2.get("refs", [])) & dois:
                    cite_par.add(f)
                if set(e2.get("cits", [])) & dois:
                    cites.add(f)
        cites.discard(exclure); cite_par.discard(exclure)
        return cites, cite_par

    # citations entrantes par titre, pour les frameworks sans DOI : qui, dans le corpus, les cite ?
    txt_fw = {f: [t for d in ds for t in g.get(d, {}).get("refs_txt", [])] for f, ds in fw_dois.items()}

    val = []
    for f, ds in fw_dois.items():
        a, b = liens(ds, exclure=f) if ds else (set(), set())
        tf = fw_titre[f]
        if len(tf.split()) >= 4:
            for f2, txts in txt_fw.items():
                if f2 != f and any(tf in t for t in txts):
                    b.add(f2)
        val.append({"cadre": f, "doi": "; ".join(sorted(ds)), "liens": len(a | b),
                    "cite": "; ".join(sorted(a)), "cite_par": "; ".join(sorted(b))})
    ecrire("validation_corpus.csv", val)

    res = []
    for r in cand:
        ds = dois_de(r)
        a, b = liens(ds) if ds else (set(), set())
        res.append({**r, "n_liens": len(a | b), "cite_corpus": "; ".join(sorted(a)),
                    "cite_par_corpus": "; ".join(sorted(b)), "evaluable": "oui" if ds else "non",
                    f"retenu_k{k}": "oui" if len(a | b) >= k else "non"})
    ecrire("couplage_candidats.csv", res)

    log(f"[analyse] seuil déclaré k = {k}")
    for kk in range(1, 6):
        n = sum(1 for x in res if x["n_liens"] >= kk)
        sens = sum(1 for v in val if v["liens"] >= kk)
        log(f"[analyse] k={kk} : candidats retenus {n} ; sensibilité sur les {len(val)} frameworks du corpus "
            f"(chacun laissé de côté) {sens}/{len(val)}")
    log(f"[analyse] candidats sans DOI (non évaluables) : {sum(1 for x in res if x['evaluable'] == 'non')}")

# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=["doi", "liens", "analyse", "tout"])
    ap.add_argument("--contact", default="")
    ap.add_argument("--delai", type=float, default=1.0)
    ap.add_argument("--k", type=int, default=3)
    a = ap.parse_args()
    jf = open("journal_couplage.txt", "a", encoding="utf-8")
    def log(m):
        l = f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC  {m}"
        print(l); jf.write(l + "\n"); jf.flush()
    if a.etape in ("doi", "liens", "tout") and "@" not in a.contact:
        raise SystemExit("Indiquez --contact avec votre adresse : Crossref le demande pour son accès « polite ».")
    log(f"Début : étape={a.etape}, k={a.k}, délai={a.delai} s")
    web = Web(a.contact, a.delai, log)
    if a.etape in ("doi", "tout"): etape_doi(web, log)
    if a.etape in ("liens", "tout"): etape_liens(web, log)
    if a.etape in ("analyse", "tout"): etape_analyse(a.k, log)
    log("Fin")

if __name__ == "__main__":
    main()
