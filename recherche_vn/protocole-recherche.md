# Protocole de recherche — requête Vn (révision)

Mis à jour le 24 novembre 2026. Remplace la version du 20 novembre, qui reposait sur la requête V0 à trois blocs. Cette requête est abandonnée : elle ne retrouvait que 43 des 89 cadres sur arXiv et ePrint.

La requête Vn est celle du §2.2 : un bloc neuronal (A) ET un bloc cryptographique (B), sans bloc « privacy-preserving » ni bloc matériel. Ce document en donne la traduction pour chaque base.

---

## 0. Avant de lancer

1. **Vn ou Vn+.** Claude Code teste d'abord les deux sur arXiv et ePrint (tâche 3 du 24/11). Ce document donne Vn. Si des termes de Vn+ sont retenus, je régénère toutes les chaînes. Le test donne aussi une idée du volume à trier.
2. **Scopus.** Vérifie que tu y as accès par la bibliothèque UBS ou par SystemX. Sinon, prends Web of Science. Si tu n'as accès ni à l'un ni à l'autre, préviens-moi avant de lancer quoi que ce soit.
3. **Dossier.** Crée `exports/` dans `recherche_ppnn`, à côté de `comptage.py`.

## 1. Règles communes

- **Une seule journée.** Lance toutes les bases le même jour : cette date ira dans « executed on [DATE] ».
- **Fenêtre : janvier 2015 – août 2026.** ACM, arXiv et ePrint filtrent au mois ou au jour. Scopus, Web of Science et IEEE ne filtrent qu'à l'année : prends 2015–2026. La fusion classera en « hors fenêtre » (E5) les notices postérieures à août 2026, d'après la date de l'export.
- **Aucun autre filtre** (ni langue, ni type de document). Toutes les exclusions se font au tri, pour être comptées.
- **Recopie la requête telle que la base la réaffiche** après exécution. Cela permet de repérer une réécriture silencieuse.
- **Exporte toujours la liste complète**, pas seulement le nombre affiché.
- **Note tout dans `journal_recherche.csv`** (section 9), au moment même.

## 2. Qui fait quoi

| ID | Base | Qui | Export | Nom des fichiers |
|---|---|---|---|---|
| SC1 | Scopus | toi | CSV | `SC1_1.csv`, `SC1_2.csv`… |
| WS1 | Web of Science (seulement sans Scopus) | toi | texte brut ou Excel, notice complète | `WS1_1.txt`… |
| IE1a, IE1b | IEEE Xplore (2 requêtes) | toi | CSV | `IE1a_1.csv`, `IE1b_1.csv`… |
| AC1 | ACM Digital Library | toi | BibTeX | `AC1_1.bib`, `AC1_2.bib`… |
| AX1 | arXiv | Claude Code (API) | XML | `AX1_2015.xml`… |
| EP1 | IACR ePrint | Claude Code, ou toi | pages HTML | `EP1_1.html`… |

Compte environ deux heures pour ta part, exports compris.

---

## 3. Requête de référence (§2.2)

```
("neural network*" OR "deep learning" OR "machine learning" OR "transformer*" OR "ViT" OR "ViTs" OR "language model*" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs")
AND
("homomorphic*" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction*" OR "private prediction*" OR "encrypted data")
```

Écarts entre les traductions ci-dessous et cette forme (à reporter dans la Table S1) :
- **Bases sans joker dans les phrases** (ACM, arXiv, ePrint) : singulier et pluriel écrits en entier ; « homomorphic* » devient homomorphic OR homomorphically ; « inner product encryption » est ajouté sans trait d'union.
- **Champs** : titre, résumé et mots-clés partout. Exceptions : arXiv n'a pas de mots-clés, et IEEE cherche dans « All Metadata », qui inclut les auteurs et le titre de la revue. Pour cette raison, GAN, GANs, KAN et KANs sont limités au titre et au résumé dans IEEE : sinon, les auteurs nommés Gan ou Kan seraient ramenés.
- **IEEE** : le bloc B est découpé en deux requêtes (limite de 25 termes par clause).

---

## 4. Scopus (SC1)

