"""Add the screening status of the 260 candidates (manuscript, Section 2.6.2).

Run from the repository root:
    python make_statut.py candidats_260.csv "fusion + amelioration V2/classement_fusion.csv" candidats_260_statut.csv

Columns added to candidats_260.csv:
  score_fusion, tfidf     ranking scores (empty for the 48 DBLP records without an abstract, which are not ranked)
  preliminary_stage       what happened at the rapid reading of titles and abstracts
  full_text_assessment    assessed / not assessed
  decision                included / grouped with a corpus framework / neither included nor excluded
  rationale               reason, as stated in Section 2.6.2
"""
import csv, sys, hashlib

src, ranking, dst = sys.argv[1], sys.argv[2], sys.argv[3]
rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))
assert len(rows) == 260, len(rows)
scores = {(r['source'], r['identifiant']): r for r in csv.DictReader(open(ranking, encoding='utf-8-sig'))}

GAP = "Selected after a rapid reading of titles and abstracts; assessed on full text and added (criteria of Section 2.3). Fills a corpus gap: "
selected = {
    ('IEEE Xplore', '11354949'): GAP + "BERT-base inference entirely under FHE, whereas the two HE-based Transformer frameworks of the corpus modify the model (Power-Softmax) or delegate ReLU to the client (THE-X)",
    ('IEEE Xplore', '10945083'): GAP + "extends the combination of HE with a TEE, covered in the corpus only for CNNs and linear models (HT2ML, CHEX-MIX), to Transformer inference",
    ('IEEE Xplore', '10089847'): GAP + "non-interactive inference of deep CNNs under CKKS with bootstrapping and a high-precision approximation of ReLU, a setting represented only by NeuJeans and AutoFHE",
    ('arXiv', '1905.10214'): GAP + "FE was the least represented paradigm",
}
REV = "Pointed out by a reviewer after the third review round; assessed on full text and added (criteria of Section 2.3): "
reviewer = {
    ('arXiv', '2509.22857'): REV + "ResNet-32 under leveled CKKS without bootstrapping; first posted on arXiv on 26 September 2025",
    ('DBLP', 'journals/fi/NguyenDSCT23'): REV + "client-aided design in which the client only sees masked values",
}
assoc = {
    ('arXiv', '1908.04172'): "Extension of the nGraph-HE framework by the same authors; associated with nGraph-HE under the unit of analysis of Section 2.5. The framework keeps the non-interactive classification of nGraph-HE; the client-aided configuration of nGraph-HE2 is noted in Tables 6 and 7",
}
OTHER = "Not examined in detail; the rapid reading of titles and abstracts was not logged, so no preliminary decision is recorded. Not an eligibility exclusion"

out = []
for r in rows:
    k = (r['source'], r['identifier'])
    s = scores.get(k)
    if s is not None:
        assert s['rang'] == r['rank'], k
    if k in selected:
        st = ('selected', 'assessed', 'included', selected[k])
    elif k in reviewer:
        st = ('pointed out by a reviewer', 'assessed', 'included', reviewer[k])
    elif k in assoc:
        st = ('associated with a corpus framework', 'not assessed', 'grouped with nGraph-HE', assoc[k])
    else:
        st = ('not examined in detail', 'not assessed', 'neither included nor excluded', OTHER)
    out.append({**r,
                'score_fusion': s['score_fusion'] if s else '',
                'tfidf': s['tfidf'] if s else '',
                'preliminary_stage': st[0], 'full_text_assessment': st[1],
                'decision': st[2], 'rationale': st[3]})

assert sum(o['decision'] == 'included' for o in out) == 6
assert sum(o['decision'].startswith('grouped') for o in out) == 1
assert sum(o['decision'] == 'neither included nor excluded' for o in out) == 253
assert sum(o['score_fusion'] != '' for o in out) == 212

with open(dst, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)
print('rows', len(out), '| included 6 | grouped 1 | not assessed 253 | sha256',
      hashlib.sha256(open(dst, 'rb').read()).hexdigest())
