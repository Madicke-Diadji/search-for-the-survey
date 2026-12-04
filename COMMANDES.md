# Verification search workflow without AI

This repository contains the scripts, inputs, and results of the verification
search for the revised PPNN survey. Each decision follows a deterministic rule
implemented in the scripts.

The README in each directory and the script headers explain the rules. This
guide gives the order of the commands and the files each step produces.

## Before you begin

- On Windows, use `py -3.14`. Running `python3` may open the Microsoft Store.
- Steps 1 to 3 use the Python standard library. Install these dependencies for
  step 4.

  ```powershell
  py -3.14 -m pip install numpy scikit-learn pypdf
  ```

- Each script reads and writes files in its current working directory. Use
  `cd` to enter the directory for each step.
- Pass your email address with `--contact`. The scripts send it in the
  User-Agent header, as requested by Crossref, OpenCitations, and arXiv.

## Workflow overview

```
notices_qv.csv ──► 1. filtre_sans_ia.py ──► filtre_decisions.csv
preprints.csv  ──► 2. dblp_export.py    ──► statut_preprints.csv, dblp_qv_titres.csv
                                │
             corpus.csv, candidats.csv (prepared from steps 1 and 2)
                                ▼
                     3. couplage V2/couplage.py ──► couplage_candidats.csv, validation_corpus.csv
                                ▼   (copied to the next directory)
        4. fusion + amelioration V2/ ── fusion.py, ameliorations.py ──► classement_fusion.csv
```

---

## 1. Deterministic screening (repository root)

```powershell
cd "search for the survey"
py -3.14 filtre_sans_ia.py
```

| | |
|---|---|
| Input | `notices_qv.csv` with titles and abstracts for the 3,495 QV records |
| Outputs | `filtre_decisions.csv` (the code and rule applied to each record) and `filtre_resume.txt` |
| Runtime | A few seconds |

## 2. Offline DBLP collection (repository root)

The DBLP API blocks requests from `dblp_collecte.py`. This step reads the full
DBLP export.

1. Download `https://dblp.org/xml/dblp.xml.gz` (about 1.1 GB) and store it outside
   OneDrive. Git ignores this export.

2. Run the command with the path to your export.

   ```powershell
   py -3.14 dblp_export.py "C:\path\to\dblp.xml.gz"
   ```

| | |
|---|---|
| Inputs | `preprints.csv` and the `dblp.xml.gz` export |
| Outputs | `statut_preprints.csv` (published version of each preprint), `dblp_notices.csv`, and `dblp_qv_titres.csv` (DBLP as the fifth source) |
| Provenance | `journal_dblp.txt` records the date and SHA-256 hash of the export and the hashes of the outputs |

## 3. Citation-based snowballing (`couplage V2`)

The outputs of steps 1 and 2 were used to prepare `corpus.csv` (93 frameworks)
and `candidats.csv` (1,630 records, including 1,450 screened records and 180
new DBLP records).

```powershell
cd "couplage V2"
py -3.14 couplage.py doi     --contact you@example.com
py -3.14 couplage.py liens   --contact you@example.com
py -3.14 couplage.py analyse --k 3
```

| Step | Purpose | Runtime |
|---|---|---|
| `doi` | Look up missing DOIs in Crossref by title | About 30 minutes |
| `liens` | Retrieve references and citations from Crossref and OpenCitations | 1 to 2 hours |
| `analyse` | Count links between each candidate and the corpus | A few seconds |

- The threshold `k = 3` was set before inspecting the results. The log also
  reports a sensitivity analysis for `k` from 1 to 5.
- The script produces `couplage_candidats.csv`, `validation_corpus.csv`,
  `graphe_citations.json`, and `journal_couplage.txt`.
- Git ignores the response cache in `cache_couplage/`. Rerun the same command
  after an interruption to resume from the cached responses.

## 4. Relevance ranking and claimed improvements (`fusion + amelioration V2`)

From the repository root, copy the three shared inputs into the ranking
directory.

```powershell
$rankingInputs = @(
    'notices_qv.csv'
    'couplage V2/couplage_candidats.csv'
    'couplage V2/validation_corpus.csv'
)
Copy-Item -LiteralPath $rankingInputs -Destination 'fusion + amelioration V2'
```

If the collection cache is available, copy `couplage V2/cache_couplage/` into
the ranking directory to reuse the Crossref responses.

```powershell
cd "fusion + amelioration V2"
py -3.14 resumes_dblp.py   --contact you@example.com
py -3.14 fusion.py 200
py -3.14 ameliorations.py tout --top 200 --contact you@example.com
py -3.14 fusion.py 200
```

| Command | Purpose | Outputs |
|---|---|---|
| `resumes_dblp.py` | Retrieve abstracts for DBLP records from Crossref | `notices_dblp.csv`, `journal_resumes_dblp.txt` |
| `fusion.py 200` (first run) | Produce the initial TF-IDF and citation ranking used by `ameliorations.py` | `classement_fusion.csv` |
| `ameliorations.py tout` | Download arXiv and ePrint PDFs (about 40 minutes), extract conclusions, and detect claimed improvements | `ameliorations.csv`, `journal_ameliorations.txt`, `pdf_a_ajouter_a_la_main.txt` |
| `fusion.py 200` (second run) | Produce the final results using claims from abstracts and conclusions | `classement_fusion.csv`, `fusion_resume.txt` |

- The cutoff `N = 200` was set before inspecting the ranking.
- For paywalled articles from IEEE and ScienceDirect, the file
  `pdf_a_ajouter_a_la_main.txt` lists the expected names. Place any PDFs you
  want to include in `pdf/`, then rerun `ameliorations.py extraire`,
  `ameliorations.py detecter --top 200`, and `fusion.py 200`.
- IACR ePrint returned HTTP 403 for automatic downloads. The script stopped
  querying that source and added its articles to the manual download list.
- Git ignores the downloaded PDFs in `pdf/` (about 900 MB). The PDFs can be
  downloaded again, and the publishers hold the rights to them.

### Results from 2 December 2026

The run logs `journal_ameliorations.txt` and `fusion_resume.txt` report the
following counts.

- The script downloaded 521 PDFs while ePrint was unavailable and extracted
  conclusions from 448.
- It detected claimed improvements in 99 records. Of these, 88 had claims in
  the abstract and 24 in the conclusion, including 11 with claims in the
  conclusion alone.
- The ranking contains 1,538 records. The top 200 contains 39 of the 67
  frameworks in the corpus considered at this stage.
- The top 200 and the inclusion rule together retained 257 records, including
  43 corpus frameworks and 214 new candidates.

---

## Repository files

The repository contains the Python scripts, reference inputs, survey results,
and provenance logs. The directories `couplage/`, `fusion/`, and
`fusion + amelioration/` contain historical scripts.

Git ignores local copies of the three shared inputs, the two screening outputs
from step 1, the DBLP export, response caches, and downloaded PDFs.
