import json, csv, collections, openpyxl
from openpyxl.styles import Font, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
R = json.load(open('sd_rows.json')); dup = json.load(open('dup.json'))
dup = {k: v for k, v in dup.items() if k != 'S0020025520302553'}  # Duan et al. (Inf. Sci. 2020) ≠ Dong et al. (ePrint 2019/1334) : auteurs différents ; LSP = même auteur que arXiv 2410.17459 : doublon
req = collections.defaultdict(list); U = {}
for r in R:
    U.setdefault(r['pii'], r); q = r['fichier'].split('_')[0]
    if q not in req[r['pii']]: req[r['pii']].append(q)
ab = {}
import re
for f in __import__('glob').glob('final/*.ris'):
    cur = None; tag = None
    for line in open(f, encoding='utf-8-sig'):
        m = re.match(r'^([A-Z][A-Z0-9])  - ?(.*)$', line.rstrip('\n'))
        if m:
            tag, val = m.groups()
            if tag == 'TY': cur = {}
            elif tag == 'ER': ab.setdefault(re.search(r'/pii/(\w+)', cur.get('UR', '')).group(1), cur.get('AB', '').strip()); cur = None
            elif cur is not None: cur[tag] = (cur.get(tag, '') + ' ' + val) if tag in ('AB',) else cur.get(tag, val)
        elif cur is not None and tag == 'AB': cur['AB'] += ' ' + line.strip()
import unicodedata
def nz(x): return " ".join(re.sub(r"[^a-z0-9]", " ", unicodedata.normalize("NFKC", x or "").lower()).split())
reg = [r for r in csv.DictReader(open('/home/claude/rerun/work/vn_20261129_0016/etape2/registre.csv', encoding='utf-8-sig'), delimiter=';') if r['etat'] == 'à trier']
rd = {r['doi'].lower(): r for r in reg if r['doi']}; rt = {nz(r['titre']): r for r in reg}
dup2 = {}
for k, u in U.items():
    if u['fenetre'] == 'non':
        m = rd.get(u['doi']) or rt.get(nz(u['titre']))
        if m: dup2[k] = (m['source'], m['identifiant'], 'DOI' if u['doi'] in rd else 'titre')
print('doublons parmi les hors-fenêtre :', len(dup2))
rows = []
for k, u in U.items():
    if u['vn'] == 'non': etat, raison = 'exclue', 'requête Vn non satisfaite (contrôle exact sur titre, résumé, mots-clés)'
    elif u['fenetre'] == 'non' and k in dup2: etat, raison = 'doublon', f"doublon de {dup2[k][0]} {dup2[k][1]} ({dup2[k][2]}) ; date du numéro {u['date']}"
    elif u['fenetre'] == 'non': etat, raison = 'date à vérifier', f"date du numéro {u['date']} > 2026-08-31 : date de mise en ligne à relever (§3.2 du protocole)"
    elif k in dup: etat, raison = 'doublon', f"doublon de {dup[k][0]} {dup[k][1]} ({dup[k][2]})"
    else: etat, raison = 'à trier', ''
    rows.append(dict(source='ScienceDirect', identifiant=k, doi=u['doi'], titre=u['titre'], revue=u['revue'], annee=u['annee'],
                     date_numero=u['date'], requetes='|'.join(sorted(req[k], key=lambda s: int(s[3:]))), fenetre=u['fenetre'],
                     termes_neuronaux=u['termes_neuronaux'], termes_cryptographiques=u['termes_crypto'], requete_Vn=u['vn'],
                     etat=etat, raison=raison, lien=u['lien']))
