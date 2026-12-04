#!/usr/bin/env python3
"""
Collecte DBLP hors ligne, à partir de l'export complet de DBLP (dblp.xml.gz),
pour la recherche de vérification QV (révision du survey PPNN).

Remplace dblp_collecte.py : l'API de DBLP est désormais protégée par une page
anti-robot et ne répond plus aux scripts. L'export mensuel donne le même
contenu, en une version datée et citable.

Deux tâches, sans IA, entièrement déterministes, faites en UNE lecture de l'export :

  statut  : pour chaque préprint arXiv ou ePrint de preprints.csv, cherche dans
            DBLP une version publiée (revue, conférence ou chapitre, hors
            publications « informal ») dont le titre normalisé a une similarité
            >= 0,90 (difflib, comme pour le dédoublonnage de QV) ; entre 0,80 et
            0,90 : « à vérifier ». Sortie : statut_preprints.csv.

  source  : DBLP comme cinquième source. DBLP n'indexe que les titres : le
            contrôle exact de QV est appliqué au TITRE de chaque notice de DBLP,
            années 2015 à 2026. Sorties : dblp_notices.csv (toutes les notices
            dont le titre contient au moins un terme crypto ET un terme neuronal,
            toutes années et tous types) et dblp_qv_titres.csv (celles qui
            satisfont QV, 2015-2026, hors CoRR et IACR ePrint, déjà couverts).

Usage :
    python dblp_export.py CHEMIN/dblp.xml.gz [statut|source|tout]   (défaut : tout)

Téléchargement de l'export : https://dblp.org/xml/dblp.xml.gz (+ dblp.xml.gz.md5)
Versions mensuelles archivées et citables : https://dblp.org/xml/release/

Seule la bibliothèque standard de Python 3.8+ est utilisée.
Un journal horodaté est écrit dans journal_dblp.txt (à joindre au supplément).
"""
import csv, difflib, gzip, hashlib, html, os, re, sys, time, unicodedata
from collections import Counter, defaultdict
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
TYPES_PUBLIES = ("article", "inproceedings", "incollection")   # revue, conférence, chapitre

LIBELLE = {   # mêmes libellés que l'API de DBLP
    "article": "Journal Articles", "inproceedings": "Conference and Workshop Papers",
    "incollection": "Parts in Books or Collections", "book": "Books and Theses",
    "phdthesis": "Books and Theses", "mastersthesis": "Books and Theses",
    "proceedings": "Editorship", "data": "Data and Artifacts",
}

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
# Pré-filtre rapide (une seule expression) ; le détail terme par terme n'est calculé qu'ensuite.
CRYPTO_ANY = re.compile("|".join("(?:%s)" % rx.pattern for _, rx in CRYPTO))

def qv_titre(tn):
    """tn : titre déjà normalisé. Renvoie (termes neuronaux, termes crypto)."""
    if not CRYPTO_ANY.search(tn):
        return [], []
    c = [t for t, rx in CRYPTO if rx.search(tn)]
    n = [t for t, rx in NEURAL if rx.search(tn)]
    return n, c

STOP = set("a an the of for and or on in to with via by from using under over at as is are its toward towards "
           "based new".split())

# ---------------------------------------------------------------------------
# Lecture de l'export : un enregistrement par élément de premier niveau.
# Dans dblp.xml, chaque enregistrement commence sur une ligne « <type ... key="..."> »
# et chaque champ tient sur une ligne. Les entités (&eacute; ...) sont celles de HTML.
# ---------------------------------------------------------------------------
TYPES = "article|inproceedings|proceedings|book|incollection|phdthesis|mastersthesis|www|data"
RX_DEBUT = re.compile(r"<(%s)\s([^>]*key=[^>]*)>" % TYPES)
RX_ATTR = re.compile(r'(\w+)="([^"]*)"')
RX_CHAMP = re.compile(r"<(title|year|journal|booktitle|ee|author|editor)(?:\s[^>]*)?>(.*?)</\1>", re.S)
RX_BALISE = re.compile(r"<[^>]+>")

def texte(x):
    return re.sub(r"\s+", " ", html.unescape(RX_BALISE.sub("", x))).strip()

