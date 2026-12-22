# Deterministic screening and DBLP collection

These scripts use Python 3.8 or later and the standard library. Keep the inputs
in the same directory as the scripts and run the commands from that directory.
The full workflow also covers citation snowballing and relevance ranking.
[Workflow commands](COMMANDES.md)

## Survey run results

- Search log. [Supplementary Table S1](tableS1-search-log.pdf): sources, dates,
  counts, queries, syntax tests and deviations from the protocol.

- Screening. [Decisions by record](filtre_decisions.csv) and [screening summary](filtre_resume.txt).
- DBLP collection. [Preprint publication status](statut_preprints.csv), [collected records](dblp_notices.csv), and [titles matching QV](dblp_qv_titres.csv).
- Citation snowballing. [Candidate links](couplage%20V2/couplage_candidats.csv), [corpus validation](couplage%20V2/validation_corpus.csv), and [citation graph](couplage%20V2/graphe_citations.json).
- Relevance ranking. [Final ranking](fusion%20%2B%20amelioration%20V2/classement_fusion.csv), [ranking summary](fusion%20%2B%20amelioration%20V2/fusion_resume.txt), and [claimed improvements](fusion%20%2B%20amelioration%20V2/ameliorations.csv).

## 1. Deterministic screening with `filtre.py`

```
python filtre.py
```

- `notices_qv.csv` contains the 3,495 QV records, with titles and abstracts.
- `filtre_decisions.csv` reports one row per record, with its decision code and
  the rule applied. `filtre_resume.txt` summarizes the results.
- The run takes a few seconds and gives identical results each time.
- The `cadre_du_corpus` column is used solely to measure how many known
  frameworks the filter recovers.

## 2. Offline DBLP collection with `dblp_export.py`

An earlier collector queried the DBLP API. The API returned an anti-bot page
and the requests raised `JSONDecodeError`, so that collector produced no data
and is not included (see `journal_dblp_essais_annules.txt`). The offline
collector reads the full DBLP export instead.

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

## 3. Count verification with `verification_chiffres.py`

```
python verification_chiffres.py
```

Two steps were carried out without a dedicated script: the DBLP deduplication
that prepared `couplage V2/candidats.csv`, and the count of candidates. This
script, written after the runs, recomputes both from the archived files and
stops with an error if its result differs from `candidats.csv`. It changes no
input file.

- DBLP deduplication: of the 472 DBLP records whose titles pass QV, 281 have
  the same normalized title as a QV record, 10 are the published version of a
  QV preprint, and 1 (the workshop version of Delphi) was removed after a
  manual check. 180 new records remain. Two other near-identical titles were
  kept after the same check: an erratum and a PhD thesis. The script lists the
  three decisions with their reason.
- The other 1,450 records of `candidats.csv` are the records of
  `filtre_decisions.csv` with code F or S that are not corpus frameworks. The
  script checks this too.
- Corpus lists: the ranking and the citation links used a working list of 93
  publications (`couplage V2/corpus.csv`). It includes six works that are not
  original frameworks (Nappa, TurboHE, Cheetah, CryptGPU, Lee et al., Ryffel
  et al.) and omits two original frameworks (CHEX-MIX, OLA). The survey counts
  the 89 original frameworks listed in `corpus_89.csv`. The script reports the
  counts on both lists.
- Table 2 (89 frameworks): 66 retrieved in the four sources and retained by the
  filter, 4 excluded, 5 retrieved through DBLP titles only, 14 not retrieved.
  40 of the 66 are in the top 200.
- Candidates: the ranking retained 257 records. 45 are records of the 89
  frameworks: 43 flagged in `cadre_du_corpus`, the DBLP record of SecureNN,
  and CHEX-MIX. 212 remain. Of the 141 DBLP records without an abstract, 52
  have at least 3 citation links to the corpus. 4 of them are original
  frameworks (CHET, FENet, SPHYNX, OLA), leaving 48. Candidates: 212 + 48 = 260.
  With the working list of 93, the same steps give 213 + 49 = 262.
- Outputs: `dblp_deduplication.csv` (decision and QV match for each of the 472
  records), `corpus_89_recovery.csv` (status and best rank of each of the 89
  frameworks), `candidats_260.csv` (the 260 candidates with their origin: 159
  from the top 200, 53 claimed improvements below the top 200, and 48 DBLP
  records without an abstract), and `journal_verification.txt` (counts and
  SHA-256 hashes of the inputs and outputs).

## 4. ScienceDirect records and author keywords

```
python sciencedirect/verification_mots_cles_sd.py
```

The ScienceDirect queries searched the field "Title, abstract or
author-specified keywords" (2015–2026). On 29/11/2026, `sd_traite.py`
(ScienceDirect processing) read the RIS exports and applied the exact QV check
to the title, abstract and author keywords (RIS field `KW`) of each record.
`build_tri_sd.py` (builds the screening workbook) then removed duplicates and
wrote `registre_sd.csv` (ScienceDirect register, 529 records) and `tri_sd.xlsx`
(screening workbook). The sheets of `tri_sd.xlsx` are in French; they list the
records to be screened, the records whose date is to be checked, the duplicates
removed, and the screening instructions. `comptes_sd.txt` (counts) gives the
counts; it is in French. The 474 ScienceDirect records of `notices_qv.csv` are
the rows of `registre_sd.csv` whose `etat` (status) column reads "à trier" (to
be screened) or "date à vérifier" (date to be checked).

