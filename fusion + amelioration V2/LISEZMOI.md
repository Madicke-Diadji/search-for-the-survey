# Classement par pertinence et améliorations annoncées (sans IA)

Le dossier contient les scripts de classement et d'analyse des améliorations.
Avant de les lancer, copier `notices_qv.csv` depuis la racine, puis
`couplage_candidats.csv` et `validation_corpus.csv` depuis `couplage V2`.
[Étape 4 de COMMANDES.md](../COMMANDES.md)

## 1. Classement par pertinence
```
python3 fusion.py 200
```
Dépendances : numpy et scikit-learn. Sortie : `classement_fusion.csv`.

## 2. Améliorations annoncées dans le résumé et la conclusion
```
pip install pypdf
python3 ameliorations.py tout --top 200 --contact ton.adresse@irt-systemx.fr
```
- **Téléchargement** : le script récupère les PDF arXiv et ePrint (739 notices, accès ouvert), à raison d'un fichier toutes les 3 s, soit environ 40 min. Il reprend où il s'était arrêté.
- **Articles payants** (IEEE, ScienceDirect) : le script ne les télécharge pas. `pdf_a_ajouter_a_la_main.txt` donne la liste de ceux du top 200 (environ 80) et le nom de fichier attendu pour chacun. Enregistre leur PDF dans `pdf/` avec ce nom si tu veux les inclure, puis relance `python3 ameliorations.py extraire` et `python3 ameliorations.py detecter --top 200`.
- **Sortie** : `ameliorations.csv`. Pour chaque article, on y trouve les systèmes « battus », dans le résumé et dans la conclusion, et **les phrases exactes**, pour que tu puisses vérifier.

## 3. Classement mis à jour
Relance ensuite `python3 fusion.py 200` : le bonus d'amélioration tiendra compte de la conclusion.

## La règle de détection
Une phrase du résumé ou de la conclusion compte comme une amélioration annoncée si elle contient à la fois :
- **le nom d'un système**, écrit comme dans son titre : un framework du corpus, ou un système du top N ;
- **un marqueur de gain** : outperform, speedup, ×, faster than, reduces latency ou communication, improves…

Le propre nom de l'article est ignoré, et la bibliographie n'est pas lue.

## Limites
- La règle détecte qu'un article **annonce** une amélioration, pas qu'elle est réelle : elle ne vérifie ni le modèle de menace, ni le réseau, ni le modèle évalué.
- Le marqueur « compared with/to » est large : une phrase qui se compare peut annoncer une perte. Les phrases sont fournies pour cette raison.
- Sans PDF, seul le résumé est lu.

## 4. Résumés des notices DBLP (`resumes_dblp.py`)
DBLP ne donne que les titres. Le script lit, pour chaque notice DBLP qui a un DOI (162 sur 180), le résumé déposé par l'éditeur chez Crossref.
```
(copie d'abord le dossier cache_couplage/ du dossier « couplage V2 » ici)
py -3.14 resumes_dblp.py --contact ton.adresse@irt-systemx.fr
py -3.14 ameliorations.py detecter --top 200
py -3.14 fusion.py 200
```
- `notices_dblp.csv` est ensuite lu automatiquement par `fusion.py` et `ameliorations.py`. Les notices DBLP avec résumé passent par le filtre sans IA, puis par le classement, exactement comme les autres.
- Les fiches Crossref sont déjà dans le cache du couplage : en principe, aucune nouvelle requête n'est nécessaire.
- Tous les éditeurs ne déposent pas leurs résumés. Le journal (`journal_resumes_dblp.txt`) donne le nombre de résumés trouvés.
