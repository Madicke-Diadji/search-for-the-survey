# Recherche de vérification sans IA : commandes à exécuter

Ce dépôt contient les scripts, les entrées et les résultats de la recherche de
vérification (révision du survey PPNN). Aucun modèle de langage n'est utilisé :
chaque décision vient d'une règle écrite dans un script et produit le même résultat
à chaque exécution.

Le détail des règles est dans les `LISEZMOI.md` de chaque dossier et dans l'en-tête
de chaque script. Ce fichier donne l'**ordre des commandes** et ce que chacune produit.

## Avant de commencer

- **Python** : sous Windows, `python3` ouvre le Microsoft Store. Utiliser `py -3.14`.
- **Bibliothèques** : les étapes 1 à 3 n'utilisent que la bibliothèque standard.
  L'étape 4 a besoin de :
  ```powershell
  py -3.14 -m pip install numpy scikit-learn pypdf
  ```
- **Dossier courant** : chaque script lit et écrit ses fichiers dans le dossier
  d'où il est lancé. Il faut toujours se placer dans le bon dossier avec `cd`.
- **`--contact`** : votre adresse électronique. Elle est envoyée dans l'en-tête
  User-Agent, comme le demandent Crossref, OpenCitations et arXiv.

## Vue d'ensemble

```
notices_qv.csv ──► 1. filtre_sans_ia.py ──► filtre_decisions.csv
preprints.csv  ──► 2. dblp_export.py    ──► statut_preprints.csv, dblp_qv_titres.csv
                                │
           corpus.csv, candidats.csv (préparés à partir de 1 et 2)
                                ▼
                     3. couplage V2/couplage.py ──► couplage_candidats.csv, validation_corpus.csv
                                ▼   (copiés dans le dossier suivant)
        4. fusion + amelioration V2/ ── fusion.py, ameliorations.py ──► classement_fusion.csv
```

---

## 1. Filtre déterministe (dossier racine)

```powershell
cd "search for the survey"
py -3.14 filtre_sans_ia.py
```
| | |
|---|---|
| Entrée | `notices_qv.csv` : les 3 495 notices de QV, avec titre et résumé |
| Sorties | `filtre_decisions.csv` (code et règle appliquée pour chaque notice), `filtre_resume.txt` |
| Durée | quelques secondes |

## 2. DBLP hors ligne (dossier racine)

L'API de DBLP bloque les requêtes de `dblp_collecte.py`. La collecte utilise donc
l'export complet de DBLP.

1. Télécharger `https://dblp.org/xml/dblp.xml.gz` (environ 1,1 Go, **non versionné**)
   et le garder hors de OneDrive.
2. Lancer :
   ```powershell
   py -3.14 dblp_export.py CHEMIN\dblp.xml.gz
   ```
| | |
|---|---|
| Entrée | `preprints.csv`, l'export `dblp.xml.gz` |
| Sorties | `statut_preprints.csv` (version publiée de chaque préprint), `dblp_notices.csv`, `dblp_qv_titres.csv` (DBLP comme 5ᵉ source) |
| Traçabilité | `journal_dblp.txt` : date et empreinte SHA-256 de l'export utilisé, empreinte de chaque sortie |

## 3. Couplage par citations (dossier `couplage V2`)

Les fichiers `corpus.csv` (93 frameworks) et `candidats.csv` (1 630 notices :
1 450 retenues par le filtre et 180 nouvelles notices DBLP) ont été préparés à
partir des sorties des étapes 1 et 2.

```powershell
cd "couplage V2"
py -3.14 couplage.py doi     --contact VOTRE.ADRESSE@irt-systemx.fr
py -3.14 couplage.py liens   --contact VOTRE.ADRESSE@irt-systemx.fr
py -3.14 couplage.py analyse --k 3
```
| Étape | Rôle | Durée |
|---|---|---|
| `doi` | Cherche dans Crossref, par le titre, les DOI manquants | environ 30 min |
| `liens` | Récupère les références et les citations (Crossref, OpenCitations) | 1 à 2 h |
| `analyse` | Compte les liens entre chaque candidat et le corpus | quelques secondes |