def enregistrements(chemin):
    # Un enregistrement peut commencer au milieu d'une ligne, juste après la fin du
    # précédent (« </inproceedings><inproceedings ...> ») : on parcourt donc chaque ligne
    # tant qu'elle contient une fin puis un début d'enregistrement.
    with gzip.open(chemin, "rt", encoding="latin-1") as fh:   # tout le non-ASCII est en entités
        typ, attrs, buf, fin = None, None, [], None
        for ligne in fh:
            reste = ligne
            while reste:
                if typ is None:
                    m = RX_DEBUT.search(reste)
                    if not m:
                        break
                    typ, attrs = m.group(1), dict(RX_ATTR.findall(m.group(2)))
                    fin, buf, reste = "</%s>" % typ, [], reste[m.end():]
                k = reste.find(fin)
                if k < 0:
                    buf.append(reste)
                    break
                buf.append(reste[:k])
                if typ != "www":
                    yield typ, attrs, "".join(buf)
                typ, reste = None, reste[k + len(fin):]

def notice(typ, attrs, corps):
    ch = defaultdict(list)
    for nom, val in RX_CHAMP.findall(corps):
        ch[nom].append(texte(val))
    ee = ch.get("ee", [])
    doi = next((re.sub(r"^https?://(dx\.)?doi\.org/", "", e) for e in ee if "doi.org/" in e), "")
    informal = attrs.get("publtype", "") in ("informal", "informal withdrawn")
    return {
        "key": attrs.get("key", ""),
        "titre": (ch.get("title") or [""])[0].rstrip("."),
        "venue": "; ".join(ch.get("journal") or ch.get("booktitle") or []),
        "annee": (ch.get("year") or [""])[0],
        "type": "Informal and Other Publications" if informal else LIBELLE.get(typ, typ),
        "doi": doi,
        "ee": "; ".join(ee),
        "auteurs": "; ".join(ch.get("author") or ch.get("editor") or []),
        "_publie": typ in TYPES_PUBLIES and not informal,
    }

def is_preprint(key):
    return key.startswith(PREPRINT_KEYS)

