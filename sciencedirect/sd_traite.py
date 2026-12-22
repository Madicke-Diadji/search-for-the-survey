# Traitement des exports RIS ScienceDirect : comptes, fenêtre, contrôle Vn, doublons internes et avec arXiv/ePrint.
import sys, re, csv, glob, os, unicodedata, json, difflib
sys.path.insert(0, "/home/claude/rerun/check")
SRC, REG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
N = ["neural network*", "deep learning", "machine learning", "transformer*", "vit", "vits", "language model*", "llm", "llms",
     "cnn", "cnns", "convolutional", "generative adversarial", "gan", "gans", "kolmogorov arnold", "kan", "kans"]
C = ["homomorphic*", "fhe", "ckks", "bfv", "bgv", "tfhe", "multi party computation", "multiparty computation", "secure computation",
     "two party", "three party", "2 party", "3 party", "2pc", "3pc", "secret sharing", "secret shared", "secret shares", "garbled",
     "garbling", "oblivious transfer", "functional encryption", "inner product encryption", "secure inference", "private inference",
     "oblivious inference", "encrypted inference", "cryptographic inference", "secure prediction*", "private prediction*", "encrypted data"]
def rx(t):
    w = t.endswith("*"); t = t.rstrip("*")
    return (t, re.compile(r"(?:^| )" + re.escape(t) + (r"[a-z0-9]*" if w else "") + r"(?= |$)"))
RN, RC = [rx(t) for t in N], [rx(t) for t in C]
def nz(s): return " ".join(re.sub(r"[^a-z0-9]", " ", unicodedata.normalize("NFKC", s or "").lower()).split())
def hits(t, R): return [k for k, r in R if r.search(t)]
def parse(f):
    recs, cur, tag = [], None, None
    for line in open(f, encoding="utf-8-sig"):
        m = re.match(r"^([A-Z][A-Z0-9])  - ?(.*)$", line.rstrip("\n"))
        if not m:
            if cur is not None and tag == "AB" and line.strip(): cur["AB"][-1] += " " + line.strip()
            continue
        tag, val = m.groups()
        if tag == "TY": cur = {"TY": val}
        elif tag == "ER": recs.append(cur); cur = None
        elif cur is not None: cur.setdefault(tag, []).append(val.strip())
    return recs
rows = []
for f in sorted(glob.glob(SRC + "/SD-*.ris"), key=lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p)]):
    q = os.path.basename(f)[:-4]
    for i, r in enumerate(parse(f), 1):
        g = lambda k: " ".join(r.get(k, []))
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", g("DO")).lower()
        pii = (re.search(r"/pii/(\w+)", g("UR")) or [None, ""])[1]
        da = g("DA").strip("/").replace("/", "-"); py = g("PY")
        t = nz(g("T1") + " " + g("AB") + " " + " ".join(r.get("KW", [])))
        hn, hc = hits(t, RN), hits(t, RC)
        rows.append(dict(fichier=q, rang=i, pii=pii, doi=doi, titre=g("T1"), revue=g("JO") or g("BT"), annee=py, date=da,
                         resume="oui" if g("AB") else "non", termes_neuronaux="|".join(hn), termes_crypto="|".join(hc),
                         vn="oui" if hn and hc else "non",
                         fenetre="oui" if "2015-01-01" <= (da if len(da) == 10 else py + "-01-01") <= "2026-08-31" else "non",
                         lien=g("UR")))
# registre arXiv/ePrint (notices à trier uniquement)
reg = [r for r in csv.DictReader(open(REG, encoding="utf-8-sig"), delimiter=";") if r["etat"] not in ("exclue",)]
rdoi = {r["doi"].lower(): r for r in reg if r["doi"]}
rtit = {nz(r["titre"]): r for r in reg}
json.dump(rows, open(OUT + "/sd_rows.json", "w"), ensure_ascii=False, indent=0)
print("registre retenu:", len(reg), "| états:", sorted({r['etat'] for r in reg}))