These scripts ran in the environment of Claude on claude.ai, so they contain
paths of that environment and are provided as they were run. Of the 25 RIS
files listed in `empreintes_exports_sd.txt` (SHA-256 hashes of the exports),
22 were recovered with the same SHA-256 (`final/`). SD-1_p01, SD-22 and SD-24
were lost. The records of SD-22 and SD-24 also appear in other files; SD-1_p01
held 43 records found in no other file.

`journal_exports_sd_chrome.csv` (log of the ScienceDirect exports, made in
Chrome on 29/11/2026, 12:25–12:33 UTC) gives, for each query and result page,
the number of results displayed (`nb_affiche`) and the number of records
selected for export (`notices_selectionnees`). The file is in French. The
displayed numbers add up to 918, and so do the selected records. The 21
queries with results produced the 25 RIS files of `empreintes_exports_sd.txt`
(4 pages for SD-1, 2 for SD-8, 1 for each of the others); SD-19, SD-20 and
SD-23 returned no results. The remarks note that the first page of SD-1 was
downloaded four times as identical files, of which one was kept. The click
times (`horodatage_clic_ms`) were rounded by spreadsheet software, except in
the first row.

`verification_mots_cles_sd.py` (keyword check) reuses the term lists and
functions of `sd_traite.py` and changes no input file.

- It re-runs the check on the 22 files: the terms of all 486 records found
  there are identical to those of `registre_sd.csv`.
- 52 ScienceDirect records of `notices_qv.csv` fail QV on title and abstract
  alone. For each of them, `registre_sd.csv` holds a term that is absent from
  the title and abstract.
- 49 of the 52 satisfy QV once the author keywords of the RIS files are added.
  The other 3 come from SD-1_p01. They satisfy QV with the keywords copied from
  their article pages on 20/12/2026 (`mots_cles_pages_sd_20261220.tsv`, author
  keywords copied from the article pages).
- Outputs: `controle_qv_mots_cles_52.csv` (QV check with keywords: the 52
  records, their keywords and the terms found) and `journal_verification_sd.txt`
  (run log; see `journal_*.txt` in GLOSSARY.md).
- Some keyword matches are unrelated to the survey topic (for example
  "homomorphic filtering", an image processing technique). The filter then
  handles these records like any other record.

## 5. Screening status of the 260 candidates and control lists

```
python make_statut.py candidats_260.csv "fusion + amelioration V2/classement_fusion.csv" candidats_260_statut.csv
python verification_controles.py
```

- `candidats_260_statut.csv` (status of the 260 candidates) adds to each of the
  260 candidates its ranking scores and its screening status (Section 2.6.2):
  the outcome of the rapid reading of titles and abstracts, whether the full
  text was assessed, the decision and its rationale. 6 publications were
  assessed and included (Hamster, THEF, Kim and Guyot, Ryffel et al., PAPER,
  HeFUN), nGraph-HE2 is grouped with nGraph-HE, and 253 were not examined in
  detail. The rapid reading was not logged, so no preliminary decision is
  recorded for them; this is not an eligibility exclusion. `make_statut.py`
  writes the file and checks these counts.
- `controle_qv_titre_resume.csv` (QV check on title and abstract) lists the 53
  records of `notices_qv.csv` whose title and abstract do not satisfy QV: the 52
  ScienceDirect records of Section 4 and one IEEE Xplore record exported without
  an abstract.
- `dates_sciencedirect_apres_cutoff.csv` (ScienceDirect dates after the cut-off)
  lists the 35 ScienceDirect records whose exported date is the issue date and
  falls after 31 August 2026. They were kept by the inclusive rule; their online
  date was not checked one by one.
- `verification_controles.py` (check of the control lists) recomputes both lists
  from the archived files and checks their columns against
  `filtre_decisions.csv`, the final ranking and `candidats_260.csv`. It changes
  no file.

## 6. Collection of the four sources (`recherche_vn/`)

```
python recherche_vn/verification_sources.py
```

`notices_qv.csv` (3,495 records) is the union of the four sources of the Vn
search, after removal of duplicates. `recherche_vn/` (Vn search) holds the
files of the collection and `verification_sources.py` (check of the sources)
checks the union. The check needs `openpyxl`.

- `ecarts.csv` (log of deviations from the search protocol, 27–29/11/2026). The
  file is in French; each row gives the date, the protocol rule concerned and
  the reason.
- `protocole-recherche.md` (search protocol, version of 24/11/2026) and
  `protocole-recherche-manuelle.md` (protocol of the logged manual search,
  26/11/2026). Both are in French and are earlier versions. The first one
  gives the Vn query and its translation for each database, and the common
  rules: a single day, the window January 2015 – August 2026 (databases that
  filter by year only are searched over 2015–2026, and later records are then
  classed as out of window), no other filter. It planned Scopus and the ACM
  Digital Library and covered ScienceDirect through Scopus. The second one
  replaced this plan with manual two-term queries. On 27/11/2026, version 2
  of the protocol added IEEE Xplore and ScienceDirect to arXiv and ePrint
  (`ecarts.csv`). Version 2 itself was not kept; its rules are known from
  `ecarts.csv` and from the header of `requetes_ieee_sciencedirect.txt`.
