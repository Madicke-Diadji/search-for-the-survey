#!/usr/bin/env python3
"""
Détection, sans IA, des améliorations annoncées dans le RÉSUMÉ et la CONCLUSION.

Question posée à chaque article : annonce-t-il un gain par rapport à un framework
du corpus, ou à un système classé dans le top N du classement par pertinence ?
Règle : une même phrase contient (a) le nom d'un de ces systèmes, écrit comme dans
son titre (respect de la casse), et (b) un marqueur de gain (outperform, speedup,
« × », faster than, reduces latency/communication, improves accuracy, ...).
L'article ne peut pas « s'améliorer » sur lui-même : son propre nom est ignoré.

Étapes :
  telecharger  arXiv et IACR ePrint (accès ouvert) : PDF des notices classées.
               Débit limité (3 s par fichier, comme le demande arXiv) ; reprise possible.
  extraire     pour chaque PDF du dossier pdf/ : texte de la section de conclusion
               (« Conclusion(s) », « Concluding Remarks », « Discussion and Conclusion »,
               jusqu'aux références ou aux remerciements).
  detecter     cherche les phrases d'amélioration dans le résumé et la conclusion.
  tout         les trois.

Articles payants (IEEE, ScienceDirect) : le script ne les télécharge PAS (les conditions
d'utilisation des éditeurs l'interdisent en masse). Pour en inclure, enregistrez
vous-même leur PDF dans pdf/ sous le nom <source>_<identifiant>.pdf, par exemple
pdf/IEEE Xplore_10235511.pdf ; la liste des fichiers attendus pour le top N est écrite
dans pdf_a_ajouter_a_la_main.txt.

Entrées : classement_fusion.csv (sortie de fusion.py), validation_corpus.csv
Sorties : ameliorations.csv (une ligne par article : systèmes « battus » et phrases
          citées, pour vérification), journal_ameliorations.txt
Usage   : python3 ameliorations.py tout --top 200
Dépendance : pypdf (pip install pypdf).
"""
import argparse, csv, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

def log(m):
    l = f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC  {m}"
    print(l)
    with open("journal_ameliorations.txt", "a", encoding="utf-8") as fh:
        fh.write(l + "\n")

def nom_fichier(source, ident):
    return os.path.join("pdf", f"{source}_{ident.replace('/', '-')}.pdf")

# --------------------------------------------------------------------------- noms
NOM_TITRE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9\-\+\.]{1,24})\s*:")
AMBIGUS = {"Force", "Hawk", "Primer", "Octopus", "Shark", "Comet", "Panther", "Iron", "Sigma",
           "Puma", "Falcon", "Cheetah", "Phoenix", "Sphinx", "Ditto", "Zephyr", "Glyph", "Muse"}
# Les noms ambigus sont gardés, mais seulement écrits avec la casse exacte du titre
# et dans une phrase qui contient un marqueur de gain : « Cheetah » seul ne suffit pas.

def systemes(rows, top, corpus_noms):
    noms = {}
    for n in corpus_noms:
        base = n.split(" (")[0]
        if " et al" not in base and len(base) >= 3:
            noms[base] = "corpus"
    for r in rows:
        if int(r["rang"]) <= top:
            m = NOM_TITRE.match(r["titre"])
            if m and len(m.group(1)) >= 3:
                noms.setdefault(m.group(1), f"top{top}")
    return noms

GAIN = re.compile(
    r"outperform\w*|speed\s?-?ups?|\b\d+(\.\d+)?\s?(x|×|times)\b|faster than|more efficient than|"
    r"better than|surpass\w*|improv\w+ (over|upon|on)|reduc\w* (the )?(latency|communication|runtime|"
    r"run time|overhead|cost|rounds)|lower (latency|communication|cost)|less communication|"
    r"compared (to|with)", re.I)

def phrases(texte):
    texte = re.sub(r"\s+", " ", texte or "")
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", texte)