# ---------------------------------------------------------------------------
# Tâche « statut » : index de mots-signatures pour ne comparer avec difflib
# que les titres DBLP qui partagent des mots rares avec un préprint.
# ---------------------------------------------------------------------------
class Statut:
    def __init__(self, log):
        with open("preprints.csv", encoding="utf-8") as fh:
            self.rows = list(csv.DictReader(fh))
        self.log = log
        self.tn = [norm(r["titre"]) for r in self.rows]
        mots = [[w for w in t.split() if w not in STOP] for t in self.tn]
        df = Counter(w for m in mots for w in set(m))
        self.index = defaultdict(list)      # mot-signature -> préprints
        self.besoin = []                    # nombre de mots-signatures à partager
        for i, m in enumerate(mots):
            sig = sorted(set(m), key=lambda w: (df[w], -len(w), w))[:4]
            self.besoin.append(min(2, len(sig)))
            for w in sig:
                self.index[w].append(i)
        self.exact = defaultdict(list)
        for i, t in enumerate(self.tn):
            self.exact[t].append(i)
        self.best = [(0.0, None)] * len(self.rows)
        self.n_cmp = 0
        log(f"[statut] {len(self.rows)} préprints à vérifier")

    def voir(self, h, tn):
        cand = Counter()
        for w in set(tn.split()):
            for i in self.index.get(w, ()):
                cand[i] += 1
        ids = {i for i, k in cand.items() if k >= self.besoin[i]} | set(self.exact.get(tn, ()))
        for i in ids:
            sm = difflib.SequenceMatcher(None, self.tn[i], tn)
            if sm.real_quick_ratio() < SEUIL_DOUTE or sm.quick_ratio() < SEUIL_DOUTE:
                continue
            self.n_cmp += 1
            s = sm.ratio()
            if s > self.best[i][0]:
                self.best[i] = (s, h)

    def ecrire(self):
        out = []
        for r, (s, h) in zip(self.rows, self.best):
            statut = "publié" if h and s >= SEUIL else "à vérifier" if h and s >= SEUIL_DOUTE \
                else "aucune version publiée trouvée"
            out.append({**r, "statut": statut, "similarite": f"{s:.3f}",
                        "dblp_key": h["key"] if h else "", "dblp_titre": h["titre"] if h else "",
                        "venue": h["venue"] if h else "", "annee_pub": h["annee"] if h else "",
                        "type": h["type"] if h else "", "doi": h["doi"] if h else ""})
        with open("statut_preprints.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
        self.log(f"[statut] {self.n_cmp} comparaisons difflib ; résultat : {dict(Counter(o['statut'] for o in out))}")

# ---------------------------------------------------------------------------
class Source:
    def __init__(self, log):
        self.log, self.toutes, self.qv = log, [], []

    def voir(self, h, tn):
        n, c = qv_titre(tn)
        if not (n and c):
            return
        try:
            an = int(str(h["annee"])[:4])
        except ValueError:
            an = None
        dans = an is not None and ANNEES[0] <= an <= ANNEES[1]
        row = {k: v for k, v in h.items() if not k.startswith("_")}
        row.update({"termes_neuronaux": "; ".join(n), "termes_crypto": "; ".join(c),
                    "dans_periode": "oui" if dans else "non",
                    "preprint_deja_couvert": "oui" if is_preprint(h["key"]) else "non"})
        self.toutes.append(row)
        if dans and not is_preprint(h["key"]):
            self.qv.append(row)

    def ecrire(self):
        champs = ["key", "titre", "venue", "annee", "type", "doi", "ee", "auteurs",
                  "termes_neuronaux", "termes_crypto", "dans_periode", "preprint_deja_couvert"]
        for nom, data in (("dblp_notices.csv", self.toutes), ("dblp_qv_titres.csv", self.qv)):
            with open(nom, "w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=champs); w.writeheader(); w.writerows(data)
        self.log(f"[source] {len(self.toutes)} notices DBLP satisfont QV sur le titre (toutes années) ; "
                 f"{len(self.qv)} en 2015-2026 hors CoRR/IACR ; "
                 f"par type : {dict(Counter(r['type'] for r in self.qv))}")

# ---------------------------------------------------------------------------
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    chemin = sys.argv[1]
    tache = sys.argv[2] if len(sys.argv) > 2 else "tout"
    if tache not in ("statut", "source", "tout"):
        sys.exit("tâche inconnue : " + tache)
    jf = open("journal_dblp.txt", "a", encoding="utf-8")
    def log(m):
        line = f"{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC  {m}"
        print(line, flush=True); jf.write(line + "\n"); jf.flush()
    mt = datetime.fromtimestamp(os.path.getmtime(chemin), timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    log(f"Début : tâche={tache}, export={os.path.basename(chemin)} ({os.path.getsize(chemin)} octets, "
        f"modifié le {mt}), Python {sys.version.split()[0]}")
    log(f"SHA-256 {os.path.basename(chemin)} : {sha256(chemin)}")
    taches = []
    if tache in ("statut", "tout"):
        taches.append(("statut", Statut(log)))
    if tache in ("source", "tout"):
        taches.append(("source", Source(log)))
    st = dict(taches).get("statut")
    so = dict(taches).get("source")
    t0, n, derniere = time.time(), 0, Counter()
    for typ, attrs, corps in enregistrements(chemin):
        h = notice(typ, attrs, corps)
        n += 1
        derniere[h["type"]] += 1
        tn = norm(h["titre"])
        if st and h["_publie"] and not is_preprint(h["key"]):
            st.voir(h, tn)
        if so:
            so.voir(h, tn)
        if n % 1000000 == 0:
            log(f"  {n} notices lues ({time.time() - t0:.0f} s)")
    log(f"Export lu : {n} notices (hors pages d'auteurs) en {time.time() - t0:.0f} s ; "
        f"par type : {dict(derniere)}")
    for _, t in taches:
        t.ecrire()
    for p in ("statut_preprints.csv", "dblp_notices.csv", "dblp_qv_titres.csv"):
        if os.path.exists(p):
            log(f"SHA-256 {p} : {sha256(p)}")
    log("Fin")

if __name__ == "__main__":
    main()
