# Glossary of French names in the scripts, data and logs

The scripts were written and run in French. Their file names, column names,
values and log messages are kept as they were produced, so that the SHA-256
hashes in `journal_dblp.txt` still match and the files are the ones behind
the published results. This glossary and the English log translations are
reading aids. When a translation and an original differ, the original is
authoritative.

## English translations of the logs

Each log has an English translation next to it, with the suffix `.en.txt`.
Timestamps, counts, hashes and URLs are copied unchanged.

| Original (authoritative) | English translation |
|---|---|
| `filtre_resume.txt` | `filtre_resume.en.txt` |
| `journal_dblp.txt` | `journal_dblp.en.txt` |
| `journal_dblp_essais_annules.txt` | `journal_dblp_essais_annules.en.txt` |
| `couplage V2/journal_couplage.txt` | `couplage V2/journal_couplage.en.txt` |
| `fusion + amelioration V2/journal_resumes_dblp.txt` | `fusion + amelioration V2/journal_resumes_dblp.en.txt` |
| `fusion + amelioration V2/journal_ameliorations.txt` | `fusion + amelioration V2/journal_ameliorations.en.txt` |
| `fusion + amelioration V2/fusion_resume.txt` | `fusion + amelioration V2/fusion_resume.en.txt` |
| `fusion + amelioration V2/pdf_a_ajouter_a_la_main.txt` | `fusion + amelioration V2/pdf_a_ajouter_a_la_main.en.txt` |

`journal_dblp_essais_annules.txt` means "log of cancelled DBLP attempts". It
records a DBLP API run that was interrupted without output, and a first run
on the DBLP export that was discarded. The results come from the run logged
in `journal_dblp.txt`.

`verification_chiffres.py` ("count verification") was written after the runs.
Its input `corpus_89.csv` and its outputs `journal_verification.txt`,
`dblp_deduplication.csv`, `corpus_89_recovery.csv` and `candidats_260.csv` are
in English already and have no `.en` copy.

## English versions of the CSV files

Each CSV file has an English version next to it, with the suffix `.en.csv`
(for example `filtre_decisions.csv` and `filtre_decisions.en.csv`), in every
directory. Same rows, same order, same number of columns. Only these are
translated:

- the column names (header row), as listed below;
- `oui` / `non` → `yes` / `no`;
- the `statut` values (`publié` → `published`, `aucune version publiée trouvée`
  → `no published version found`, `à vérifier` → `to be checked`);
- the `regle` texts of `filtre_decisions.csv` (see "Screening codes" below);
- `DBLP-titre` → `DBLP-title` and `notice QV` → `QV record`.

Article titles, abstracts, quoted sentences, authors, identifiers, DOIs,
years and scores are copied unchanged: titles and abstracts are the original
English text of the publications. The scripts read the French originals,
whose SHA-256 hashes are in `journal_dblp.txt`; the `.en.csv` files are
reading aids only.

| French column | English column in `.en.csv` |
|---|---|
| `annee` | `year` |
| `identifiant` | `identifier` |
| `titre` | `title` |
| `resume` | `abstract` |
| `cadre` | `framework` |
| `cadre_du_corpus` | `corpus_framework` |
| `code_filtre` | `screening_code` |
| `doi_dblp` | `dblp_doi` |
| `doi_publie` | `published_doi` |
| `source_doi` | `doi_source` |
| `retenu` | `retained` |
| `regle` | `rule` |
| `statut` | `status` |
| `similarite`, `sim_titre` | `title_similarity` |
| `dblp_titre` | `dblp_title` |
| `annee_pub` | `publication_year` |
| `auteurs` | `authors` |
| `termes_neuronaux`, `termes_crypto` | `neural_terms`, `crypto_terms` |
| `dans_periode` | `in_period` |
| `preprint_deja_couvert` | `preprint_already_covered` |
| `n_liens`, `liens` | `n_links`, `links` |
| `cite_corpus`, `cite` | `cites_corpus`, `cites` |
| `cite_par_corpus`, `cite_par` | `cited_by_corpus`, `cited_by` |
| `retenu_k3` | `retained_k3` |
| `rang` | `rank` |
| `score_fusion` | `fusion_score` |
| `frameworks_proches` | `closest_frameworks` |
| `liens_avec` | `linked_with` |
| `ameliore` | `improves_on` (`classement_fusion`), `improvement_claimed` (`ameliorations`) |
| `sauvegarde` | `safeguard` |
| `conclusion_lue` | `conclusion_read` |
| `battus_resume`, `battus_conclusion` | `beaten_in_abstract`, `beaten_in_conclusion` |
| `battus_corpus`, `battus_top` | `beaten_corpus_frameworks`, `beaten_top200_systems` |
| `phrases` | `sentences` |
| `titre (85 car.)` | `title (first 85 chars)` |
| `frameworks connus nommés dans le résumé` | `known frameworks named in the abstract` |

