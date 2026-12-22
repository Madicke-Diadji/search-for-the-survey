#!/usr/bin/env python3
"""
Recherche de vérification Vn, protocole v2 (§2b et §2c) : génère les requêtes
manuelles pour IEEE Xplore et ScienceDirect, et le gabarit du journal manuel.

Usage :
    python vn_requetes_manuelles.py vn_20261127_1545
Sorties dans ce dossier :
    requetes_ieee_sciencedirect.txt
    journal_manuel.csv   (n'est pas écrasé s'il existe déjà)
"""

import csv
import os
import sys

VERSION = "1.0 (2026-11-27)"

# --- Vn, forme de référence : 18 + 31 termes (jokers notés *) -----------------
NEURAL = [
    "neural network*", "deep learning", "machine learning", "transformer*",
    "ViT", "ViTs", "language model*", "LLM", "LLMs", "CNN", "CNNs",
    "convolutional", "generative adversarial", "GAN", "GANs",
    "Kolmogorov-Arnold", "KAN", "KANs",
]
CRYPTO = [
    "homomorphic*", "FHE", "CKKS", "BFV", "BGV", "TFHE",
    "multi-party computation", "multiparty computation", "secure computation",
    "two-party", "three-party", "2-party", "3-party", "2PC", "3PC",
    "secret sharing", "secret-shared", "secret shares", "garbled", "garbling",
    "oblivious transfer", "functional encryption", "inner product encryption",
    "secure inference", "private inference", "oblivious inference",
    "encrypted inference", "cryptographic inference",
    "secure prediction*", "private prediction*", "encrypted data",
]
assert len(NEURAL) == 18 and len(CRYPTO) == 31

# --- ScienceDirect : pas de jokers, pluriel automatique -> singulier ----------
SD_NEURAL = [
    "neural network", "deep learning", "machine learning", "transformer", "ViT",
    "language model", "LLM", "CNN", "convolutional", "generative adversarial",
    "GAN", "Kolmogorov-Arnold", "KAN",
]
SD_CRYPTO = [
    "homomorphic", "homomorphically", "FHE", "CKKS",
    "BFV", "BGV", "TFHE", "multi-party computation",
    "multiparty computation", "secure computation", "two-party", "three-party",
    "2-party", "3-party", "2PC", "3PC",
    "secret sharing", "secret-shared", "secret share", "garbled",
    "garbling", "oblivious transfer", "functional encryption", "inner product encryption",
    "secure inference", "private inference", "oblivious inference", "encrypted inference",
    "cryptographic inference", "secure prediction", "private prediction", "encrypted data",
]
assert len(SD_NEURAL) == 13 and len(SD_CRYPTO) == 32

# --- Jeu réduit du repli (5 x 9) ------------------------------------------------
R_NEURAL = ["neural network*", "deep learning", "machine learning", "transformer*", "language model*"]
R_CRYPTO = ["homomorphic*", "multi-party computation", "multiparty computation", "secret sharing",
            "garbled", "oblivious transfer", "functional encryption", "secure inference",
            "private inference"]


def chunks(seq, n):
    return [seq[i:i + n] for i in range(0, len(seq), n)]


# --- IEEE Xplore, Command Search, champ Abstract ----------------------------------
def ie(t):
    return f'"Abstract":"{t}"'


def ie_or(terms):
    return "( " + " OR ".join(ie(t) for t in terms) + " )"


def ie_and(n, c):
    return f"{ie_or(n)} AND {ie_or(c)}"


def ieee_queries():
    q = {}
    q["I1"] = f'{ie("deep learning")} AND {ie("secret sharing")}'
    q["I2"] = f'{ie("deep learning")} AND {ie("garbled")}'
    q["I3"] = f'{ie("deep learning")} AND {ie_or(["secret sharing", "garbled"])}'
    q["I4"] = ie("language model*")
    q["I4r"] = ie("language models")
    q["IE-1"] = ie_and(NEURAL, CRYPTO[:16])
    q["IE-2"] = ie_and(NEURAL, CRYPTO[16:])
    q["I5"] = q["IE-1"]
    na, nb = NEURAL[:9], NEURAL[9:]
    ca, cb, cc = CRYPTO[:11], CRYPTO[11:21], CRYPTO[21:]
    for k, (n, c) in enumerate([(na, ca), (na, cb), (na, cc), (nb, ca), (nb, cb), (nb, cc)], 1):
        q[f"IE-S{k}"] = ie_and(n, c)
    for k, c in enumerate(R_CRYPTO, 1):
        q[f"IE-R{k}"] = " OR ".join(f"( {ie(n)} AND {ie(c)} )" for n in R_NEURAL)
    return q