1. scopus.com → *Search* → **Advanced document search**.
2. Colle la chaîne ci-dessous, sans rien ajouter.
3. Note le nombre affiché (« X documents found ») et recopie la requête réaffichée.
4. Export : tout sélectionner → *Export* → **CSV**. Coche *Citation information*, *Bibliographical information* et *Abstract & keywords* (pas les références). Si l'export est plafonné, exporte par tranches d'années (par exemple 2015–2020, 2021–2023, 2024–2026) et note chaque tranche.

```
TITLE-ABS-KEY(
  ("neural network*" OR "deep learning" OR "machine learning" OR "transformer*" OR "ViT" OR "ViTs" OR "language model*" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs")
  AND
  ("homomorphic*" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction*" OR "private prediction*" OR "encrypted data")
)
AND PUBYEAR > 2014 AND PUBYEAR < 2027
```

Dans une phrase entre guillemets, Scopus ignore la ponctuation : « two-party » ramène aussi « two party ». Les jokers sont acceptés dans les phrases.

## 5. Web of Science (WS1) — seulement sans Scopus

*Web of Science Core Collection* → **Advanced Search** → colle la chaîne. Note les index couverts par l'abonnement (SCI-EXPANDED, CPCI-S…), car ils changent le nombre de résultats. Exporte par lots de notices complètes.

```
TS=(
  ("neural network*" OR "deep learning" OR "machine learning" OR "transformer*" OR "ViT" OR "ViTs" OR "language model*" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs")
  AND
  ("homomorphic*" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction*" OR "private prediction*" OR "encrypted data")
)
AND PY=(2015-2026)
```

---

## 6. IEEE Xplore (IE1a et IE1b)

1. ieeexplore.ieee.org → *Advanced Search* → onglet **Command Search**.
2. Colle **IE1a** → *Search*. Sur la page de résultats, facette **Year** : 2015 à 2026 → *Apply*.
3. Note le nombre après filtre (« Showing 1-25 of X results ») et recopie la requête réaffichée.
4. Export : *Export* → onglet *Search Results* → **CSV**. Si IEEE refuse d'exporter autant de notices d'un coup, découpe par années.
5. Recommence avec **IE1b**. Les deux requêtes se recouvrent : la fusion retire les doublons.

**IE1a** (bloc neuronal ET primitives cryptographiques) :

```
("All Metadata":"neural network*" OR "All Metadata":"deep learning" OR "All Metadata":"machine learning" OR "All Metadata":"transformer*" OR "All Metadata":"ViT" OR "All Metadata":"ViTs" OR "All Metadata":"language model*" OR "All Metadata":"LLM" OR "All Metadata":"LLMs" OR "All Metadata":"CNN" OR "All Metadata":"CNNs" OR "All Metadata":"convolutional" OR "All Metadata":"generative adversarial" OR "Document Title":GAN OR "Abstract":GAN OR "Document Title":GANs OR "Abstract":GANs OR "All Metadata":"Kolmogorov-Arnold" OR "Document Title":KAN OR "Abstract":KAN OR "Document Title":KANs OR "Abstract":KANs)
AND
("All Metadata":"homomorphic*" OR "All Metadata":"FHE" OR "All Metadata":"CKKS" OR "All Metadata":"BFV" OR "All Metadata":"BGV" OR "All Metadata":"TFHE" OR "All Metadata":"multi-party computation" OR "All Metadata":"multiparty computation" OR "All Metadata":"secure computation" OR "All Metadata":"two-party" OR "All Metadata":"three-party" OR "All Metadata":"2-party" OR "All Metadata":"3-party" OR "All Metadata":"2PC" OR "All Metadata":"3PC" OR "All Metadata":"secret sharing" OR "All Metadata":"secret-shared" OR "All Metadata":"secret shares" OR "All Metadata":"garbled" OR "All Metadata":"garbling" OR "All Metadata":"oblivious transfer" OR "All Metadata":"functional encryption" OR "All Metadata":"inner-product encryption")
```

