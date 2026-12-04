#!/usr/bin/env python3
"""
Collecte DBLP pour la recherche de vérification QV (révision du survey PPNN).

Deux tâches, sans IA, entièrement déterministes :

  statut  : pour chaque préprint arXiv ou ePrint de preprints.csv, cherche dans
            DBLP une version publiée (revue ou conférence) dont le titre
            normalisé a une similarité >= 0,90 (difflib, comme pour le
            dédoublonnage de QV). Sortie : statut_preprints.csv.

  source  : utilise DBLP comme cinquième source. DBLP n'indexe que les titres :
            on interroge DBLP avec des paires (terme cryptographique, terme
            neuronal), puis on applique hors ligne le contrôle exact de QV au
            TITRE seul, années 2015 à 2026. Sorties : dblp_notices.csv (tout ce
            qui a été collecté) et dblp_qv_titres.csv (notices qui satisfont QV
            sur le titre, hors CoRR et IACR ePrint, déjà couverts).

Usage :
    python3 dblp_collecte.py statut
    python3 dblp_collecte.py source
    python3 dblp_collecte.py tout          (les deux, dans cet ordre)

Options :
    --delai 1.5        secondes entre deux requêtes (défaut 1.5 ; DBLP limite le débit)
    --miroir URL       autre serveur, par ex. https://dblp.uni-trier.de
    --contact EMAIL    adresse mise dans l'en-tête User-Agent (recommandé par DBLP)

Seule la bibliothèque standard de Python 3.8+ est utilisée.
Les réponses sont mises en cache dans ./cache_dblp/ : si le script s'arrête,
relancez la même commande, il reprend sans refaire les requêtes déjà faites.
Un journal horodaté est écrit dans journal_dblp.txt (à joindre au supplément).
"""
import argparse, csv, difflib, hashlib, json, os, re, sys, time, unicodedata
import urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Requête QV, forme de référence (identique au script de l'étape 2 de QV)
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
ANNEES = (2015, 2026)          # DBLP ne donne que l'année : 2026 gardée entière (règle inclusive)
SEUIL = 0.90                   # similarité de titre, comme pour le dédoublonnage de QV
SEUIL_DOUTE = 0.80             # entre 0,80 et 0,90 : « à vérifier »
PREPRINT_KEYS = ("journals/corr/", "journals/iacr/")   # arXiv (CoRR) et IACR ePrint dans DBLP

# Requêtes DBLP pour la tâche « source ». DBLP fait une recherche par préfixe
# de mot ; un « $ » final impose le mot exact. Les traits d'union sont
# remplacés par des espaces. Chaque requête = un terme cryptographique ET un
# terme neuronal ; le contrôle exact de QV est appliqué ensuite au titre.
Q_CRYPTO = [
    "homomorphic", "fhe$", "ckks$", "bfv$", "bgv$", "tfhe$",
    "multi party computation", "multiparty computation", "secure computation",
    "two party", "three party", "2 party", "3 party", "2pc$", "3pc$",
    "secret sharing", "secret shared", "secret shares", "garbled", "garbling",
    "oblivious transfer", "functional encryption", "inner product encryption",
    "secure inference", "private inference", "oblivious inference",
    "encrypted inference", "cryptographic inference", "secure prediction",
    "private prediction", "encrypted data",
]
Q_NEURAL = [
    "neural network", "deep learning", "machine learning", "transformer",
    "vit$", "vits$", "language model", "llm$", "llms$", "cnn$", "cnns$",
    "convolutional", "generative adversarial", "gan$", "gans$",
    "kolmogorov arnold", "kan$", "kans$",
]
PAGE = 1000          # maximum accepté par l'API DBLP par page
PLAFOND = 10000      # au-delà, DBLP ne pagine plus : la requête est signalée « plafonnée »

# ---------------------------------------------------------------------------
def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def compile_terms(terms):
    out = []
    for t in terms:
        wild = t.endswith("*")
        n = norm(t.rstrip("*"))
        pat = r"(?<![a-z0-9])" + re.escape(n) + (r"[a-z0-9]*" if wild else "") + r"(?![a-z0-9])"
        out.append((t, re.compile(pat)))
    return out

NEURAL, CRYPTO = compile_terms(NEURAL_REF), compile_terms(CRYPTO_REF)

def qv_titre(titre):
    tn = norm(titre)
    n = [t for t, rx in NEURAL if rx.search(tn)]
    c = [t for t, rx in CRYPTO if rx.search(tn)]
    return n, c

def sim(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()

STOP = set("a an the of for and or on in to with via by from using under over at as is are its toward towards".split())

# ---------------------------------------------------------------------------
class Client:
    def __init__(self, base, delai, contact, journal):
        self.base = base.rstrip("/") + "/search/publ/api"
        self.delai, self.journal = delai, journal
        self.ua = f"PPNN-survey-revision/1.0 (dblp collecte; contact: {contact})"
        os.makedirs("cache_dblp", exist_ok=True)
        self.last = 0.0
        self.n_req = 0

    def get(self, q, h=PAGE, f=0):
        params = {"q": q, "format": "json", "h": str(h), "f": str(f)}
        url = self.base + "?" + urllib.parse.urlencode(params)
        key = hashlib.sha1(url.encode()).hexdigest()
        path = os.path.join("cache_dblp", key + ".json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        for essai in range(8):
            wait = self.delai - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": self.ua})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8"))
                self.n_req += 1
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
                return data
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504):
                    ra = e.headers.get("Retry-After")
                    pause = int(ra) if ra and ra.isdigit() else min(60 * (essai + 1), 300)
                    self.journal(f"HTTP {e.code} sur q={q!r} f={f} ; pause {pause} s (essai {essai+1})")
                    time.sleep(pause)
                    continue
                raise
            except (urllib.error.URLError, TimeoutError) as e:
                self.journal(f"Erreur réseau {e} sur q={q!r} ; pause 30 s (essai {essai+1})")
                time.sleep(30)
        raise RuntimeError(f"Échec répété sur q={q!r} f={f}")

