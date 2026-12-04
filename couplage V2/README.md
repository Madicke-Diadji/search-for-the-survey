# Automated citation snowballing without AI

The script uses Python 3.8 or later and the standard library. It retrieves
citation data from Crossref and OpenCitations, which provides open references
and citations under CC0. DBLP lacks the reference lists needed for this step.

## Run the workflow

```
python3 couplage.py doi     --contact you@example.com
python3 couplage.py liens   --contact you@example.com
python3 couplage.py analyse --k 3
```

- `doi` looks up missing DOIs for the 93 frameworks and 1,630 candidates,
  comprising 1,450 screened QV records and 180 new DBLP records. Crossref
  searches by title, with a minimum title similarity of 0.90. For a preprint,
  the script uses the DOI of its published version when available. This step
  takes about 1,300 requests.
- `liens` retrieves references from Crossref and OpenCitations and incoming
  citations from OpenCitations. It makes about three requests per DOI and takes
  about 1 to 2 hours with a 1-second delay between requests.
- `analyse` counts links in either direction between each candidate and the
  frameworks in the corpus.

The script stores responses in `cache_couplage/` to resume after an
interruption and writes `journal_couplage.txt`. If a service returns HTTP 403,
the script stops.

## Rule and validation

- A candidate qualifies if it has at least `k` links with corpus frameworks.
  Set `k` before looking at the results. The proposed threshold is `k = 3`.
- The journal reports the number of retained candidates for each threshold
  from `k = 1` to `k = 5`.
- For validation, leave each corpus framework out and count its links to the
  others. The fraction that reaches `k` estimates the rule's sensitivity
  without testing a framework against itself. See `validation_corpus.csv`.

## Outputs

- `couplage_candidats.csv` lists the link count for each candidate, which
  frameworks it cites, which cite it, and whether it qualifies.
- `validation_corpus.csv`, `graphe_citations.json`, and `journal_couplage.txt`
  record the validation, citation graph, and run log.

## Limitations

- Records without a DOI cannot be evaluated as candidates by this method.
  This includes unpublished preprints with no open reference records. The
  analysis reports how many records fall into this group.
- Coverage depends on the references publishers deposit with Crossref and
  OpenCitations. Some publishers deposit none.
- Works from 2026 still have few incoming citations. Their outgoing references
  provide links to the corpus.

## Baseline improvement claims in `ameliore_baseline.csv`

The file contains 103 records retained by the deterministic filter whose
abstracts name a known framework and claim an improvement using terms such as
"outperform," "speedup," "×," or "faster than." Of these, 28 are already in the
corpus and 24 are from 2025 or 2026 and outside it. The gains are claims made by
the authors. Comparing them requires reading the papers.

## 2 December update for works without a DOI

In this corpus, 27 frameworks lack a Crossref DOI, including GAZELLE, DELPHI,
and Cheetah. This includes works from USENIX Security, NeurIPS, ICML, and arXiv.
The script now matches these works by title in references deposited with
Crossref, using titles with at least four words.

`corpus.csv` includes DOIs found in the initial pass and in DBLP and `refs.bib`,
as recorded in `source_doi`. Of the 93 frameworks, 66 have a DOI.

1. To reuse earlier requests, copy `cache_couplage/` from the old directory
   into this one.
2. Run `doi`, `liens`, and `analyse --k 3`. Cached responses speed up the run.
   The 180 new DBLP records still require new requests.