rows.sort(key=lambda r: (r['date_numero'], r['identifiant']))
with open('registre_sd.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter=';'); w.writeheader(); w.writerows(rows)
print(collections.Counter(r['etat'] for r in rows))
# classeur de tri
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Tri'
H = ['identifiant', 'source', 'titre', 'résumé', 'année', 'lien', 'décision', 'code', 'commentaire']
ws.append(H)
T = [r for r in rows if r['etat'] == 'à trier']
for r in T: ws.append([r['identifiant'], 'ScienceDirect', r['titre'], ab.get(r['identifiant'], ''), r['annee'], r['lien'], None, None, None])
F = Font(name='Arial', size=10); B = Font(name='Arial', size=10, bold=True)
for row in ws.iter_rows():
    for c in row: c.font = F; c.alignment = Alignment(vertical='top', wrap_text=c.column in (3, 4))
for c in ws[1]: c.font = B
for col, wd in zip('ABCDEFGHI', [20, 13, 50, 100, 7, 34, 10, 8, 30]): ws.column_dimensions[col].width = wd
n = len(T) + 1
d1 = DataValidation(type='list', formula1='"0,1"', allow_blank=True); d1.add(f'G2:G{n}')
d2 = DataValidation(type='list', formula1='"E1,E2,E3,E4"', allow_blank=True); d2.add(f'H2:H{n}')
ws.add_data_validation(d1); ws.add_data_validation(d2); ws.freeze_panes = 'A2'
w2 = wb.create_sheet('Doublons retirés')
w2.append(['identifiant ScienceDirect', 'titre ScienceDirect', 'lien ScienceDirect', 'doublon de', 'identifiant', 'critère'])
for r in rows:
    if r['etat'] == 'doublon':
        s = dup.get(r['identifiant']) or dup2[r['identifiant']]; w2.append([r['identifiant'], r['titre'], r['lien'], s[0], s[1], s[2]])
for row in w2.iter_rows():
    for c in row: c.font = F
for c in w2[1]: c.font = B
for col, wd in zip('ABCDEF', [20, 60, 34, 10, 14, 10]): w2.column_dimensions[col].width = wd
w2.freeze_panes = 'A2'
w4 = wb.create_sheet('Dates à vérifier', 1)
w4.append(['identifiant', 'source', 'titre', 'résumé', 'date du numéro', 'lien', 'en ligne le (jj/mm/aaaa)', 'décision', 'code', 'commentaire'])
D = [r for r in rows if r['etat'] == 'date à vérifier']
for r in D: w4.append([r['identifiant'], 'ScienceDirect', r['titre'], ab.get(r['identifiant'], ''), r['date_numero'], r['lien'], None, None, None, None])
for row in w4.iter_rows():
    for c in row: c.font = F; c.alignment = Alignment(vertical='top', wrap_text=c.column in (3, 4))
for c in w4[1]: c.font = B
for col, wd in zip('ABCDEFGHIJ', [20, 13, 50, 80, 12, 34, 14, 10, 8, 30]): w4.column_dimensions[col].width = wd
m = len(D) + 1
d3 = DataValidation(type='list', formula1='"0,1"', allow_blank=True); d3.add(f'H2:H{m}')
d4 = DataValidation(type='list', formula1='"E1,E2,E3,E4"', allow_blank=True); d4.add(f'I2:I{m}')
w4.add_data_validation(d3); w4.add_data_validation(d4); w4.freeze_panes = 'A2'
for i in range(2, m + 1): w4.cell(i, 7).number_format = 'DD/MM/YYYY'
w3 = wb.create_sheet('Consignes'); w3.column_dimensions['A'].width = 110
for line in ["Tri de la recherche de vérification Vn, volet ScienceDirect (exports du 29/11/2026). Évaluateur : l'auteur seul.", None,
             "Onglet « Tri »", "  - Mêmes règles que tri_vn.xlsx : lire le titre et le résumé, appliquer les critères de la §2.3.",
             "  - Colonne « décision » : 1 = pertinent, 0 = non pertinent.", "  - Colonne « code » (facultative, pour les 0) :",
             "       E1 non neuronal", "       E2 survey", "       E3 pas de protection cryptographique du calcul", "       E4 cryptographie hors sujet",
             "  - Tri inclusif : en cas de doute, 1.", "  - Colonne « commentaire » : libre.", "  - Le statut « déjà dans le corpus » n'est volontairement pas affiché.", None,
             "Onglet « Dates à vérifier »",
             "  - Notices qui satisfont Vn mais dont la date du numéro (champ DA de l'export) est postérieure au 31/08/2026.",
             "  - Le protocole (§3.2) retient la date de mise en ligne : ouvrir le lien et relever « Available online » dans « Article info ».",
             "  - Si cette date est au plus tard le 31/08/2026 : trier la notice (décision, code) comme dans l'onglet « Tri ».",
             "  - Sinon : laisser « décision » vide ; la notice sera comptée hors fenêtre.", None,
             "Onglet « Doublons retirés » (information, rien à remplir)",
             "  - Notices ScienceDirect déjà présentes dans tri_vn.xlsx (même DOI ou même titre normalisé) : elles ne sont pas à trier une seconde fois.", None,
             "Ne pas modifier les autres colonnes, ni l'ordre ou le nombre des lignes."]:
    w3.append([line]); w3.cell(w3.max_row, 1).font = F
w3['A1'].font = B
wb.save('tri_sd.xlsx'); print('lignes à trier', len(T), '| sans résumé', sum(1 for r in T if not ab.get(r['identifiant'])))
