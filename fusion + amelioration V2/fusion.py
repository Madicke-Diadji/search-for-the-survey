#!/usr/bin/env python3
"""
Relevance ranking for records retained by deterministic screening.

Signals
  1. TF-IDF similarity of titles and abstracts to corpus frameworks.
     Use the mean of the five highest cosine similarities.
  2. Citation links to the corpus, from Crossref and OpenCitations.
  3. Claimed improvements over a known framework, using the abstract or the
     abstract and conclusion when ameliorations.csv is available.

Reciprocal Rank Fusion (Cormack et al. 2009) sums 1/(60 + rank) for signals
1 and 2. The current version keeps the top N records plus records that
satisfy signal 3 at any rank. Set N before inspecting the ranking. The
default is 200.
For validation, exclude each corpus framework from its own TF-IDF comparison
and calculate its citation links using leave-one-out data in validation_corpus.csv.

Inputs    notices_qv.csv, couplage_candidats.csv, validation_corpus.csv, filtre_sans_ia.py
Outputs   classement_fusion.csv, fusion_resume.txt
Usage     python3 fusion.py [N]
Requires  NumPy and scikit-learn
"""
import csv, re, sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import filtre_sans_ia as F

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
K_TFIDF, RRF_C = 5, 60

import os
_src = list(csv.DictReader(open('notices_qv.csv', encoding='utf-8')))
if os.path.exists('notices_dblp.csv'):      # DBLP records with abstracts from Crossref (resumes_dblp.py)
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
    S[i, j] = 0.0                                   # Exclude each framework from comparison with itself
tf = np.sort(S, axis=1)[:, -K_TFIDF:].mean(axis=1)
noms = [rows[i]['cadre_du_corpus'] for i in cidx]
proches = ['; '.join(noms[j] for j in np.argsort(-S[i])[:3]) for i in range(len(rows))]

# 2. Citation links
cand = {(x['source'], x['identifiant']): x for x in csv.DictReader(open('couplage_candidats.csv', encoding='utf-8'))}
val = {x['cadre']: x for x in csv.DictReader(open('validation_corpus.csv', encoding='utf-8'))}
def liens(r):
    if r['cadre_du_corpus']:
        v = val.get(r['cadre_du_corpus'], {})
        return int(v.get('liens') or 0), (v.get('cite') or '') + ('; ' if v.get('cite') and v.get('cite_par') else '') + (v.get('cite_par') or '')
    c = cand.get((r['source'], r['identifiant']), {})
    return int(c.get('n_liens') or 0), '; '.join(x for x in (c.get('cite_corpus'), c.get('cite_par_corpus')) if x)
L = np.array([liens(r)[0] for r in rows], dtype=float)

# 3. Claimed improvement over a known framework named in the abstract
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
if os.path.exists('ameliorations.csv'):      # Signal 3 from the abstract and conclusion (ameliorations.py)
    am = {(x['source'], x['identifiant']): x for x in csv.DictReader(open('ameliorations.csv', encoding='utf-8'))}
    amel = [(am.get((r['source'], r['identifiant']), {}).get('battus_resume', '') + ' ' +
             am.get((r['source'], r['identifiant']), {}).get('battus_conclusion', '')).strip() for r in rows]
    print('Signal 3 lu dans ameliorations.csv (résumé + conclusion)')
B = np.array([bool(a) for a in amel])
BONUS = 0.0   # v3: The score omits the bonus, which favored recent work over relevance.
              # The inclusion rule combines the claims list with the top N.

def rangs(v):
    o = np.argsort(-v, kind='stable'); rk = np.empty(len(v)); rk[o] = np.arange(len(v)); return rk
score = 1 / (RRF_C + rangs(tf)) + 1 / (RRF_C + rangs(L)) + BONUS * B / (RRF_C + 1)
rk = rangs(score)
sauvegarde = B   # v3: Include any record that claims a gain over a corpus or top-N framework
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
