# Deterministic screening and DBLP collection

These scripts use Python 3.8 or later and the standard library. Keep the inputs
in the same directory as the scripts and run the commands from that directory.
The full workflow also covers citation snowballing and relevance ranking.
[Workflow commands](COMMANDES.md)

## Survey run results

- Screening. [Decisions by record](filtre_decisions.csv) and [screening summary](filtre_resume.txt).
- DBLP collection. [Preprint publication status](statut_preprints.csv), [collected records](dblp_notices.csv), and [titles matching QV](dblp_qv_titres.csv).
- Citation snowballing. [Candidate links](couplage%20V2/couplage_candidats.csv), [corpus validation](couplage%20V2/validation_corpus.csv), and [citation graph](couplage%20V2/graphe_citations.json).
- Relevance ranking. [Final ranking](fusion%20%2B%20amelioration%20V2/classement_fusion.csv), [ranking summary](fusion%20%2B%20amelioration%20V2/fusion_resume.txt), and [claimed improvements](fusion%20%2B%20amelioration%20V2/ameliorations.csv).

## 1. Deterministic screening with `filtre_sans_ia.py`

```
python filtre_sans_ia.py
```

- `notices_qv.csv` contains the 3,495 QV records, with titles and abstracts.
- `filtre_decisions.csv` reports one row per record, with its decision code and
  the rule applied. `filtre_resume.txt` summarizes the results.
- The run takes a few seconds and gives identical results each time.
- The `cadre_du_corpus` column is used solely to measure how many known
  frameworks the filter recovers.

## 2. Offline DBLP collection with `dblp_export.py`

Requests from `dblp_collecte.py` receive an anti-bot page from the DBLP API and
raise `JSONDecodeError`. The offline collector reads the full DBLP export.

1. Download the [DBLP export](https://dblp.org/xml/dblp.xml.gz) (about 1.1 GB)
   and the [checksum file](https://dblp.org/xml/dblp.xml.gz.md5). Keep the export
   outside OneDrive. [Monthly DBLP releases](https://dblp.org/xml/release/)

2. Run this command from the repository root with the path to your export.

   ```
   python dblp_export.py "C:\path\to\dblp.xml.gz"
   ```

   By default, `tout` runs both tasks. Pass `statut` or `source` as the second
   argument to run one task. On Windows, use `python` or `py`, as `python3` may
   open the Microsoft Store.

| Task | Purpose | Outputs |
|---|---|---|
| `statut` | Search DBLP for a published version of each of the 1,335 arXiv and ePrint preprints. Matches may be journal articles, conference papers, or chapters. Informal publications are excluded. Normalized titles must have a similarity of at least 0.90. Scores from 0.80 up to 0.90 are marked for review. | `statut_preprints.csv` |
| `source` | Use DBLP as a fifth source. Apply the exact QV check to record titles from 2015 to 2026. CoRR and IACR ePrint are already covered and are excluded here. | `dblp_notices.csv`, `dblp_qv_titres.csv` |

- Both tasks scan the export once. The run is offline and gives identical
  results on the same export.
- The full scan applies QV to every DBLP title, avoiding intermediate
  queries and API pagination limits.
- `journal_dblp.txt` records the export date, its SHA-256 hash, and the counts
  and hashes of the outputs. Include it with the export release date in the
  supplement.
- DBLP supplies titles alone for this search. The title-only QV check has lower
  recall than a check using both titles and abstracts.

## 3. Follow-up analysis

Use `statut_preprints.csv`, `dblp_qv_titres.csv`, and `journal_dblp.txt` for the
following steps.

1. Deduplicate the DBLP records against the 3,495 QV records.
2. Count how many of the 14 missing frameworks DBLP recovered.
3. Group preprints by publication status and record their publication venues.
4. Apply the deterministic filter to the titles of the new DBLP records.
