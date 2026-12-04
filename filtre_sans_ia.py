#!/usr/bin/env python3
"""
Filtre déterministe (sans IA) des notices de la recherche de vérification QV.

Entrée  : notices_qv.csv (source, identifiant, annee, titre, resume, cadre_du_corpus)
Sorties : filtre_decisions.csv  (une ligne par notice, avec le code et la règle appliquée)
          filtre_resume.txt     (comptes par code, sensibilité sur les cadres du corpus)

Les règles traduisent les critères d'éligibilité du §2.3. Elles s'appliquent dans
l'ordre ; la première règle qui s'applique donne le code :

  E0-survey      titre de synthèse (survey, review, SoK, overview, ...)
  E0-FL          apprentissage fédéré (« federated » dans le titre, ou >= 2 fois dans le résumé)
  E0-nocrypto    aucun terme du bloc cryptographique de QV (+ Paillier, FSS, MPC, SMPC, 4PC)
  E0-nonneural   aucun terme neuronal, et soit un modèle non neuronal nommé, soit pas de
                 « machine learning » (règle inclusive : le ML sans modèle nommé est gardé)
  E1-noproposal  le résumé ne propose rien (pas de « we propose/present/design/... ») et
                 le titre ne nomme pas de système (« Nom : ... »)
  E2-noevaluation aucun marqueur d'évaluation dans le résumé
  F              framework probable (retenu)
  S              étude d'appui probable (retenu) : attaque, accélérateur, matériel, ...

Les listes de termes sont fixées ci-dessous et publiées avec le script.
La colonne cadre_du_corpus ne sert qu'au calcul de la sensibilité, jamais aux décisions.
Bibliothèque standard de Python 3.8+ uniquement.
"""
import csv, re, sys, unicodedata
from collections import Counter

NN = ['neural network', 'neural networks', 'deep learning', 'dnn', 'dnns', 'cnn', 'cnns',
      'convolutional', 'transformer', 'transformers', 'vit', 'vits', 'llm', 'llms',
      'language model', 'language models', 'gan', 'gans', 'generative adversarial', 'kan',
      'kans', 'kolmogorov arnold', 'resnet', 'lstm', 'rnn', 'rnns', 'mlp', 'perceptron',
      'bert', 'gpt', 'attention', 'deep neural', 'binarized', 'quantized network']
NONNEU = ['logistic regression', 'linear regression', 'decision tree', 'decision trees',
          'random forest', 'svm', 'support vector', 'naive bayes', 'k means', 'kmeans',
          'xgboost', 'gbdt', 'gradient boosting', 'k nearest', 'knn', 'ridge regression',
          'pca', 'clustering']
CRYPTO = ['homomorphic', 'homomorphically', 'fhe', 'ckks', 'bfv', 'bgv', 'tfhe', 'paillier',
          'multi party computation', 'multiparty computation', 'secure computation',
          'two party', 'three party', '2 party', '3 party', '2pc', '3pc', '4pc',
          'secret sharing', 'secret shared', 'secret shares', 'garbled', 'garbling',
          'oblivious transfer', 'functional encryption', 'inner product encryption',
          'function secret sharing', 'fss', 'mpc', 'smpc', 'secure inference',
          'private inference', 'oblivious inference', 'encrypted inference',
          'cryptographic inference', 'secure prediction', 'secure predictions',
          'private prediction', 'private predictions', 'encrypted data']
SURV = ['survey', 'review', 'systematization', 'sok', 'overview', 'tutorial',
        'state of the art', 'literature']
PROP = ['we propose', 'we present', 'we design', 'we introduce', 'we develop', 'we build',
        'we implement', 'this paper proposes', 'this paper presents', 'this work proposes',
        'this work presents', 'is proposed', 'are proposed', 'we construct', 'we devise']
EVAL = ['experiment', 'experiments', 'experimental', 'evaluate', 'evaluation', 'evaluated',
        'benchmark', 'benchmarks', 'achieves', 'achieve', 'outperforms', 'speedup', 'faster',
        'accuracy', 'latency', 'mnist', 'cifar', 'imagenet', 'reduces', 'improves', 'times']
SUPP = ['attack', 'attacks', 'side channel', 'accelerator', 'fpga', 'asic', 'hardware',
        'leakage analysis', 'cryptanalysis']
NOM_SYSTEME = re.compile(r'^\s*[A-Za-z0-9\-\+]{2,25}\s*:')

def norm(s):
    s = unicodedata.normalize('NFKC', s or '').lower()
    return ' ' + re.sub(r'[^a-z0-9+]+', ' ', s) + ' '

def trouve(texte, termes):
    return [x for x in termes if (' ' + x + ' ') in texte]

def decide(titre, resume):
    t, a = norm(titre), norm(resume)
    ta = t + a
    if trouve(t, SURV):
        return 'E0-survey', 'titre : ' + ', '.join(trouve(t, SURV))
    if ' federated ' in t or a.count(' federated ') >= 2:
        return 'E0-FL', 'federated'
    if not trouve(ta, CRYPTO):
        return 'E0-nocrypto', 'aucun terme cryptographique'
    if not trouve(ta, NN):
        nn = trouve(ta, NONNEU)
        if nn:
            return 'E0-nonneural', 'modèle non neuronal : ' + ', '.join(nn)
        if ' machine learning ' not in ta:
            return 'E0-nonneural', 'aucun terme neuronal ni « machine learning »'
    p = trouve(a, PROP)
    if not (p or NOM_SYSTEME.match(titre or '')):
        return 'E1-noproposal', 'ni proposition dans le résumé ni nom de système dans le titre'
    e = trouve(a, EVAL)
    if not e:
        return 'E2-noevaluation', 'aucun marqueur d’évaluation'
    s = trouve(ta, SUPP)
    if s:
        return 'S', 'étude d’appui probable : ' + ', '.join(s)
    return 'F', 'proposition : ' + (', '.join(p) if p else 'nom de système') + ' ; évaluation : ' + ', '.join(e[:3])

def main(entree='notices_qv.csv'):
    with open(entree, encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for r in rows:
        code, regle = decide(r['titre'], r['resume'])
        out.append({'source': r['source'], 'identifiant': r['identifiant'], 'annee': r['annee'],
                    'titre': r['titre'], 'code': code, 'retenu': 'oui' if code in ('F', 'S') else 'non',
                    'regle': regle, 'cadre_du_corpus': r.get('cadre_du_corpus', '')})
    with open('filtre_decisions.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    cnt = Counter(o['code'] for o in out)
    corp = [o for o in out if o['cadre_du_corpus']]
    gard = [o for o in corp if o['retenu'] == 'oui']
    lignes = [f'Notices : {len(out)}',
              'Comptes par code : ' + ', '.join(f'{k} {v}' for k, v in sorted(cnt.items())),
              f"Retenues (F + S) : {cnt['F'] + cnt['S']}",
              f'Cadres du corpus présents : {len(corp)} ; retenus : {len(gard)} '
              f'({100 * len(gard) / max(len(corp), 1):.1f} %)']
    lignes += [f"  perdu : {o['cadre_du_corpus']} ({o['code']} ; {o['regle']})" for o in corp if o['retenu'] == 'non']
    with open('filtre_resume.txt', 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lignes) + '\n')
    print('\n'.join(lignes))

if __name__ == '__main__':
    main(*sys.argv[1:])