def detecte(texte, noms, propre):
    trouves, cites = set(), []
    for p in phrases(texte):
        if not GAIN.search(p):
            continue
        hit = [n for n in noms if n != propre and re.search(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", p)]
        if hit:
            trouves |= set(hit)
            cites.append(p.strip()[:400])
    return trouves, cites

# --------------------------------------------------------------------------- PDF
def url_pdf(source, ident):
    if source == "arXiv":
        return f"https://export.arxiv.org/pdf/{ident}"
    if source == "ePrint":
        return f"https://eprint.iacr.org/{ident}.pdf"
    return None

def telecharger(rows, top, contact, sources):
    """Télécharge les PDF en accès ouvert. Si une source refuse l'accès (403) ou limite
    le débit (429), le script cesse d'interroger CETTE source (sans contourner le blocage)
    et continue avec les autres ; ses articles du top N passent dans la liste « à la main »."""
    os.makedirs("pdf", exist_ok=True)
    bloquees, a_la_main = set(), []
    for r in rows:
        f = nom_fichier(r["source"], r["identifiant"])
        if os.path.exists(f):
            continue
        u = url_pdf(r["source"], r["identifiant"])
        if not u or r["source"] not in sources or r["source"] in bloquees:
            if int(r["rang"]) <= top:
                a_la_main.append(f"{r['rang']}\t{f}\t{r['titre']}")
            continue
        try:
            req = urllib.request.Request(u, headers={"User-Agent": f"PPNN-survey-revision/1.0 (mailto:{contact})"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            if data[:4] == b"%PDF":
                open(f, "wb").write(data)
            else:
                log(f"pas un PDF : {u}")
        except urllib.error.HTTPError as e:
            log(f"HTTP {e.code} : {u}")
            if e.code in (403, 429):
                bloquees.add(r["source"])
                log(f"[telecharger] {r['source']} refuse l'accès : cette source n'est plus interrogée "
                    "(pas de contournement) ; ses articles du top passent dans la liste à la main")
                if int(r["rang"]) <= top:
                    a_la_main.append(f"{r['rang']}\t{f}\t{r['titre']}")
        except Exception as e:
            log(f"erreur {e} : {u}")
        time.sleep(3)
    open("pdf_a_ajouter_a_la_main.txt", "w", encoding="utf-8").write(
        "rang\tfichier attendu\ttitre\n" + "\n".join(sorted(a_la_main, key=lambda x: int(x.split("\t")[0]))) + "\n")
    log(f"[telecharger] PDF présents : {len(os.listdir('pdf'))} ; sources bloquées : {sorted(bloquees) or 'aucune'} ; "
        f"articles du top {top} à ajouter à la main : {len(a_la_main)} (voir pdf_a_ajouter_a_la_main.txt)")

TITRE_CONCL = re.compile(r"\n\s*(\d+\.?\s*|[IVX]+\.?\s*)?(conclusions?|concluding remarks|"
                         r"discussion and conclusions?|conclusion and future work|conclusions and future work|"
                         r"summary and conclusions?)\s*\n", re.I)
FIN = re.compile(r"\n\s*(references|bibliography|acknowledg\w*|appendix)\s*\n", re.I)

def conclusion(pdf):
    from pypdf import PdfReader
    try:
        txt = "\n".join((p.extract_text() or "") for p in PdfReader(pdf).pages)
    except Exception as e:
        log(f"lecture impossible : {pdf} ({e})")
        return None
    m = None
    for m in TITRE_CONCL.finditer(txt):
        pass                                   # dernière occurrence : la vraie conclusion
    if not m:
        return ""
    reste = txt[m.end():]
    f = FIN.search(reste)
    return (reste[:f.start()] if f else reste[:6000]).strip()

# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=["telecharger", "extraire", "detecter", "tout"])
    ap.add_argument("--top", type=int, default=200)
    ap.add_argument("--contact", default="")
    ap.add_argument("--sources", default="arXiv,ePrint", help="sources à télécharger, ex. arXiv")
    a = ap.parse_args()
    rows = list(csv.DictReader(open("classement_fusion.csv", encoding="utf-8")))
    resumes = {(r["source"], r["identifiant"]): r["resume"]
               for f in ("notices_qv.csv", "notices_dblp.csv") if os.path.exists(f)
               for r in csv.DictReader(open(f, encoding="utf-8"))}
    corpus = [r["cadre"] for r in csv.DictReader(open("validation_corpus.csv", encoding="utf-8"))]
    log(f"Début : étape={a.etape}, top={a.top}, notices classées={len(rows)}")

    if a.etape in ("telecharger", "tout"):
        if "@" not in a.contact:
            raise SystemExit("Indiquez --contact avec votre adresse (en-tête User-Agent).")
        telecharger(rows, a.top, a.contact, set(a.sources.split(",")))

    concl = {}
    if a.etape in ("extraire", "detecter", "tout"):
        n_ok = n_sans = 0
        for r in rows:
            f = nom_fichier(r["source"], r["identifiant"])
            if os.path.exists(f):
                c = conclusion(f)
                if c:
                    concl[(r["source"], r["identifiant"])] = c; n_ok += 1
                else:
                    n_sans += 1
        log(f"[extraire] conclusions extraites : {n_ok} ; PDF sans section de conclusion reconnue : {n_sans}")

    if a.etape in ("detecter", "tout"):
        noms = systemes(rows, a.top, corpus)
        log(f"[detecter] systèmes de référence : {len(noms)} "
            f"({sum(1 for v in noms.values() if v == 'corpus')} du corpus, le reste du top {a.top})")
        out = []
        for r in rows:
            k = (r["source"], r["identifiant"])
            m = NOM_TITRE.match(r["titre"]); propre = m.group(1) if m else ""
            ra, pa = detecte(resumes.get(k, ""), noms, propre)
            rc, pc = detecte(concl.get(k, ""), noms, propre)
            out.append({"rang": r["rang"], "source": r["source"], "identifiant": r["identifiant"],
                        "titre": r["titre"], "conclusion_lue": "oui" if k in concl else "non",
                        "battus_resume": "; ".join(sorted(ra)), "battus_conclusion": "; ".join(sorted(rc)),
                        "battus_corpus": "; ".join(sorted(n for n in ra | rc if noms[n] == "corpus")),
                        "battus_top": "; ".join(sorted(n for n in ra | rc if noms[n] != "corpus")),
                        "ameliore": "oui" if ra | rc else "",
                        "phrases": " || ".join(pa + pc)[:2000],
                        "cadre_du_corpus": r["cadre_du_corpus"]})
        with open("ameliorations.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
        n_r = sum(1 for o in out if o["battus_resume"]); n_c = sum(1 for o in out if o["battus_conclusion"])
        n_c_seul = sum(1 for o in out if o["battus_conclusion"] and not o["battus_resume"])
        log(f"[detecter] améliorations annoncées : résumé {n_r} ; conclusion {n_c} "
            f"(dont {n_c_seul} trouvées seulement dans la conclusion) ; total {sum(1 for o in out if o['ameliore'])}")
    log("Fin")

if __name__ == "__main__":
    main()
