import openpyxl, json, re, unicodedata
from datetime import datetime

import os, sys
# uso: python3 extract.py Selecao_termos_e_arvore.xlsx Terminologia_Resolucoes_Conarq_Diagnostico.xlsx
if len(sys.argv) != 3:
    sys.exit('uso: python3 extract.py <planilha de seleção e árvore> <planilha de diagnóstico>')
F1, F2 = sys.argv[1], sys.argv[2]

def s(v):
    if v is None: return ''
    if isinstance(v, datetime): return v.isoformat()
    if isinstance(v, float) and v == int(v): return str(int(v))
    t = str(v).replace('\r\n','\n').strip()
    if t in ("'", '"'): return ''
    return t

def num(v):
    if v is None or v == '': return None
    try: return float(v)
    except (TypeError, ValueError): return None

# As colunas são lidas pela posição. Antes de ler, confere que o cabeçalho de cada aba é o esperado:
# se alguém inserir, apagar ou trocar uma coluna, a extração para em vez de deslocar os campos sem aviso.
def _sem_acento(t):
    return unicodedata.normalize('NFD', str(t or '')).encode('ascii', 'ignore').decode().lower()
def confere_cab(aba, cab, esperado):
    erros = ['coluna %d: esperava "%s", veio "%s"' % (i + 1, e, cab[i] if i < len(cab) else '')
             for i, e in enumerate(esperado) if e not in _sem_acento(cab[i] if i < len(cab) else '')]
    if erros:
        sys.exit('A aba "%s" não tem as colunas esperadas; confira se alguma coluna foi incluída, retirada ou trocada:\n  ' % aba
                 + '\n  '.join(erros))

out = {}

# ---------- FILE 1 ----------
wb1 = openpyxl.load_workbook(F1)  # keep formats for code repair
# a aba das definições chama-se "Propostas de definição" (nas planilhas anteriores, "Plan1")
NOVA = 'Propostas de definição' in wb1.sheetnames
p1 = wb1['Propostas de definição' if NOVA else 'Plan1']
out['planilha_limpa'] = NOVA          # na planilha nova, a coluna Nota de escopo traz só a nota final e a árvore já está na numeração atual
hdr = [s(c) for c in next(p1.iter_rows(min_row=1, max_row=1, values_only=True))]
confere_cab(p1.title, hdr, ['termo', 'propost', 'defini', 'fonte', 'classifica', 'outras', 'escopo', 'gramat', 'linguas', 'anal'])
keys = ['termo','proposta','definicoes','fonte','classificacao','outras','escopo','gramatica','linguas','analise']
verbetes = []
for row in p1.iter_rows(min_row=2, values_only=True):
    if not s(row[0]): continue
    d = {k: s(row[i]) for i, k in enumerate(keys)}
    verbetes.append(d)
out['verbetes'] = verbetes

# tree v0.2 with code repair
def repair(cell):
    v = cell.value
    if isinstance(v, datetime):
        fmt = (cell.number_format or '').lower()
        code = f"{v.day}.{v.month}"
        if 'y' in fmt:
            yy = v.year % 100 if v.year < 2000 or v.year >= 2000 else v.year
            code += f".{v.year - 2000}"
        return code
    return s(v)

