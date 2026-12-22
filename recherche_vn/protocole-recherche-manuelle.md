# Protocole : recherche manuelle journalisée et tri (sans OpenAlex)

Fixé le 26 novembre 2026. Remplace OpenAlex (abandonné à la demande de l'auteur) et `protocole-tri.md` (ASReview et SAFE ne servent plus : le volume se trie à la main). `guide-tri.md` reste valable pour les règles de pertinence.

## 1. Sources

| Source | Statut | Comment |
|---|---|---|
| arXiv, IACR ePrint | Fait le 25/11 (requête Vn, export complet) | À recompter sans OpenAlex (§5) |
| IEEE Xplore, ACM DL, ScienceDirect | À faire, à la main | Requêtes à deux termes sur le résumé (ScienceDirect : titre, résumé et mots-clés) |
| SpringerLink | À faire, à la main | Pas de champ résumé : titre seulement |
| USENIX, NeurIPS, PMLR | Non interrogés | Pas de recherche booléenne ; couverts par arXiv, ePrint et le snowballing |
| NSF.gov | Retiré | Ce n'est pas une base bibliographique |

Pourquoi des requêtes à deux termes : le test de syntaxe a montré qu'IEEE Xplore et l'ACM DL comptent mal « A AND (B OR C) », mais correctement « A AND B ». Le test de couverture du 26/11 l'a confirmé sur 14 requêtes par base.

## 2. Termes

- **Neuronaux (5)** : neural network, deep learning, machine learning, transformer, language model. « Convolutional » est inutile : « convolutional neural network » contient « neural network ».
- **Cryptographiques (10)** : homomorphic, multi-party computation, multiparty computation, secret sharing, garbled, oblivious transfer, functional encryption, function secret sharing, secure inference, private inference.

Soit 50 requêtes par base et 200 au total. Elles sont toutes listées, avec leur syntaxe, dans `releve_requetes.csv`.

Limite à déclarer : les acronymes seuls (CNN, LLM, GAN, KAN, ViT, FHE, 2PC) ne sont pas interrogés. Les travaux qui n'utilisent que ces acronymes sont attendus via arXiv et ePrint (requête Vn complète) et via le snowballing.

**Test facultatif, à faire avant de commencer** (réduirait IEEE à 5 requêtes au lieu de 50) :
- T1 : `("Abstract":"neural network" AND "Abstract":"homomorphic")`
- T2 : `("Abstract":"neural network" AND "Abstract":"secret sharing")`
- T3 : `("Abstract":"neural network" AND ("Abstract":"homomorphic" OR "Abstract":"secret sharing"))`

Si max(T1, T2) ≤ T3 ≤ T1 + T2, la syntaxe par champ accepte les groupes de OR : envoie-moi les trois nombres, je régénère les requêtes. Sinon, on garde les 50 requêtes.

## 3. Déroulement, pour chaque requête de `releve_requetes.csv`

1. Coller la requête, appliquer le filtre de date, noter la **date** et le **nombre affiché** (`nb_affiche`).
2. Afficher 100 résultats par page si possible et **lire tous les titres**, sans plafond. En cas de doute, ouvrir le résumé.
3. Retenir chaque titre plausiblement pertinent selon `guide-tri.md` (cadre ou étude d'appui ; en cas de doute, retenir).
4. Noter chaque titre retenu dans `titres_retenus.csv`, avec l'identifiant de la requête. Un titre déjà retenu par une requête précédente : le noter quand même, avec `deja_vu = oui` (cela sert au compte des doublons).
5. Compléter `nb_titres_lus` et `nb_retenus`. Noter toute anomalie (message d'erreur, syntaxe réécrite par la base, filtre perdu) dans `remarques`.

Faire une base par séance, sur le moins de jours possible.

## 4. Tri d'arXiv et d'ePrint

- Toutes les notices uniques d'arXiv et d'ePrint (environ 2000 après dédoublonnage, à recompter) sont triées à la main sur le titre et le résumé, avec `guide-tri.md`.
- **Second évaluateur** : il trie indépendamment un échantillon aléatoire de 10 % des notices (graine notée), pour le kappa demandé par R3 ; désaccords résolus par discussion.
- Second évaluateur : [NOM]

## 5. Consigne pour Claude Code

```
Avant la recherche manuelle :
1. Recompter AX1 et EP1 sans OpenAlex : notices identifiées, doublons (internes et entre
   les deux bases), hors fenêtre, notices uniques à trier. Donner les valeurs de
   [Ndb], [Ndup], [Nout] et [Nscr] pour la Figure 1.
2. Produire tri_ae.csv (notices uniques arXiv + ePrint : id, titre, résumé, année, doi,
   arxiv, eprint, colonnes vides decision, code) et echantillon_eval2.csv (10 %, graine fixe).
Après la recherche manuelle :
3. Contrôler releve_requetes.csv (200 lignes, aucune case vide) et additionner nb_affiche
   par base.
4. Fusionner titres_retenus.csv avec les notices retenues de tri_ae.csv ; dédoublonner par
   DOI, identifiant arXiv ou ePrint, puis titre normalisé ; compter les doublons retirés.
5. Calculer le kappa et l'accord brut sur echantillon_eval2.csv.
6. Recalculer le test 2 (ensemble de validation, 105 travaux) : part retrouvée par arXiv
   et ePrint, par la recherche manuelle (titres retenus), par les deux, puis avec le
   snowballing arrière. Même chose pour les 89 cadres de la phase exploratoire.
7. Mettre à jour comptage.py pour les marqueurs de la Figure 1.
```

## 6. Après le tri

1. Texte intégral (critères du §2.3 ; codes F, S, E1–E6 et NR).
2. Snowballing arrière (Crossref, ou bibliographie du texte intégral) et avant (« Cité par » de Google Scholar ; au-delà de [C] citations, proposition 200 : recherche dans les articles citants avec les termes cryptographiques). Pour chaque étude : date, nombre de citants affiché, nombre trié.
3. Cadres de la phase exploratoire retrouvés par aucune voie : comptés à part ([Nknown]).