- `requetes_ieee_sciencedirect.txt` (IEEE Xplore and ScienceDirect queries) and
  `vn_requetes_manuelles.py` (manual queries), which wrote it: queries of the
  manual sources. According to `ecarts.csv`, its IEEE queries (first version,
  with wildcards) were replaced; the IEEE queries actually run are stored in
  `ieee/ieee_qv_20261129.json`. Its ScienceDirect queries SD-1 to SD-24 are
  those of Section 4.
- `arxiv_eprint/`: collection of 28/11/2026, 23:16–23:18 UTC.
  - `Méthodologie de recherche systématique.py` (systematic search
    methodology) queried the arXiv API and the ePrint OAI-PMH interface. Its
    file was saved again after the run (29/11, 01:01, Paris time), and
    `journal.json` does not record its hash.
  - `raw/` holds the 47 raw responses (1,524 arXiv and 21,565 ePrint
    records). `journal.json` and `journal.txt` (run log) give their SHA-256
    hashes and the request URLs. `journal.txt` is in French; it gives the
    collection times, the arXiv query and, for each request, its URL, size,
    number of records and SHA-256 hash.
  - `vn_etape2_traitement.py` (step 2 processing; SHA-256 recorded in
    `etape2/comptes_etape2.txt`) applies the window, the exact Vn check and the
    arXiv/ePrint deduplication. It writes `etape2/registre.csv` (register: one
    row per record, with its status and the reason), `etape2/tri_vn.xlsx`
    (screening workbook) and `etape2/comptes_etape2.txt` (step 2 counts): 961
    arXiv and 375 ePrint records to sort. `comptes_etape2.txt` is in French; it
    gives the counts at each filter, the duplicate pairs and the counts per
    term. The sheets of `tri_vn.xlsx` are in French; they list the records to
    be screened, the near-duplicate pairs to decide, and the screening
    instructions.
  - The check re-runs this script on the raw responses: the new
    `registre.csv` is identical, byte for byte, to the archived one.
    `notices_qv.csv` holds these records except ePrint 2018/1056 (HCNN). The
    register flags it as a near duplicate (similarity 0.996) of arXiv
    1811.00778, and only the arXiv record was kept.
- `ieee/ieee_qv_20261129.json`: IEEE Xplore records collected on 29/11/2026,
  17:57–20:09 UTC. It holds the three queries IE-1 to IE-3 (1,584, 370 and 621
  results) and 1,991 distinct records with abstract and keywords.
  - `ecarts.csv` was last updated before this collection. Its entry "IEEE not
    exported, not screened" therefore does not describe the IEEE records of
    the archive.
  - The script that turned these 1,991 records into the 1,686 IEEE records of
    `notices_qv.csv` was not kept. The check accounts for the 305 other records
    (`ieee/ieee_hors_notices_qv.csv`, IEEE records not in `notices_qv.csv`): 242
    exact duplicates of an arXiv or ePrint record (same normalized title or
    DOI), 18 near duplicates (title similarity of at least 0.90) and 44 issues
    dated after 31 August 2026.
  - Dates: the IEEE Xplore interface filters by year only (2015–2026). After
    collection, according to the search protocol of 29/11/2026, records were
    placed in the window by their publication date, and records dated by the
    year only were kept. The 44 records whose publication date falls after
    31 August 2026 were removed, whereas the 35 ScienceDirect records in the
    same situation were kept (Section 5). The check lists 7 records that this
    rule does not explain at first sight:
    - 11514511 and 11657262 are 2025 conferences published in 2026 and lie
      within the window;
    - 11571796, 11589253, 11626118 and 11703571 have a publication date
      written in a non-standard form ("1 Sept.1, 2026", "15 Sept.15, 2026",
      "1 Dec.1, 2026") and were probably read as dated by the year only, hence
      kept;
    - 11494442 (an issue of July–September 2026, a federated-learning paper)
      was removed.
    None of the 7 is among the 260 candidates (`candidats_260.csv`).
  - The manuscript reports 74 IEEE Xplore records dated by the year 2026 only,
    as counted by the original processing script, which was not kept. In
    `notices_qv.csv`, 64 IEEE Xplore records have the year 2026 and no month in
    their publication date (or no date), and 11 have a date written in a
    non-standard form: 10 such as "15 April15, 2026", and EDPPACKT178, whose
    year is 2026 and whose date reads "12/3/2025". That makes 75 in total; the
    difference of one record cannot be traced without that script. All of them
    were kept and screened.
  - All 1,991 records satisfy Vn on title and abstract, except EDPPACKT178,
    exported without an abstract.
- ScienceDirect: see Section 4. The 474 records of `notices_qv.csv` are those
  of `sciencedirect/registre_sd.csv`.
- Output: `journal_verification_sources.txt` (run log).
