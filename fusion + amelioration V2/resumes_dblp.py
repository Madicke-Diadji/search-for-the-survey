#!/usr/bin/env python3
"""
Retrieve DBLP abstracts from Crossref. DBLP provides titles for this search.
For each record with a DOI, look up the abstract deposited by the publisher.

The script reuses the cache_couplage/ directory from the citation collection.
It sends Crossref requests only for records missing from the cache.

Input   couplage_candidats.csv (records from DBLP)
Output  notices_dblp.csv (source, identifiant, annee, titre, resume, cadre_du_corpus)
        fusion.py and ameliorations.py read this output automatically.
Usage   python3 resumes_dblp.py --contact you@example.com

To reuse earlier Crossref requests, copy cache_couplage/ from the citation
collection directory into this directory first.
"""
import argparse, csv, hashlib, html, json, os, re, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

def log(m):
    l = f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC  {m}"
    print(l)
    open("journal_resumes_dblp.txt", "a", encoding="utf-8").write(l + "\n")

def fiche(doi, contact):
    url = ("https://api.crossref.org/works/" + urllib.parse.quote(doi) +
           "?mailto=" + urllib.parse.quote(contact))
    os.makedirs("cache_couplage", exist_ok=True)
    path = os.path.join("cache_couplage", hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8")), True
    for essai in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"PPNN-survey-revision/1.0 (mailto:{contact})"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8") or "null")
            json.dump(data, open(path, "w", encoding="utf-8"))
            time.sleep(1)
            return data, False
        except urllib.error.HTTPError as e:
            if e.code == 404:
                json.dump(None, open(path, "w", encoding="utf-8")); return None, False
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(30 * (essai + 1)); continue
            if e.code == 403:
                raise SystemExit("Accès refusé (403) : arrêt, sans contournement.")
            raise
    return None, False

def nettoie(jats):
    t = re.sub(r"<jats:title>.*?</jats:title>", " ", jats or "", flags=re.S)   # Remove the "Abstract" heading
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--contact", required=True)
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open("couplage_candidats.csv", encoding="utf-8")) if r["source"] == "DBLP"]
    out, n_doi, n_res, n_cache = [], 0, 0, 0
    for r in rows:
        doi = (r.get("doi") or r.get("doi_publie") or "").strip().lower()
        resume = ""
        if doi:
            n_doi += 1
            data, cache = fiche(doi, a.contact)
            n_cache += cache
            resume = nettoie(((data or {}).get("message") or {}).get("abstract", ""))
            n_res += bool(resume)
        out.append({"source": "DBLP", "identifiant": r["identifiant"], "annee": r["annee"],
                    "titre": r["titre"], "resume": resume, "cadre_du_corpus": ""})
    with open("notices_dblp.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    log(f"Notices DBLP : {len(rows)} ; avec DOI : {n_doi} (fiches déjà en cache : {n_cache}) ; "
        f"résumé trouvé chez Crossref : {n_res} ; sans résumé : {len(rows) - n_res}")

if __name__ == "__main__":
    main()
