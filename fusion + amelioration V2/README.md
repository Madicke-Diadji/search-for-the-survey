# Relevance ranking and claimed improvements without AI

Before running the scripts, copy `notices_qv.csv` from the repository root and
`couplage_candidats.csv` and `validation_corpus.csv` from `couplage V2`.
[Workflow commands, step 4](../COMMANDES.md)

## 1. Relevance ranking

```
python3 fusion.py 200
```

`fusion.py` requires NumPy and scikit-learn and produces
`classement_fusion.csv`.

## 2. Claimed improvements in abstracts and conclusions

```
pip install pypdf
python3 ameliorations.py tout --top 200 --contact you@example.com
```

- The script downloads open-access PDFs from arXiv and ePrint. It processes
  739 records, allows 3 seconds per file, and can resume after an
  interruption. This takes about 40 minutes.
- For paywalled papers from IEEE or ScienceDirect,
  `pdf_a_ajouter_a_la_main.txt` lists the papers in the top 200 (about 80) and
  the expected filenames. To include a paper, add its PDF to `pdf/` and run
  `python3 ameliorations.py extraire` followed by
  `python3 ameliorations.py detecter --top 200`.
- `ameliorations.csv` lists the systems each paper claims to outperform in the
  abstract or conclusion and includes the exact sentences for review.

## 3. Final results with conclusions

Run `python3 fusion.py 200` again to include records that claim improvements
in their conclusions.

## Detection rule

A sentence in the abstract or conclusion counts as a claimed improvement
when it contains both of the following.

- The name of a corpus framework or a system in the top `N`, written as in its
  title.
- A gain marker such as "outperform," "speedup," "×," "faster than,"
  "reduces latency," "reduces communication," or "improves."

The script excludes the paper's own system name and skips the bibliography.

## Limitations

- Detection flags the authors' claims. Assessing the gains requires checking
  the threat model, network, and evaluated model.
- Broad phrases such as "compared with" or "compared to" may describe a loss.
  The output includes the sentences so readers can check them.
- For papers without a PDF, only the abstract is analyzed.

## 4. DBLP abstracts with `resumes_dblp.py`

DBLP supplies titles for this search. For each of the 162 DBLP records with a
DOI out of 180, the script looks for an abstract deposited with Crossref.

Copy `cache_couplage/` from `couplage V2` into this directory if it is available
before running the following commands.

```powershell
py -3.14 resumes_dblp.py --contact you@example.com
py -3.14 ameliorations.py detecter --top 200
py -3.14 fusion.py 200
```

- `fusion.py` and `ameliorations.py` automatically read `notices_dblp.csv`.
  DBLP records with abstracts go through the same filter and ranking as the
  other records.
- The citation collection cache normally contains the required Crossref
  records, so the script can reuse them.
- Crossref abstract coverage varies by publisher.
  `journal_resumes_dblp.txt` records the number of abstracts found.