`source`, `doi`, `code`, `key`, `venue`, `type`, `ee`, `tfidf`, `dblp_key` and
`evaluable` are already English and keep their names.

## Directories and files

| French name | Meaning |
|---|---|
| `couplage V2/` | Citation coupling (citation-based snowballing), version 2 |
| `fusion + amelioration V2/` | Rank fusion and claimed improvements, version 2 |
| `filtre.py` | Screening filter without AI |
| `couplage.py` | Citation coupling script |
| `fusion.py` | Rank fusion script |
| `ameliorations.py` | Claimed-improvement detection script |
| `resumes_dblp.py` | Retrieves abstracts of DBLP records |
| `notices_qv.csv` | Records returned by the QV verification search |
| `preprints.csv` | arXiv and IACR ePrint preprints among those records |
| `filtre_decisions.csv` | Screening decision for each record |
| `filtre_resume.txt` | Screening summary |
| `statut_preprints.csv` | Publication status of each preprint, found in DBLP |
| `dblp_notices.csv` | DBLP records whose title has a cryptography term and a neural term |
| `dblp_qv_titres.csv` | DBLP records whose title meets the QV query, 2015-2026, excluding CoRR and IACR ePrint |
| `journal_*.txt` | Run log (`journal` = log) |
| `corpus.csv`, `corpus_doi.csv` | The 93 frameworks of the survey corpus, before and after the DOI lookup |
| `candidats.csv`, `candidats_doi.csv` | Candidate records, before and after the DOI lookup |
| `graphe_citations.json` | Citation graph: references and citations of each DOI |
| `couplage_candidats.csv` | Citation links between each candidate and the corpus |
| `validation_corpus.csv` | Leave-one-out validation on the corpus frameworks |
| `ameliore_baseline.csv` | Records whose abstract names a known framework and claims an improvement (abstract only) |
| `notices_dblp.csv` | DBLP candidate records with the abstract found at Crossref |
| `classement_fusion.csv` | Final relevance ranking |
| `fusion_resume.txt` | Ranking summary |
| `ameliorations.csv` | Claimed improvements found in abstracts and conclusions |
| `pdf_a_ajouter_a_la_main.txt` | Top-200 articles whose PDF was not downloaded automatically (paywalled, DBLP records, and IACR ePrint, which refused automated downloads), with the expected file name |

## Columns

