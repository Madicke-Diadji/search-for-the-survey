#!/usr/bin/env python3
"""
Classement par pertinence (sans IA) des notices retenues par le filtre déterministe.

Signaux (aucun modèle de langage) :
  1. ressemblance lexicale TF-IDF (titre + résumé) avec les frameworks du corpus :
     moyenne des 5 plus fortes similarités cosinus ;
  2. liens de citation avec le corpus (couplage Crossref / OpenCitations) ;
  3. annonce d'amélioration : le résumé nomme un framework connu ET annonce un gain.
Fusion : somme des rangs réciproques 1/(60 + rang) des signaux 1 et 2 (Reciprocal Rank
Fusion, Cormack et al. 2009), + 1/61 si le signal 3 est présent.
Règle de sauvegarde : retenu quel que soit son rang si liens >= 2 ET signal 3.
Coupure : N premières notices, N fixé AVANT de regarder le résultat (défaut 200).
Validation : chaque framework du corpus est classé sans se comparer à lui-même
(TF-IDF) et avec ses liens calculés en le laissant de côté (validation_corpus.csv).

Entrées : notices_qv.csv, couplage_candidats.csv, validation_corpus.csv, filtre_sans_ia.py
Sorties : classement_fusion.csv, fusion_resume.txt
Usage   : python3 fusion.py [N]
Dépendances : numpy, scikit-learn.
"""
import csv, re, sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import filtre_sans_ia as F

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
K_TFIDF, RRF_C = 5, 60

import os
_src = list(csv.DictReader(open('notices_qv.csv', encoding='utf-8')))
if os.path.exists('notices_dblp.csv'):      # notices DBLP dont Crossref fournit le résumé (resumes_dblp.py)
    _dblp = [r for r in csv.DictReader(open('notices_dblp.csv', encoding='utf-8')) if r['resume']]
    print(f'Notices DBLP avec résumé ajoutées : {len(_dblp)}')
    _src += _dblp
rows = [r for r in _src if F.decide(r['titre'], r['resume'])[0] in ('F', 'S')]
iscorp = np.array([bool(r['cadre_du_corpus']) for r in rows])

# 1. TF-IDF
vec = TfidfVectorizer(stop_words='english', ngram_range=(1, 2), min_df=2, sublinear_tf=True)
X = vec.fit_transform([r['titre'] + '. ' + r['resume'] for r in rows])
cidx = np.where(iscorp)[0]
S = (X @ X[cidx].T).toarray()
for j, i in enumerate(cidx):
    S[i, j] = 0.0                                   # un framework ne se compare pas à lui-même
tf = np.sort(S, axis=1)[:, -K_TFIDF:].mean(axis=1)
noms = [rows[i]['cadre_du_corpus'] for i in cidx]
proches = ['; '.join(noms[j] for j in np.argsort(-S[i])[:3]) for i in range(len(rows))]

# 2. liens de citation
cand = {(x['source'], x['identifiant']): x for x in csv.DictReader(open('couplage_candidats.csv', encoding='utf-8'))}
val = {x['cadre']: x for x in csv.DictReader(open('validation_corpus.csv', encoding='utf-8'))}
def liens(r):
    if r['cadre_du_corpus']:
        v = val.get(r['cadre_du_corpus'], {})
        return int(v.get('liens') or 0), (v.get('cite') or '') + ('; ' if v.get('cite') and v.get('cite_par') else '') + (v.get('cite_par') or '')
    c = cand.get((r['source'], r['identifiant']), {})
    return int(c.get('n_liens') or 0), '; '.join(x for x in (c.get('cite_corpus'), c.get('cite_par_corpus')) if x)
L = np.array([liens(r)[0] for r in rows], dtype=float)

