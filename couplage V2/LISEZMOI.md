# Snowballing automatisé par liens de citation (sans IA)

Python 3.8 ou plus récent, sans bibliothèque à installer. Sources de données : **Crossref** et **OpenCitations** (licence CC0). OpenAlex n'est pas utilisé. DBLP ne peut pas servir ici, parce qu'il ne fournit pas les listes de références.

## Lancer
```
python3 couplage.py doi     --contact ton.adresse@irt-systemx.fr
python3 couplage.py liens   --contact ton.adresse@irt-systemx.fr
python3 couplage.py analyse --k 3
```
- **doi** : cherche le DOI des 93 frameworks et des 1 630 candidats (1 450 notices QV retenues par le filtre + 180 notices DBLP nouvelles) qui n'en ont pas. La recherche se fait par titre dans Crossref, avec une similarité d'au moins 0,90. Pour un préprint, c'est le DOI de sa version publiée qui est retenu. Environ 1 300 requêtes.
- **liens** : récupère les références (Crossref et OpenCitations) et les citations (OpenCitations) de chaque DOI. Environ 3 requêtes par DOI, soit de l'ordre de 1 à 2 heures avec un délai de 1 s entre requêtes.
- **analyse** : compte les liens entre chaque candidat et les frameworks du corpus, que le candidat les cite ou soit cité par eux.

Le script garde un cache dans `cache_couplage/` et reprend tout seul s'il est interrompu. Il écrit un journal dans `journal_couplage.txt`. En cas de refus d'accès (erreur 403), il s'arrête : il ne cherche jamais à contourner un blocage.

## Règle et validation
- **La règle** : un candidat est retenu s'il a au moins **k liens** avec des frameworks du corpus. **k est à fixer avant de regarder les résultats** (proposition : k = 3).
- **L'analyse de sensibilité** : le journal donne, pour k = 1 à 5, le nombre de candidats retenus.
- **La validation** : pour chaque framework du corpus, on compte ses liens avec les *autres* frameworks, en le laissant de côté. La part qui atteint k est la sensibilité de la règle, sans circularité (`validation_corpus.csv`).

## Sorties
- `couplage_candidats.csv` : pour chaque candidat, le nombre de liens, les frameworks qu'il cite, ceux qui le citent, et s'il est retenu.
- `validation_corpus.csv`, `graphe_citations.json`, `journal_couplage.txt`.

## Limites à déclarer
- Une notice sans DOI ne peut pas être évaluée par cette méthode : c'est le cas des préprints jamais publiés et sans référence ouverte. L'analyse en donne le nombre.
- Les références dépendent de ce que les éditeurs déposent chez Crossref et OpenCitations. Certains éditeurs n'en déposent aucune.
- Les travaux de 2026 ont encore peu de citations entrantes. Ce sont leurs références sortantes qui les relient au corpus.

## Fichier joint : `ameliore_baseline.csv`
Ce sont les 103 notices retenues par le filtre sans IA dont le résumé nomme un framework connu **et** annonce une amélioration (outperform, speedup, ×, faster than…). 28 sont déjà dans le corpus ; 24 datent de 2025–2026 et n'y sont pas. Les gains annoncés sont ceux que les auteurs revendiquent eux-mêmes : ils ne sont pas comparables entre eux sans lire les articles.

## Version du 02/12 : reconnaissance des travaux sans DOI
USENIX Security, NeurIPS, ICML et arXiv n'attribuent pas de DOI chez Crossref. 27 frameworks du corpus n'en ont donc pas : GAZELLE, DELPHI, Cheetah et d'autres. Le script reconnaît maintenant ces travaux par leur **titre** (au moins 4 mots) dans le texte des références déposées chez Crossref.

`corpus.csv` contient déjà les DOI trouvés au premier passage, plus ceux trouvés par DBLP et dans refs.bib (colonne `source_doi`) : 66 frameworks sur 93 en ont un.

Pour relancer en gardant le travail déjà fait :
1. Copie le dossier `cache_couplage/` de l'ancien dossier dans le nouveau. Les réponses déjà reçues sont réutilisées, sans nouvelle requête.
2. Lance les trois étapes : `doi`, puis `liens`, puis `analyse --k 3`. Elles iront vite, sauf pour les 180 notices DBLP nouvelles.