| Column | Meaning |
|---|---|
| `source` | Database the record comes from |
| `identifiant` | Identifier of the record in that source |
| `annee` | Year |
| `titre` | Title |
| `resume` | Abstract |
| `cadre`, `cadre_du_corpus` | Name of the corpus framework; empty when the record is not in the corpus |
| `code`, `code_filtre` | Screening decision code (see below) |
| `retenu` | Retained (`oui`) or not |
| `regle` | Rule that decided the code, with the terms that triggered it (see below) |
| `statut` | Publication status of a preprint |
| `similarite`, `sim_titre` | Title similarity (difflib ratio, 0 to 1) |
| `dblp_key`, `dblp_titre` | Key and title of the matching DBLP record |
| `venue`, `annee_pub`, `type` | Venue, year and DBLP type of the published version |
| `key`, `ee`, `auteurs` | DBLP key, electronic edition link, authors |
| `termes_neuronaux`, `termes_crypto` | Neural and cryptography terms found in the title |
| `dans_periode` | Year within 2015-2026 (`oui`/`non`) |
| `preprint_deja_couvert` | CoRR or IACR ePrint record, already covered by the QV search (`oui`/`non`) |
| `doi` | DOI already known |
| `doi_dblp` | DOI taken from DBLP |
| `doi_publie` | DOI of the published version, found at Crossref by title |
| `source_doi` | Where the corpus DOI comes from (`notice QV` = the QV record) |
| `n_liens`, `liens` | Number of corpus frameworks linked by citation |
| `cite_corpus`, `cite` | Corpus frameworks that the record cites |
| `cite_par_corpus`, `cite_par` | Corpus frameworks that cite the record |
| `evaluable` | The record has a DOI, so its links can be computed (`oui`/`non`) |
| `retenu_k3` | At least 3 links with the corpus (`oui`/`non`) |
| `rang` | Rank |
| `score_fusion` | Reciprocal rank fusion score |
| `tfidf` | Mean of the 5 highest TF-IDF cosine similarities with corpus frameworks |
| `frameworks_proches` | The 3 most similar corpus frameworks (TF-IDF) |
| `liens_avec` | Corpus frameworks linked by citation |
| `ameliore` | Systems over which an improvement is claimed (`classement_fusion.csv`), or `oui` (`ameliorations.csv`) |
| `sauvegarde` | Retained by the safeguard rule, because an improvement is claimed (`oui`) |
| `conclusion_lue` | A conclusion section was extracted from the PDF (`oui`/`non`) |
| `battus_resume`, `battus_conclusion` | Systems "beaten" (claimed improvement) in the abstract, in the conclusion |
| `battus_corpus`, `battus_top` | Same systems, split into corpus frameworks and top-200 systems |
| `phrases` | Sentences that contain each claim, quoted for checking |
| `titre (85 car.)` | Title, first 85 characters |
| `frameworks connus nommés dans le résumé` | Known frameworks named in the abstract |
| `rang`, `fichier attendu`, `titre` (`pdf_a_ajouter_a_la_main.txt`) | Rank, expected file name, title |

## Values

| Value | Meaning |
|---|---|
| `oui` / `non` | yes / no |
| `publié` | published |
| `aucune version publiée trouvée` | no published version found |
| `à vérifier` | to be checked (title similarity between 0.80 and 0.90) |
| `DBLP-titre` | DBLP record selected on its title (no screening code, as DBLP has no abstract) |

## Screening codes and rule texts (`filtre_decisions.csv`)

| Code | Meaning | Text in the `regle` column |
|---|---|---|
| `E0-survey` | Review article | `titre : <term>` = title: <term> |
| `E0-FL` | Federated learning | `federated` |
| `E0-nocrypto` | No cryptography term | `aucun terme cryptographique` = no cryptography term |
| `E0-nonneural` | Not about neural networks | `modèle non neuronal : <model>` = non-neural model: <model>; `aucun terme neuronal ni « machine learning »` = no neural term and no "machine learning" |
| `E1-noproposal` | No proposed system | `ni proposition dans le résumé ni nom de système dans le titre` = no proposal in the abstract and no system name in the title |
| `E2-noevaluation` | No evaluation | `aucun marqueur d’évaluation` = no evaluation marker |
| `F` | Likely framework (retained) | `proposition : <phrases> ; évaluation : <markers>` = proposal: <phrases>; evaluation: <markers> |
| `S` | Likely supporting study (retained) | `étude d’appui probable : <terms>` = likely supporting study: <terms> |

## Step names in commands and logs

| Name | Meaning |
|---|---|
| `tout` | all (run every step) |
| `statut`, `source` | DBLP tasks: preprint publication status; DBLP as a fifth source |
| `doi`, `liens`, `analyse` | Citation steps: DOI lookup; links (references and citations); analysis |
| `telecharger`, `extraire`, `detecter` | Improvement steps: download PDFs; extract conclusions; detect claims |
