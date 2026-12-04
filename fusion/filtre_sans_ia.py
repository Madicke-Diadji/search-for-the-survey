#!/usr/bin/env python3
"""
Deterministic screening of records from the QV verification search.

Input    notices_qv.csv (source, identifiant, annee, titre, resume, cadre_du_corpus)
Outputs  filtre_decisions.csv (one row per record, with its decision code and rule)
         filtre_resume.txt (counts by code and sensitivity on corpus frameworks)

The rules implement the eligibility criteria in Section 2.3. The first
matching rule determines the code.

  E0-survey      Title indicates a review (survey, review, SoK, overview, etc.)
  E0-FL          Federated learning ("federated" in the title or at least twice in the abstract)
  E0-nocrypto    No term from the QV cryptography block, including Paillier, FSS, MPC, SMPC, and 4PC
  E0-nonneural   No neural term and either a named non-neural model or no mention of
                 "machine learning". The inclusive rule keeps ML with no named model.
  E1-noproposal  The abstract lacks a proposal ("we propose/present/design/...") and
                 the title names no system ("Name: ...").
  E2-noevaluation  The abstract contains no evaluation marker.
  F              Likely framework (retained)
  S              Likely supporting study (retained), such as an attack,
                 accelerator, or hardware study

The script defines the fixed term lists below. The cadre_du_corpus column is
used only to calculate sensitivity. Requires Python 3.8+ and the standard library.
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
