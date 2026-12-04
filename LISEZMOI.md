# Scripts sans IA : filtre déterministe et collecte DBLP

Python 3.8 ou plus récent, sans aucune bibliothèque à installer. Mettez tous les fichiers dans un même dossier et lancez les commandes depuis ce dossier.

## 1. Filtre déterministe : `filtre_sans_ia.py`
```
python filtre_sans_ia.py
```
- Entrée : `notices_qv.csv`, les 3 495 notices triées de QV, avec titre et résumé.
- Sorties : `filtre_decisions.csv` (une ligne par notice, avec son code et la règle appliquée) et `filtre_resume.txt`.
- Durée : quelques secondes. Le résultat est identique à chaque exécution.
- La colonne `cadre_du_corpus` sert seulement à mesurer combien de tes frameworks sont retrouvés. Elle n'intervient jamais dans les décisions.

## 2. Collecte DBLP : `dblp_export.py`
L'API de DBLP est désormais protégée par une page anti-robot et ne répond plus aux scripts (`dblp_collecte.py` échoue avec `JSONDecodeError`). Le script travaille donc hors ligne, sur l'export complet de DBLP.

1. Télécharger l'export (environ 1,1 Go, à garder hors de OneDrive) : `https://dblp.org/xml/dblp.xml.gz`, avec son fichier de contrôle `dblp.xml.gz.md5`. Les versions mensuelles archivées sont sur `https://dblp.org/xml/release/`.
2. Lancer, depuis ce dossier :
```
python dblp_export.py C:\Users\madicke-diadji.mbodj\dblp_data\dblp.xml.gz
```
(`tout` par défaut ; `statut` ou `source` en 2ᵉ argument pour une seule tâche. Sous Windows, `python3` ouvre le Microsoft Store : utiliser `python` ou `py`.)

| Tâche | Ce qu'elle fait | Sorties |
|---|---|---|
| `statut` | Pour chacun des 1 335 préprints arXiv et ePrint, cherche dans tout DBLP une version publiée (revue, conférence ou chapitre, hors publications « informal » ; titre normalisé avec une similarité ≥ 0,90 ; entre 0,80 et 0,90 : « à vérifier ») | `statut_preprints.csv` |
| `source` | DBLP utilisé comme 5ᵉ source : contrôle exact de QV **sur le titre** de chaque notice de DBLP, années 2015–2026, hors CoRR et IACR ePrint, déjà couverts | `dblp_notices.csv`, `dblp_qv_titres.csv` |

- **Une seule lecture** de l'export pour les deux tâches, sans réseau ni limite de débit. Le résultat est identique à chaque exécution sur le même export.
- **Plus complet que l'API** : QV est appliqué à tous les titres de DBLP, sans requêtes intermédiaires ni plafond de pagination.
- **Journal** : `journal_dblp.txt` contient la date et l'empreinte SHA-256 de l'export utilisé, les comptes et l'empreinte de chaque fichier produit. Il est à joindre au supplément, avec la date de la version de DBLP.
- **Une limite à déclarer** : DBLP n'a que les titres. La 5ᵉ source applique donc QV au titre seul, ce qui donne un rappel plus faible qu'avec le titre et le résumé.

## 3. Ensuite
Envoie-moi `statut_preprints.csv`, `dblp_qv_titres.csv` et `journal_dblp.txt`. Je ferai alors :
1. le dédoublonnage des notices DBLP avec les 3 495 notices de QV ;
2. le contrôle des 14 frameworks absents : combien DBLP en retrouve ;
3. la répartition des préprints entre publiés et non publiés, avec les lieux de publication ;
4. le filtre sans IA appliqué aux nouvelles notices (sur le titre seulement, puisque DBLP n'a pas de résumé).
