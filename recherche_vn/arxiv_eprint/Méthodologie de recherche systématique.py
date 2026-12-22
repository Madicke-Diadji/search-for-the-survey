#!/usr/bin/env python3
"""
Recherche de vérification (requête Vn) -- ÉTAPE 1 : collecte brute.

Ce script ne sélectionne rien. Il télécharge les réponses brutes de deux sources,
calcule leur empreinte SHA-256 et tient un journal de chaque requête.

  - arXiv : API officielle, titre + résumé (préfixes ti: et abs:), fenêtre
    2015-01-01 -> 2026-08-31 sur la date de la première version.
  - IACR ePrint : moissonnage OAI-PMH de toutes les notices modifiées depuis
    le 2015-01-01 (format oai_dc). La requête Vn sera appliquée ensuite, hors
    ligne (étape 2), sur les titres, résumés et mots-clés.

Usage :
    python3 vn_etape1_collecte.py              # collecte complète
    python3 vn_etape1_collecte.py --dry-run    # affiche la requête arXiv, sans réseau

Sortie : un dossier vn_AAAAMMJJ_HHMM/ (raw/, journal.json, journal.txt).
Zipper ce dossier et l'envoyer à Claude pour l'étape 2.

Bibliothèque standard uniquement (Python >= 3.8). Durée : 5 à 20 minutes.
Sur macOS, en cas d'erreur CERTIFICATE_VERIFY_FAILED : lancer une fois
« Install Certificates.command » (dossier Applications/Python 3.x).
"""

import datetime as dt
import hashlib
import json
import os
import platform
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

VERSION = "1.0 (2026-11-27)"
UA = "PPNN-survey-verification-search/1.0 (academic use; python-urllib)"

# ---------------------------------------------------------------------------
# Requête Vn. Les jokers de la forme de référence (neural network*, transformer*,
# language model*, homomorphic*, secure prediction*, private prediction*) sont
# écrits en entier, car l'API arXiv ne les accepte pas dans les phrases.
# ---------------------------------------------------------------------------
NEURAL = [
    "neural network", "neural networks", "deep learning", "machine learning",
    "transformer", "transformers", "ViT", "ViTs", "language model",
    "language models", "LLM", "LLMs", "CNN", "CNNs", "convolutional",
    "generative adversarial", "GAN", "GANs", "Kolmogorov-Arnold", "KAN", "KANs",
]
CRYPTO = [
    "homomorphic", "homomorphically", "FHE", "CKKS", "BFV", "BGV", "TFHE",
    "multi-party computation", "multiparty computation", "secure computation",
    "two-party", "three-party", "2-party", "3-party", "2PC", "3PC",
    "secret sharing", "secret-shared", "secret shares", "garbled", "garbling",
    "oblivious transfer", "functional encryption", "inner-product encryption",
    "inner product encryption", "secure inference", "private inference",
    "oblivious inference", "encrypted inference", "cryptographic inference",
    "secure prediction", "secure predictions", "private prediction",
    "private predictions", "encrypted data",
]
ARXIV_WINDOW = "submittedDate:[201501010000 TO 202608312359]"
ARXIV_URL = "https://export.arxiv.org/api/query"
ARXIV_PAGE = 2000          # maximum autorisé par tranche
ARXIV_DELAY = 3.5          # secondes entre deux appels (consigne arXiv : 3 s)

EPRINT_OAI = "https://eprint.iacr.org/oai"
EPRINT_FROM = "2015-01-01"
EPRINT_DELAY = 2.0

ATOM = "{http://www.w3.org/2005/Atom}"
OPENSEARCH = "{http://a9.com/-/spec/opensearch/1.1/}"
OAI = "{http://www.openarchives.org/OAI/2.0/}"