# a aba da árvore é achada pelo nome, sem depender de espaços; se houver mais de uma versão, vale a mais recente
def aba_da_arvore(wb):
    cand = [n for n in wb.sheetnames if 'rvore de dom' in n.lower()]
    if not cand: sys.exit('Não achei a aba da árvore de domínio na planilha de seleção.')
    def versao(n):
        m = re.search(r'(\d+)[.,](\d+)', n)
        return (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    return wb[max(cand, key=versao)]
tw = aba_da_arvore(wb1)
confere_cab(tw.title, [s(tw.cell(4, j).value) for j in range(1, 5)], ['codigo', 'termo', 'ramo', 'classifica'])
tree = []
for i in range(5, tw.max_row + 1):
    code = repair(tw.cell(i, 1))
    termo = s(tw.cell(i, 2).value)
    if not termo: continue
    tree.append({
        'codigo': code,
        'termo': termo.strip(),
        'ramo': s(tw.cell(i, 3).value),
        'classificacao': s(tw.cell(i, 4).value),
        'obs': s(tw.cell(i, 5).value),
        'relacao': s(tw.cell(i, 7).value) if 'rela' in s(tw.cell(4, 7).value).lower() else '',   # genérica ou partitiva
    })
out['arvore'] = tree

# As abas "Equilíbrio dos ramos", "Linhas retiradas" e "Leia-me" são material de trabalho: não são lidas.

# ---------- FILE 2 ----------
wb2 = openpyxl.load_workbook(F2, data_only=True)

rs = wb2['Resoluções']
confere_cab('Resoluções', [s(c) for c in next(rs.iter_rows(max_row=1, values_only=True))],
            ['ordem', 'numero', 'ementa', 'status', 'anexo', 'terminologia', 'terminologia', 'ocorr', 'onde', 'obs'])
resolucoes = []
for row in rs.iter_rows(min_row=2, values_only=True):
    if not s(row[1]): continue
    numero = s(row[1])
    m = re.search(r'nº\s*(\d+)', numero)
    resolucoes.append({
        'n': m.group(1) if m else s(row[0]),
        'titulo': numero,
        'ementa': s(row[2]), 'status': s(row[3]), 'anexo': s(row[4]),
        'term_origem': s(row[5]), 'term_verif': s(row[6]),
        'ocorrencias': int(num(row[7]) or 0),
        'onde': s(row[8]), 'obs': s(row[9]),
    })
out['resolucoes'] = resolucoes

comp_ws = wb2['Compilação']
ch = [s(c) for c in next(comp_ws.iter_rows(min_row=1, max_row=1, values_only=True))]
confere_cab('Compilação', ch, ['id', 'termo', 'como consta', 'defini', 'res', 'documento', 'local', 'tipo', 'ramo', 'superordenado', 'anel',
                               'repete', 'artigo', 'periodo', 'exemplo', 'negativa', 'extens', 'confer', 'situa', 'outras', 'fonte', 'rela', 'obs'])
ck = ['id','termo','como_consta','definicao','res','fonte_doc','local','tipo','ramo','superordenado','anel',
      'i_repete','i_artigo','i_periodos','i_exemplos','i_negativa','extensao','conferencia','situacao',
      'outras','fonte_citada','relacao','obs']
comp = []
for row in comp_ws.iter_rows(min_row=2, values_only=True):
    if not s(row[0]): continue
    d = {}
    for i, k in enumerate(ck):
        v = s(row[i]) if i < len(row) else ''
        if k == 'res':
            v = v.replace('.0','')
        if k == 'extensao':
            d[k] = int(num(row[i]) or 0); continue
        if k.startswith('i_'):
            d[k] = 1 if v else 0; continue
        d[k] = v
    comp.append(d)
out['compilacao'] = comp

dg = wb2['Diagnóstico por termo']
confere_cab('Diagnóstico por termo', [s(c) for c in next(dg.iter_rows(max_row=1, values_only=True))],
            ['termo', 'ramo', 'anel', 'ocorr', 'resolu', 'resolu', 'converg', 'reda', 'dibrate', 'sele', 'arvore', 'indicador', 'encaminhamento', 'obs'])
dk = ['termo','ramo','anel','ocorrencias','n_res','resolucoes','convergencia','redacoes','dibrate','selecao',
      'codigo_arvore','ind_formal','encaminhamento','obs']
diag = []
for row in dg.iter_rows(min_row=2, values_only=True):
    if not s(row[0]): continue
    d = {}
    for i, k in enumerate(dk):
        v = s(row[i]) if i < len(row) else ''
        if k in ('ocorrencias','n_res','redacoes','ind_formal'):
            d[k] = int(num(row[i]) or 0); continue
        d[k] = v.replace('.0','') if k == 'resolucoes' else v
    diag.append(d)
out['diagnostico'] = diag

# a partir da versão 0.4, o diagnóstico traz os códigos na numeração atual da árvore ("Código na árvore 0.4")
out['diagnostico_atual'] = bool(re.search(r'\d', s(dg.cell(1, 11).value)))

dx = wb2['Dicionário x Conarq']
confere_cab('Dicionário x Conarq', [s(c) for c in next(dx.iter_rows(max_row=1, values_only=True))],
            ['arvore', 'termo', 'situa', 'defini', 'ocorr', 'resolu', 'converg'])
cruz = []
for row in dx.iter_rows(min_row=2, values_only=True):
    if not s(row[1]): continue
    cruz.append({'codigo': s(row[0]), 'termo': s(row[1]), 'situacao': s(row[2]),
                 'definido': s(row[3]), 'ocorrencias': int(num(row[4]) or 0),
                 'resolucoes': s(row[5]).replace('.0',''), 'convergencia': s(row[6])})
out['cruzamento'] = cruz


sin = wb2['Síntese']
sintese = []
for i in range(1, sin.max_row+1):
    r = [s(sin.cell(i,j).value) for j in range(1,16)]
    if any(r): sintese.append(r)
out['sintese_raw'] = sintese

D = os.path.dirname(os.path.abspath(__file__)) + '/'
with open(D+'dados.json','w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False)
for k,v in out.items():
    if isinstance(v, list): print(k, len(v))
print('codes sample:', [t['codigo'] for t in tree[:12]])