- **k = 3** a été fixé avant de regarder les résultats. Le journal donne aussi
  k = 1 à 5, pour l'analyse de sensibilité.
- **Sorties** : `couplage_candidats.csv`, `validation_corpus.csv`,
  `graphe_citations.json` et `journal_couplage.txt`.
- **Reprise** : les réponses sont gardées dans `cache_couplage/`, qui n'est pas
  versionné. Si le script est interrompu, relancer la même commande suffit.

## 4. Classement et améliorations annoncées (dossier `fusion + amelioration V2`)

Depuis la racine du dépôt, copier les trois entrées communes dans le dossier du
classement.

```powershell
$entreesClassement = @(
    'notices_qv.csv'
    'couplage V2/couplage_candidats.csv'
    'couplage V2/validation_corpus.csv'
)
Copy-Item -LiteralPath $entreesClassement -Destination 'fusion + amelioration V2'
```

Si le cache de la collecte existe, copier aussi `couplage V2/cache_couplage/` dans
le dossier du classement pour réutiliser les réponses Crossref déjà reçues.

```powershell
cd "fusion + amelioration V2"
py -3.14 resumes_dblp.py   --contact VOTRE.ADRESSE@irt-systemx.fr
py -3.14 fusion.py 200
py -3.14 ameliorations.py tout --top 200 --contact VOTRE.ADRESSE@irt-systemx.fr
py -3.14 fusion.py 200
```
| Commande | Rôle | Sorties |
|---|---|---|
| `resumes_dblp.py` | Récupère chez Crossref le résumé des notices DBLP | `notices_dblp.csv`, `journal_resumes_dblp.txt` |
| `fusion.py 200` (1ʳᵉ fois) | Premier classement (TF-IDF et citations), qui sert d'entrée à `ameliorations.py` | `classement_fusion.csv` |
| `ameliorations.py tout` | Télécharge les PDF arXiv et ePrint (environ 40 min), lit les conclusions, détecte les améliorations annoncées | `ameliorations.csv`, `journal_ameliorations.txt`, `pdf_a_ajouter_a_la_main.txt` |
| `fusion.py 200` (2ᵉ fois) | Classement final, qui tient compte des conclusions | `classement_fusion.csv`, `fusion_resume.txt` |

- **N = 200** a été fixé avant de regarder le classement.
- **Articles payants** (IEEE, ScienceDirect) : ils ne sont pas téléchargés.
  `pdf_a_ajouter_a_la_main.txt` donne leur liste et le nom de fichier attendu.
  Pour les inclure, placer les PDF dans `pdf/`, puis relancer
  `ameliorations.py extraire`, `ameliorations.py detecter --top 200` et `fusion.py 200`.
- **Accès refusé** : IACR ePrint a refusé les téléchargements automatiques (HTTP 403).
  Le script cesse alors d'interroger ce site, sans chercher à contourner le blocage.
  Ses articles sont ajoutés à la liste à compléter à la main.
- **Les PDF** (`pdf/`, environ 900 Mo) ne sont pas versionnés : ils se
  retéléchargent, et leurs droits appartiennent aux éditeurs.

### Résultat de l'exécution du 02/12/2026

D'après `journal_ameliorations.txt` et `fusion_resume.txt` :
- **PDF** : 521 téléchargés (ePrint bloqué) ; conclusion extraite dans 448.
- **Améliorations annoncées** : 99 notices (88 dans le résumé, 24 dans la
  conclusion, dont 11 seulement dans la conclusion).
- **Classement** : 1 538 notices classées. Le top 200 contient 39 des 67 frameworks
  du corpus.
- **Retenus** : 257 notices (top 200 + règle de sauvegarde), dont 43 frameworks
  du corpus et 214 nouveaux candidats.

---

## Fichiers du dépôt

Le dépôt contient les scripts Python, les entrées de référence, les résultats
du survey et leurs journaux de traçabilité. Les dossiers `couplage/`, `fusion/`
et `fusion + amelioration/` contiennent les scripts historiques.

Git ignore les copies locales des trois entrées communes, les deux sorties du
filtre de l'étape 1, l'export DBLP, les caches et les PDF téléchargés.