def arxiv_query():
    block = lambda terms: " OR ".join(f'ti:"{t}" OR abs:"{t}"' for t in terms)
    return f"({block(NEURAL)}) AND ({block(CRYPTO)}) AND {ARXIV_WINDOW}"


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class Journal:
    def __init__(self, outdir):
        self.outdir = outdir
        self.entries = []
        self.summary = {}

    def add(self, **kw):
        kw["time_utc"] = now()
        self.entries.append(kw)
        print("  ", {k: v for k, v in kw.items() if k not in ("url",)})

    def save(self):
        data = {
            "script": os.path.basename(__file__), "version": VERSION,
            "python": sys.version.split()[0], "platform": platform.platform(),
            "summary": self.summary, "requests": self.entries,
        }
        with open(os.path.join(self.outdir, "journal.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        with open(os.path.join(self.outdir, "journal.txt"), "w", encoding="utf-8") as f:
            f.write(f"Script {data['script']} v{VERSION}\nPython {data['python']} sur {data['platform']}\n\n")
            for k, v in self.summary.items():
                f.write(f"{k}: {v}\n")
            f.write("\nRequêtes :\n")
            for e in self.entries:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")


def fetch(url, timeout=180, attempts=4):
    """GET avec reprises ; renvoie (statut, octets)."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
            wait = 10 * (i + 1)
            print(f"   erreur ({e}); nouvel essai dans {wait} s")
            time.sleep(wait)
    raise RuntimeError(f"Échec après {attempts} essais : {url}\n{last}")


def save_raw(outdir, name, content):
    path = os.path.join(outdir, "raw", name)
    with open(path, "wb") as f:
        f.write(content)
    return hashlib.sha256(content).hexdigest()


def collect_arxiv(outdir, j):
    print("\n[arXiv]")
    q = arxiv_query()
    j.summary["arxiv_query"] = q
    start, page, total, retrieved = 0, 1, None, 0
    while True:
        params = {"search_query": q, "start": start, "max_results": ARXIV_PAGE,
                  "sortBy": "submittedDate", "sortOrder": "ascending"}
        url = ARXIV_URL + "?" + urllib.parse.urlencode(params)
        for attempt in range(4):
            status, body = fetch(url)
            root = ET.fromstring(body)
            n = len(root.findall(f"{ATOM}entry"))
            t = int(root.findtext(f"{OPENSEARCH}totalResults", default="-1"))
            # L'API renvoie parfois une page vide par erreur : on recommence.
            if n > 0 or (t >= 0 and start >= t):
                break
            print(f"   page vide (start={start}, total={t}); nouvel essai dans 15 s")
            time.sleep(15)
        sha = save_raw(outdir, f"arxiv_p{page:02d}.xml", body)
        j.add(source="arXiv", page=page, start=start, http=status, bytes=len(body),
              entries=n, totalResults=t, sha256=sha, url=url)
        total = t if total is None else total
        retrieved += n
        start += ARXIV_PAGE
        page += 1
        if start >= total:
            break
        time.sleep(ARXIV_DELAY)
    j.summary["arxiv_totalResults"] = total
    j.summary["arxiv_entries_retrieved"] = retrieved
    if retrieved != total:
        j.summary["arxiv_WARNING"] = f"entrées récupérées ({retrieved}) != totalResults ({total})"
        print("   ATTENTION :", j.summary["arxiv_WARNING"])


def collect_eprint(outdir, j):
    print("\n[ePrint, OAI-PMH]")
    for verb in ("Identify", "ListMetadataFormats"):
        url = f"{EPRINT_OAI}?verb={verb}"
        status, body = fetch(url)
        sha = save_raw(outdir, f"eprint_{verb}.xml", body)
        j.add(source="ePrint", verb=verb, http=status, bytes=len(body), sha256=sha, url=url)
        time.sleep(EPRINT_DELAY)

    params = {"verb": "ListRecords", "metadataPrefix": "oai_dc", "from": EPRINT_FROM}
    page, harvested, complete_size = 1, 0, None
    while True:
        url = EPRINT_OAI + "?" + urllib.parse.urlencode(params)
        status, body = fetch(url)
        root = ET.fromstring(body)
        err = root.find(f"{OAI}error")
        if err is not None:
            j.add(source="ePrint", page=page, http=status, oai_error=err.get("code"),
                  message=(err.text or "").strip(), url=url)
            raise RuntimeError(f"Erreur OAI-PMH : {err.get('code')} {err.text}")
        recs = root.findall(f"{OAI}ListRecords/{OAI}record")
        token_el = root.find(f"{OAI}ListRecords/{OAI}resumptionToken")
        token = (token_el.text or "").strip() if token_el is not None else ""
        if token_el is not None and token_el.get("completeListSize"):
            complete_size = token_el.get("completeListSize")
        sha = save_raw(outdir, f"eprint_p{page:04d}.xml", body)
        j.add(source="ePrint", page=page, http=status, bytes=len(body),
              records=len(recs), resumptionToken=bool(token), sha256=sha, url=url)
        harvested += len(recs)
        if not token:
            break
        params = {"verb": "ListRecords", "resumptionToken": token}
        page += 1
        time.sleep(EPRINT_DELAY)
    j.summary["eprint_records_harvested"] = harvested
    j.summary["eprint_completeListSize"] = complete_size


def main():
    if "--dry-run" in sys.argv:
        q = arxiv_query()
        url = ARXIV_URL + "?" + urllib.parse.urlencode(
            {"search_query": q, "start": 0, "max_results": ARXIV_PAGE,
             "sortBy": "submittedDate", "sortOrder": "ascending"})
        print(q, "\n")
        print(f"{len(NEURAL)} termes neuronaux, {len(CRYPTO)} termes cryptographiques")
        print(f"Longueur de la requête : {len(q)} caractères ; de l'URL : {len(url)}")
        return
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    outdir = f"vn_{stamp}"
    os.makedirs(os.path.join(outdir, "raw"), exist_ok=True)
    j = Journal(outdir)
    j.summary["start_utc"] = now()
    try:
        collect_arxiv(outdir, j)
        collect_eprint(outdir, j)
        j.summary["status"] = "terminé"
    except Exception as e:
        j.summary["status"] = f"INTERROMPU : {e}"
        print("\n", j.summary["status"])
    finally:
        j.summary["end_utc"] = now()
        j.save()
    print(f"\nFini. Zipper le dossier {outdir}/ et l'envoyer à Claude.")
    for k, v in j.summary.items():
        if k != "arxiv_query":
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()