**IE1b** (bloc neuronal ET termes d'inférence privée) :

```
("All Metadata":"neural network*" OR "All Metadata":"deep learning" OR "All Metadata":"machine learning" OR "All Metadata":"transformer*" OR "All Metadata":"ViT" OR "All Metadata":"ViTs" OR "All Metadata":"language model*" OR "All Metadata":"LLM" OR "All Metadata":"LLMs" OR "All Metadata":"CNN" OR "All Metadata":"CNNs" OR "All Metadata":"convolutional" OR "All Metadata":"generative adversarial" OR "Document Title":GAN OR "Abstract":GAN OR "Document Title":GANs OR "Abstract":GANs OR "All Metadata":"Kolmogorov-Arnold" OR "Document Title":KAN OR "Abstract":KAN OR "Document Title":KANs OR "Abstract":KANs)
AND
("All Metadata":"secure inference" OR "All Metadata":"private inference" OR "All Metadata":"oblivious inference" OR "All Metadata":"encrypted inference" OR "All Metadata":"cryptographic inference" OR "All Metadata":"secure prediction*" OR "All Metadata":"private prediction*" OR "All Metadata":"encrypted data")
```

Limites : 22 termes dans le premier bloc, 23 et 8 dans le second ; 4 et 5 jokers (limites : 25 termes par clause, 10 jokers).

**Si IEEE refuse IE1a** (message d'erreur sur le nombre de termes), remplace-la par ces trois requêtes et note-les séparément :

IE1a-HE :
```
("All Metadata":"neural network*" OR "All Metadata":"deep learning" OR "All Metadata":"machine learning" OR "All Metadata":"transformer*" OR "All Metadata":"ViT" OR "All Metadata":"ViTs" OR "All Metadata":"language model*" OR "All Metadata":"LLM" OR "All Metadata":"LLMs" OR "All Metadata":"CNN" OR "All Metadata":"CNNs" OR "All Metadata":"convolutional" OR "All Metadata":"generative adversarial" OR "Document Title":GAN OR "Abstract":GAN OR "Document Title":GANs OR "Abstract":GANs OR "All Metadata":"Kolmogorov-Arnold" OR "Document Title":KAN OR "Abstract":KAN OR "Document Title":KANs OR "Abstract":KANs)
AND
("All Metadata":"homomorphic*" OR "All Metadata":"FHE" OR "All Metadata":"CKKS" OR "All Metadata":"BFV" OR "All Metadata":"BGV" OR "All Metadata":"TFHE")
```

IE1a-MPC :
```
("All Metadata":"neural network*" OR "All Metadata":"deep learning" OR "All Metadata":"machine learning" OR "All Metadata":"transformer*" OR "All Metadata":"ViT" OR "All Metadata":"ViTs" OR "All Metadata":"language model*" OR "All Metadata":"LLM" OR "All Metadata":"LLMs" OR "All Metadata":"CNN" OR "All Metadata":"CNNs" OR "All Metadata":"convolutional" OR "All Metadata":"generative adversarial" OR "Document Title":GAN OR "Abstract":GAN OR "Document Title":GANs OR "Abstract":GANs OR "All Metadata":"Kolmogorov-Arnold" OR "Document Title":KAN OR "Abstract":KAN OR "Document Title":KANs OR "Abstract":KANs)
AND
("All Metadata":"multi-party computation" OR "All Metadata":"multiparty computation" OR "All Metadata":"secure computation" OR "All Metadata":"two-party" OR "All Metadata":"three-party" OR "All Metadata":"2-party" OR "All Metadata":"3-party" OR "All Metadata":"2PC" OR "All Metadata":"3PC" OR "All Metadata":"secret sharing" OR "All Metadata":"secret-shared" OR "All Metadata":"secret shares" OR "All Metadata":"garbled" OR "All Metadata":"garbling" OR "All Metadata":"oblivious transfer")
```

IE1a-FE :
```
("All Metadata":"neural network*" OR "All Metadata":"deep learning" OR "All Metadata":"machine learning" OR "All Metadata":"transformer*" OR "All Metadata":"ViT" OR "All Metadata":"ViTs" OR "All Metadata":"language model*" OR "All Metadata":"LLM" OR "All Metadata":"LLMs" OR "All Metadata":"CNN" OR "All Metadata":"CNNs" OR "All Metadata":"convolutional" OR "All Metadata":"generative adversarial" OR "Document Title":GAN OR "Abstract":GAN OR "Document Title":GANs OR "Abstract":GANs OR "All Metadata":"Kolmogorov-Arnold" OR "Document Title":KAN OR "Abstract":KAN OR "Document Title":KANs OR "Abstract":KANs)
AND
("All Metadata":"functional encryption" OR "All Metadata":"inner-product encryption")
```

« transformer* » ramène aussi des transformateurs électriques : c'est attendu, ces notices seront exclues au tri.

---

## 7. ACM Digital Library (AC1)

On passe par l'éditeur de syntaxe.

1. dl.acm.org → **Advanced Search**.
2. *Search items from* : **The ACM Full-Text Collection**. Le *Guide to Computing Literature* ajouterait surtout des doublons d'IEEE et de Scopus.
3. Requête d'amorce : dans *Search Within*, champ **Keywords**, tape `homomorphic`. Dans *Publication Date*, **Custom range : January 2015 → August 2026**. Lance la recherche.
4. Page de résultats : *Edit Search* → en bas, **View Query Syntax**. Regarde le nom affiché pour le champ des mots-clés. S'il s'écrit autrement que `Keyword` (par exemple `Keywords`), remplace `Keyword:` par ce nom dans la chaîne ci-dessous.
5. Dans **Edit Query**, remplace tout le contenu par la chaîne ci-dessous → *Search*. Vérifie que le filtre de date est toujours actif.
6. Note le nombre affiché. Exporte aussi le CSV de la requête (syntaxe, date, nombre de résultats) : il servira pour la Table S1.
7. Export des notices : 50 résultats par page → *Select All* → *Export Citations* → **BibTeX**, page par page (ou l'option « tous les résultats » si elle existe).

```
(Title:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") OR Abstract:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") OR Keyword:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs"))
AND
(Title:("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data") OR Abstract:("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data") OR Keyword:("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data"))
```

**Si ACM refuse la requête** (trop longue), lance ces deux requêtes à la place :

AC1a :
```
(Title:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") OR Abstract:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") OR Keyword:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs"))
AND
(Title:("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption") OR Abstract:("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption") OR Keyword:("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption"))
```

AC1b :
```
(Title:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") OR Abstract:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") OR Keyword:("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs"))
AND
(Title:("secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data") OR Abstract:("secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data") OR Keyword:("secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data"))
```

---

## 8. arXiv (AX1) — Claude Code

Requête à passer à l'API (`export.arxiv.org/api/query`), avec les préfixes `ti:` et `abs:`. Le préfixe `all:` est à éviter : il couvre aussi les noms d'auteurs, et GAN ou KAN ramèneraient tous les auteurs nommés Gan ou Kan. Si une réponse dépasse 2000 résultats, découpe par année de soumission, comme le 20/11, en respectant 3 secondes entre deux appels.

```
(ti:"neural network" OR abs:"neural network" OR ti:"neural networks" OR abs:"neural networks" OR ti:"deep learning" OR abs:"deep learning" OR ti:"machine learning" OR abs:"machine learning" OR ti:"transformer" OR abs:"transformer" OR ti:"transformers" OR abs:"transformers" OR ti:"ViT" OR abs:"ViT" OR ti:"ViTs" OR abs:"ViTs" OR ti:"language model" OR abs:"language model" OR ti:"language models" OR abs:"language models" OR ti:"LLM" OR abs:"LLM" OR ti:"LLMs" OR abs:"LLMs" OR ti:"CNN" OR abs:"CNN" OR ti:"CNNs" OR abs:"CNNs" OR ti:"convolutional" OR abs:"convolutional" OR ti:"generative adversarial" OR abs:"generative adversarial" OR ti:"GAN" OR abs:"GAN" OR ti:"GANs" OR abs:"GANs" OR ti:"Kolmogorov-Arnold" OR abs:"Kolmogorov-Arnold" OR ti:"KAN" OR abs:"KAN" OR ti:"KANs" OR abs:"KANs")
AND (ti:"homomorphic" OR abs:"homomorphic" OR ti:"homomorphically" OR abs:"homomorphically" OR ti:"FHE" OR abs:"FHE" OR ti:"CKKS" OR abs:"CKKS" OR ti:"BFV" OR abs:"BFV" OR ti:"BGV" OR abs:"BGV" OR ti:"TFHE" OR abs:"TFHE" OR ti:"multi-party computation" OR abs:"multi-party computation" OR ti:"multiparty computation" OR abs:"multiparty computation" OR ti:"secure computation" OR abs:"secure computation" OR ti:"two-party" OR abs:"two-party" OR ti:"three-party" OR abs:"three-party" OR ti:"2-party" OR abs:"2-party" OR ti:"3-party" OR abs:"3-party" OR ti:"2PC" OR abs:"2PC" OR ti:"3PC" OR abs:"3PC" OR ti:"secret sharing" OR abs:"secret sharing" OR ti:"secret-shared" OR abs:"secret-shared" OR ti:"secret shares" OR abs:"secret shares" OR ti:"garbled" OR abs:"garbled" OR ti:"garbling" OR abs:"garbling" OR ti:"oblivious transfer" OR abs:"oblivious transfer" OR ti:"functional encryption" OR abs:"functional encryption" OR ti:"inner-product encryption" OR abs:"inner-product encryption" OR ti:"inner product encryption" OR abs:"inner product encryption" OR ti:"secure inference" OR abs:"secure inference" OR ti:"private inference" OR abs:"private inference" OR ti:"oblivious inference" OR abs:"oblivious inference" OR ti:"encrypted inference" OR abs:"encrypted inference" OR ti:"cryptographic inference" OR abs:"cryptographic inference" OR ti:"secure prediction" OR abs:"secure prediction" OR ti:"secure predictions" OR abs:"secure predictions" OR ti:"private prediction" OR abs:"private prediction" OR ti:"private predictions" OR abs:"private predictions" OR ti:"encrypted data" OR abs:"encrypted data")
AND submittedDate:[201501010000 TO 202608312359]
```

## 9. IACR Cryptology ePrint Archive (EP1)

1. eprint.iacr.org/search, case **Match anything**.
2. **Test des parenthèses** (trois recherches, sans filtre de date) :
   - T1 : `"neural network" AND "homomorphic encryption"` → n1
   - T2 : `"neural network" AND "secret sharing"` → n2
   - T3 : `"neural network" AND ("homomorphic encryption" OR "secret sharing")` → n3

   Le test est réussi si max(n1, n2) ≤ n3 ≤ n1 + n2. Sinon, arrête-toi et envoie-moi n1, n2 et n3.
3. Regarde dans l'aide si la recherche peut être limitée au titre, au résumé et aux mots-clés. Sinon, note-le : les noms d'auteurs (Gan, Kan) ajouteront du bruit, qui sera exclu au tri.
4. Colle la chaîne ci-dessous. *Submitted after* : **2015-01-01** ; *Submitted before* : **2026-08-31**.
5. Note le nombre affiché, puis enregistre chaque page de résultats (`EP1_1.html`, `EP1_2.html`…), ou laisse Claude Code les récupérer.

```
("neural network" OR "neural networks" OR "deep learning" OR "machine learning" OR "transformer" OR "transformers" OR "ViT" OR "ViTs" OR "language model" OR "language models" OR "LLM" OR "LLMs" OR "CNN" OR "CNNs" OR "convolutional" OR "generative adversarial" OR "GAN" OR "GANs" OR "Kolmogorov-Arnold" OR "KAN" OR "KANs") AND ("homomorphic" OR "homomorphically" OR "FHE" OR "CKKS" OR "BFV" OR "BGV" OR "TFHE" OR "multi-party computation" OR "multiparty computation" OR "secure computation" OR "two-party" OR "three-party" OR "2-party" OR "3-party" OR "2PC" OR "3PC" OR "secret sharing" OR "secret-shared" OR "secret shares" OR "garbled" OR "garbling" OR "oblivious transfer" OR "functional encryption" OR "inner-product encryption" OR "inner product encryption" OR "secure inference" OR "private inference" OR "oblivious inference" OR "encrypted inference" OR "cryptographic inference" OR "secure prediction" OR "secure predictions" OR "private prediction" OR "private predictions" OR "encrypted data")
```

Les termes avec un trait d'union sont entre guillemets : hors guillemets, ePrint lit le « - » comme une exclusion.

---

## 10. Journal (`journal_recherche.csv`, futur Table S1)

Une ligne par requête réellement exécutée : SC1 (ou WS1), IE1a, IE1b (ou IE1a-HE, IE1a-MPC, IE1a-FE), AC1 (ou AC1a, AC1b), AX1, EP1.

| Colonne | Contenu |
|---|---|
| id | identifiant de la requête |
| base | nom de la base |
| date_execution | AAAA-MM-JJ |
| interface | Advanced search, Command Search… |
| champs | TITLE-ABS-KEY, All Metadata… |
| requete_reaffichee | la requête telle que la base l'affiche |
| filtres | années, période, collection |
| resultats_affiches | nombre affiché par la base |
| fichiers_exportes | noms des fichiers |
| notices_dans_fichiers | nombre de notices dans les fichiers |
| remarques | erreurs, découpages, plafond d'export, test ePrint (n1, n2, n3) |

`comptage.py` compare `resultats_affiches` et `notices_dans_fichiers` : un écart devra être expliqué dans la Table S1.

## 11. Après les recherches

Donne `exports/` et le journal à Claude Code avec cette consigne :

```
Fusionne les exports de exports/ (un identifiant de requête par fichier, d'après son nom).
Dédoublonne par DOI, identifiant arXiv, identifiant ePrint, puis titre normalisé ;
vérifie à la main les cas limites et liste-les.
Produis tri.csv au format attendu par comptage.py, une ligne par notice unique :
id_notice, sources (identifiants de requête séparés par « ; »), titre, resume, annee, mois,
doi, arxiv, eprint, hors_fenetre (oui si avant 01/2015 ou après 08/2026, avec le champ
de date utilisé noté dans remarque), cadre_version_soumise (id C001–C089 de cadres.csv
quand la notice correspond à un des 89 cadres, y compris sous un autre titre), et les
colonnes vides code_tr, code_ti, cadres, code_tr_2, code_ti_2, remarque.
Puis lance : python comptage.py calculer
```

## 12. Sources qui ne sont pas interrogées séparément

| Source | Traitement | Justification |
|---|---|---|
| ScienceDirect | Via Scopus | Scopus indexe les revues Elsevier. ScienceDirect n'accepte pas les jokers avec les opérateurs booléens et limite le nombre de connecteurs par champ. |
| SpringerLink | Via Scopus | La recherche avancée de SpringerLink porte sur le texte intégral ou sur le titre seul, pas sur le résumé. |
| USENIX, NeurIPS, PMLR | Couverture partielle par Scopus, arXiv, ePrint et le snowballing | Leurs sites n'ont pas de recherche booléenne. `comptage.py` mesure le rappel sur les cadres publiés dans ces venues. |
| Google Scholar | Snowballing seulement | Recherche non reproductible, export complet impossible. |
| NSF.gov | Retiré | Ce n'est pas une base bibliographique. |

## Sources consultées pour la syntaxe

- IEEE Xplore, aide du moteur de recherche (jokers, termes par clause) : https://ieeexplore.ieee.org/Xplorehelp/searching-ieee-xplore/search-engine
- IEEE Xplore, Command Search : https://ieeexplore.ieee.org/Xplorehelp/searching-ieee-xplore/command-search
- Scopus, recherche avancée : https://www.elsevier.support/scopus/answer/how-can-i-best-use-the-advanced-search
- Scopus, export : https://www.elsevier.support/scopus/answer/how-do-i-export-documents-from-scopus
- Web of Science, règles de recherche : https://webofscience.help.clarivate.com/en-us/Content/search-rules.htm
- ACM DL, requêtes personnalisées : https://libraries.acm.org/training-resources/new-dl-features/advanced-search-custom-queries
- ACM DL, racinisation et phrases (guide UCL) : https://library-guides.ucl.ac.uk/ACM-Digital-Library/techniques-for-searching
- arXiv API, manuel : https://info.arxiv.org/help/api/user-manual.html
- IACR ePrint, aide de recherche : https://eprint.iacr.org/search