def hits(data):
    res = data.get("result", {}).get("hits", {})
    total = int(res.get("@total", 0))
    lst = res.get("hit", []) or []
    out = []
    for h in lst:
        info = h.get("info", {})
        au = info.get("authors", {}).get("author", [])
        if isinstance(au, dict):
            au = [au]
        out.append({
            "key": info.get("key", ""),
            "titre": (info.get("title", "") or "").rstrip("."),
            "venue": info.get("venue", "") if isinstance(info.get("venue", ""), str) else "; ".join(info.get("venue")),
            "annee": info.get("year", ""),
            "type": info.get("type", ""),
            "doi": info.get("doi", ""),
            "ee": info.get("ee", "") if isinstance(info.get("ee", ""), str) else "; ".join(info.get("ee")),
            "auteurs": "; ".join(a.get("text", "") if isinstance(a, dict) else str(a) for a in au),
        })
    return total, out

def is_preprint(key):
    return key.startswith(PREPRINT_KEYS)

# ---------------------------------------------------------------------------
def tache_statut(cl, log):
    with open("preprints.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    log(f"[statut] {len(rows)} préprints à vérifier")
    out = []
    for i, r in enumerate(rows, 1):
        mots = [w for w in norm(r["titre"]).split() if w not in STOP][:10]
        q = " ".join(mots)
        best, best_s = None, 0.0
        if q:
            _, hs = hits(cl.get(q, h=50))
            for h in hs:
                if is_preprint(h["key"]):
                    continue
                s = sim(r["titre"], h["titre"])
                if s > best_s:
                    best, best_s = h, s
        if best and best_s >= SEUIL:
            statut = "publié"
        elif best and best_s >= SEUIL_DOUTE:
            statut = "à vérifier"
        else:
            statut = "aucune version publiée trouvée"
        out.append({**r, "statut": statut, "similarite": f"{best_s:.3f}",
                    "dblp_key": best["key"] if best else "", "dblp_titre": best["titre"] if best else "",
                    "venue": best["venue"] if best else "", "annee_pub": best["annee"] if best else "",
                    "type": best["type"] if best else "", "doi": best["doi"] if best else ""})
        if i % 50 == 0:
            log(f"[statut] {i}/{len(rows)}")
    champs = list(out[0].keys())
    with open("statut_preprints.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=champs); w.writeheader(); w.writerows(out)
    from collections import Counter
    log(f"[statut] résultat : {dict(Counter(o['statut'] for o in out))}")

def tache_source(cl, log):
    notices, comptes = {}, []
    reqs = [(c, n) for c in Q_CRYPTO for n in Q_NEURAL]
    log(f"[source] {len(reqs)} requêtes (terme cryptographique ET terme neuronal)")
    for k, (c, n) in enumerate(reqs, 1):
        q = f"{c} {n}"
        total, first = hits(cl.get(q))
        got = list(first)
        f = PAGE
        while f < min(total, PLAFOND):
            _, more = hits(cl.get(q, f=f))
            if not more:
                break
            got += more
            f += PAGE
        comptes.append({"requete": q, "total_dblp": total, "collectees": len(got),
                        "plafonnee": "oui" if total > PLAFOND else "non"})
        for h in got:
            if h["key"]:
                notices.setdefault(h["key"], {**h, "requetes": set()})["requetes"].add(q)
        if k % 25 == 0:
            log(f"[source] {k}/{len(reqs)} requêtes ; {len(notices)} notices distinctes")
    with open("dblp_requetes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(comptes[0].keys())); w.writeheader(); w.writerows(comptes)
    toutes, qv = [], []
    for h in notices.values():
        n, c = qv_titre(h["titre"])
        try:
            an = int(str(h["annee"])[:4])
        except ValueError:
            an = None
        dans = an is not None and ANNEES[0] <= an <= ANNEES[1]
        row = {k: v for k, v in h.items() if k != "requetes"}
        row.update({"requetes": " | ".join(sorted(h["requetes"])), "termes_neuronaux": "; ".join(n),
                    "termes_crypto": "; ".join(c), "qv_titre": "oui" if (n and c) else "non",
                    "dans_periode": "oui" if dans else "non",
                    "preprint_deja_couvert": "oui" if is_preprint(h["key"]) else "non"})
        toutes.append(row)
        if n and c and dans and not is_preprint(h["key"]):
            qv.append(row)
    champs = list(toutes[0].keys())
    for nom, data in (("dblp_notices.csv", toutes), ("dblp_qv_titres.csv", qv)):
        with open(nom, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=champs); w.writeheader(); w.writerows(data)
    cap = sum(1 for c in comptes if c["plafonnee"] == "oui")
    log(f"[source] {len(toutes)} notices distinctes collectées ; {len(qv)} satisfont QV sur le titre, "
        f"2015-2026, hors CoRR/IACR ; requêtes plafonnées : {cap}")

# ---------------------------------------------------------------------------
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tache", choices=["statut", "source", "tout"])
    ap.add_argument("--delai", type=float, default=1.5)
    ap.add_argument("--miroir", default="https://dblp.org")
    ap.add_argument("--contact", default="non renseigné")
    a = ap.parse_args()
    jf = open("journal_dblp.txt", "a", encoding="utf-8")
    def log(m):
        line = f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC  {m}"
        print(line); jf.write(line + "\n"); jf.flush()
    log(f"Début : tâche={a.tache}, serveur={a.miroir}, délai={a.delai} s, Python {sys.version.split()[0]}")
    cl = Client(a.miroir, a.delai, a.contact, log)
    if a.tache in ("statut", "tout"):
        tache_statut(cl, log)
    if a.tache in ("source", "tout"):
        tache_source(cl, log)
    for p in ("statut_preprints.csv", "dblp_notices.csv", "dblp_qv_titres.csv", "dblp_requetes.csv"):
        if os.path.exists(p):
            log(f"SHA-256 {p} : {sha256(p)}")
    log(f"Fin ; {cl.n_req} requêtes envoyées (hors cache)")

if __name__ == "__main__":
    main()