# --- ScienceDirect, Advanced search, champ Title, abstract or keywords ---------------
def sd(t):
    return f'"{t}"'


def sd_or(terms):
    return "(" + " OR ".join(sd(t) for t in terms) + ")"


def sd_ops(query):
    return sum(query.split().count(op) for op in ("AND", "OR", "NOT"))


def sd_queries():
    q = {}
    q["S1"] = f'{sd("deep learning")} AND {sd("secret sharing")}'
    q["S2"] = f'{sd("deep learning")} AND {sd("garbled")}'
    q["S3"] = f'{sd("deep learning")} AND {sd_or(["secret sharing", "garbled"])}'
    q["S5"] = f'{sd("language model")} AND {sd("homomorphic")}'
    q["S5r"] = f'{sd("language models")} AND {sd("homomorphic")}'
    k = 0
    for n in chunks(SD_NEURAL, 5):
        for c in chunks(SD_CRYPTO, 4):
            k += 1
            q[f"SD-{k}"] = f"{sd_or(n)} AND {sd_or(c)}"
    q["S4"] = q["SD-1"]
    r_n = [t.rstrip("*") for t in R_NEURAL]
    r_c = [t.rstrip("*") for t in R_CRYPTO]
    pairs = [(n, c) for c in r_c for n in r_n]
    for k, grp in enumerate(chunks(pairs, 4), 1):
        q[f"SD-R{k}"] = " OR ".join(f"{sd(n)} AND {sd(c)}" for n, c in grp)
    for name, query in q.items():
        assert sd_ops(query) <= 8, (name, sd_ops(query))
    assert k == 12
    return q


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = sys.argv[1]
    iq, sq = ieee_queries(), sd_queries()
    L = []
    P = L.append

    P("REQUÊTES MANUELLES -- recherche de vérification Vn, protocole v2 (§2b, §2c)")
    P(f"Générées par vn_requetes_manuelles.py v{VERSION}. Copier chaque requête telle quelle, sur une seule ligne.")
    P("Les quatre sources doivent être interrogées le même jour (§1). Pour chaque requête, remplir une ligne de journal_manuel.csv.")
    P("")
    P("=" * 100)
    P("IEEE XPLORE")
    P("=" * 100)
    P("Interface : Advanced Search > Command Search. Compte connecté. Affichage « Title, Citation & Abstract », 100 résultats par page.")
    P("Pour CHAQUE requête, tests compris : lancer la recherche, puis appliquer la facette Year 2015–2026, puis noter le nombre affiché.")
    P("")
    P("--- Tests ---")
    for k in ("I1", "I2", "I3"):
        P(f"{k}\n{iq[k]}\n")
    P("   I3 valide si max(I1, I2) <= I3 <= I1 + I2, et si chacun des 25 premiers résultats de I3 contient")
    P("   « deep learning » et au moins un des termes « secret sharing » ou « garbled » dans le résumé.")
    P("")
    P(f"I4\n{iq['I4']}\n")
    P(f"I4r (référence)\n{iq['I4r']}\n")
    P("   I4 valide si elle est acceptée sans message d'erreur et si I4 >= I4r.")
    P("")
    P("I5 = IE-1 (ci-dessous)")
    P("   I5 valide si IE-1 est acceptée sans message d'erreur (en particulier aucun refus pour nombre de termes).")
    P("")
    P("--- Requêtes définitives (si I3, I4 et I5 sont valides) ---")
    P("IE-1 : 18 termes neuronaux ET les termes cryptographiques 1 à 16 ; IE-2 : 18 termes neuronaux ET les termes 17 à 31.")
    P("")
    for k in ("IE-1", "IE-2"):
        P(f"{k}\n{iq[k]}\n")
    P("--- Si la longueur est refusée (I5 non valide) : IE-S1 à IE-S6 au lieu de IE-1 et IE-2 ---")
    P("Neuronaux 1-9 ou 10-18 ET cryptographiques 1-11, 12-21 ou 22-31 (au plus 20 termes par requête).")
    P("")
    for k in range(1, 7):
        P(f"IE-S{k}\n{iq[f'IE-S{k}']}\n")
    P("--- Repli si I3 n'est pas valide (écart à déclarer) : IE-R1 à IE-R9 au lieu de tout ce qui précède ---")
    P("Une requête par terme cryptographique du jeu réduit, 5 conjonctions chacune.")
    P("")
    for k in range(1, 10):
        P(f"IE-R{k}\n{iq[f'IE-R{k}']}\n")
    P("--- Récupération ---")
    P("Export > Search Results > CSV. Si la base plafonne l'export, découper par la facette Year : IE_Q1_2015.csv, IE_Q1_2016.csv, ...")
    P("Nom sans découpage : IE_Q1.csv pour IE-1, IE_Q2.csv, IE_QS1.csv, IE_QR1.csv, ...")
    P("Si l'export est impossible : enregistrer chaque page en « Page Web, un seul fichier (.mhtml) » : IE_Q1_p01.mhtml, IE_Q1_p02.mhtml, ...")
    P("Si I4 est refusée (joker non accepté dans une phrase) : s'arrêter et me prévenir, ce cas n'est pas prévu par le protocole.")
    P("")
    P("=" * 100)
    P("SCIENCEDIRECT")
    P("=" * 100)
    P("Interface : Advanced search, champ « Title, abstract or author-specified keywords », années 2015–2026.")
    P("Pas de parenthèses autour de toute la requête. Au plus 8 opérateurs booléens (vérifié par le script pour chaque requête).")
    P("")
    P("--- Tests ---")
    for k in ("S1", "S2", "S3"):
        P(f"{k}\n{sq[k]}\n")
    P("   S3 valide si max(S1, S2) <= S3 <= S1 + S2, et si chacun des 25 premiers résultats de S3 contient")
    P("   « deep learning » et au moins un des termes « secret sharing » ou « garbled » (titre, résumé ou mots-clés).")
    P("")
    P("S4 = SD-1 (ci-dessous, 8 opérateurs)")
    P("   S4 valide si SD-1 est acceptée sans message d'erreur.")
    P("")
    P(f"S5\n{sq['S5']}\n")
    P(f"S5r (référence)\n{sq['S5r']}\n")
    P("   S5 valide (pluriel automatique) si S5 >= S5r et si, parmi les 25 premiers résultats de S5, au moins un")
    P("   ne contient que la forme « language models ». Sinon, me prévenir : les termes au singulier ne suffiraient pas.")
    P("")
    P("--- Requêtes définitives (si S3, S4 et S5 sont valides) : SD-1 à SD-24 ---")
    P("13 termes neuronaux en 3 groupes (5, 5, 3) x 32 termes cryptographiques en 8 groupes de 4.")
    P("")
    for k in range(1, 25):
        P(f"SD-{k}\n{sq[f'SD-{k}']}\n")
    P("--- Repli si S3 n'est pas valide (écart à déclarer) : SD-R1 à SD-R12 au lieu de SD-1 à SD-24 ---")
    P("Les 45 conjonctions du jeu réduit (5 x 9), par 4 (7 opérateurs), sans parenthèses.")
    P("")
    for k in range(1, 13):
        P(f"SD-R{k}\n{sq[f'SD-R{k}']}\n")
    P("--- Récupération ---")
    P("À chaque page de 100 : tout sélectionner, puis Export > Export citation and abstract to RIS.")
    P("Noms : SD_Q01_p01.ris pour SD-1 page 1, SD_Q01_p02.ris, ..., SD_Q24_p01.ris ; repli : SD_QR01_p01.ris, ...")
    P("")
    P("=" * 100)
    P("Ranger les fichiers dans manuel/IEEE/ et manuel/ScienceDirect/ à côté de ce fichier, puis me prévenir.")

    path = os.path.join(out, "requetes_ieee_sciencedirect.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    jpath = os.path.join(out, "journal_manuel.csv")
    if not os.path.exists(jpath):
        ids = (["I1", "I2", "I3", "I4", "I4r", "I5 (IE-1)", "IE-1", "IE-2"]
               + [f"IE-S{k}" for k in range(1, 7)] + [f"IE-R{k}" for k in range(1, 10)]
               + ["S1", "S2", "S3", "S4 (SD-1)", "S5", "S5r"] + [f"SD-{k}" for k in range(1, 25)]
               + [f"SD-R{k}" for k in range(1, 13)])
        with open(jpath, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["identifiant", "date", "heure", "nombre_affiche", "requete_reaffichee", "fichiers", "remarques"])
            for i in ids:
                w.writerow([i, "", "", "", "", "", ""])
    os.makedirs(os.path.join(out, "manuel", "IEEE"), exist_ok=True)
    os.makedirs(os.path.join(out, "manuel", "ScienceDirect"), exist_ok=True)
    print(f"Écrit : {path}\n        {jpath}")
    print(f"IEEE : IE-1 {len(NEURAL) + 16} termes, IE-2 {len(NEURAL) + 15} termes, {len(iq['IE-1'])} et {len(iq['IE-2'])} caractères")
    print("ScienceDirect : opérateurs par requête SD-k :", [sd_ops(sq[f'SD-{k}']) for k in range(1, 25)])


if __name__ == "__main__":
    main()