# 3. annonce d'amélioration sur un framework connu nommé dans le résumé
known = sorted({x['cadre'].replace(' (HE)', '') for x in val.values() if ' et al' not in x['cadre']} |
               {'Cheetah', 'CryptGPU', 'NEXUS', 'Orca', 'Piranha', 'SiRNN', 'LLAMA', 'XONN', 'DeepSecure',
                'Trident', 'SWIFT', 'QUOTIENT', 'PUMA', 'BumbleBee', 'CrypTFlow2', 'Iron'})
pat = re.compile(r'(?<![A-Za-z0-9])(' + '|'.join(re.escape(n) for n in known) + r')(?![A-Za-z0-9])')
imp = re.compile(r'outperform|speed ?up|\d+(\.\d+)?\s*(x|×|times)\b|faster than|reduc\w* (the )?(latency|communication|runtime|overhead)'
                 r'|lower (latency|communication)|improv\w* (the )?(latency|throughput|efficiency|accuracy)', re.I)
amel = []
for r in rows:
    m = sorted(set(pat.findall(r['resume'])))
    amel.append(', '.join(m) if m and imp.search(r['resume']) else '')
import os
if os.path.exists('ameliorations.csv'):      # signal 3 enrichi : résumé + conclusion (ameliorations.py)
    am = {(x['source'], x['identifiant']): x for x in csv.DictReader(open('ameliorations.csv', encoding='utf-8'))}
    amel = [(am.get((r['source'], r['identifiant']), {}).get('battus_resume', '') + ' ' +
             am.get((r['source'], r['identifiant']), {}).get('battus_conclusion', '')).strip() for r in rows]
    print('Signal 3 lu dans ameliorations.csv (résumé + conclusion)')
B = np.array([bool(a) for a in amel])
BONUS = 0.0   # v3 : plus de bonus dans le score (il favorisait les travaux récents au détriment de la pertinence) ;
              # les améliorations annoncées forment une liste séparée, réunie au top N

def rangs(v):
    o = np.argsort(-v, kind='stable'); rk = np.empty(len(v)); rk[o] = np.arange(len(v)); return rk
score = 1 / (RRF_C + rangs(tf)) + 1 / (RRF_C + rangs(L)) + BONUS * B / (RRF_C + 1)
rk = rangs(score)
sauvegarde = B   # v3 : toute notice qui annonce un gain sur un framework du corpus ou du top N est ajoutée
retenu = (rk < N) | sauvegarde

out = []
for i in np.argsort(rk):
    r = rows[i]
    out.append({'rang': int(rk[i]) + 1, 'score_fusion': f'{score[i]:.5f}', 'tfidf': f'{tf[i]:.4f}',
                'liens': int(L[i]), 'source': r['source'], 'identifiant': r['identifiant'], 'annee': r['annee'],
                'titre': r['titre'], 'frameworks_proches': proches[i], 'liens_avec': liens(r)[1],
                'ameliore': amel[i], 'sauvegarde': 'oui' if sauvegarde[i] else '',
                'retenu': 'oui' if retenu[i] else '', 'cadre_du_corpus': r['cadre_du_corpus']})
with open('classement_fusion.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)

lig = [f'Notices classées : {len(rows)} (dont {iscorp.sum()} frameworks du corpus) ; N = {N}']
for n in (100, 150, 200, 250, 300):
    t = rk < n
    lig.append(f'Top {n} : {int((t & iscorp).sum())}/{int(iscorp.sum())} frameworks du corpus ; '
               f'{int((t & ~iscorp).sum())} nouveaux')
lig.append(f'Liste « amélioration annoncée » (résumé ou conclusion) : {int(sauvegarde.sum())} notices, '
           f'dont {int((sauvegarde & ~(rk < N)).sum())} hors du top {N}')
lig.append(f'Retenus (top {N} + sauvegarde) : {int(retenu.sum())} ; frameworks du corpus {int((retenu & iscorp).sum())}/{int(iscorp.sum())} '
           f'; nouveaux candidats {int((retenu & ~iscorp).sum())}')
open('fusion_resume.txt', 'w', encoding='utf-8').write('\n'.join(lig) + '\n')
print('\n'.join(lig))
