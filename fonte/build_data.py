import json, re, unicodedata, collections, sys

import os
# uso: python3 build_data.py [--permitir-avisos]
# Se algum ajuste de fonte/ajustes.json não puder ser aplicado (nome errado, nó não encontrado...), a geração
# para sem gravar nada. Com --permitir-avisos, grava assim mesmo e só mostra os avisos.
PERMITIR_AVISOS = '--permitir-avisos' in sys.argv[1:]
# dados.json é gerado por extract.py a partir das planilhas
D = os.path.dirname(os.path.abspath(__file__)) + '/'
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
d = json.load(open(D+'dados.json', encoding='utf-8'))

def clean(t):
    if t is None: return ''
    t = str(t).replace('\xa0',' ')
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return re.sub(r'\bDBTA\b', 'DIBRATE', t)       # sigla adotada para o dicionário de 2005

# ---- ramos canônicos (nomes dos nós-raiz da árvore v0.2)
ramo_label = {}
for a in d['arvore']:
    if '.' not in a['codigo']:
        n = a['codigo']
        ramo_label[n] = a['termo'].title().replace(' E ',' e ').replace(' Da ',' da ')
RAMOS = [{'n': k, 'nome': v} for k, v in sorted(ramo_label.items())]

def ramo_n(s):
    m = re.match(r'(\d)', s or '')
    return m.group(1) if m else ''

# ---- o que é de trabalho interno e não é publicado
# As planilhas guardam anotações da equipe: quem analisou cada verbete, comentários na coluna
# "Nota de escopo", observações de classificação, conferências e leia-me. Nada disso vai para o app.
# As colunas correspondentes saem vazias (as posições não mudam, para o app continuar lendo as demais).
# Os nomes da equipe ficam em fonte/equipe.txt (um por linha), que não vai para o repositório.
if not os.path.exists(D + 'equipe.txt'):
    raise SystemExit('Falta o arquivo fonte/equipe.txt, com os nomes de quem assina anotações na planilha (um por linha).\n'
                     'Ele é usado para tirar as assinaturas das definições e conferir que nenhuma foi publicada.')
EQUIPE = [l.strip() for l in open(D + 'equipe.txt', encoding='utf-8') if l.strip() and not l.startswith('#')]
EQUIPE.sort(key=len, reverse=True)   # nomes compostos antes dos simples
MARCAS = ['[Acrescentado]', 'planilha de origem']
_nome = '(?:' + '|'.join(re.escape(n) for n in EQUIPE) + ')'
_grupo = _nome + r'(?:\s*(?:,|e)\s*' + _nome + ')*'
_assinaturas = [
    (re.compile(r'[ \t]*\(\s*' + _grupo + r'\s*\)', re.I), ''),            # "(Nome)"
    (re.compile(r'[ \t]*[-–—][ \t]*' + _grupo + r'[ \t]*\.?[ \t]*(?=\n|$)', re.I), ''),  # " - Nome" no fim do trecho
    (re.compile(r'(?m)^[ \t]*' + _grupo + r'[ \t]*:[ \t]*', re.I), ''),     # "Nome e Nome: ..." no começo
    (re.compile(r'\[Acrescentado\][ \t]*', re.I), ''),
]
alteracoes = []
def sem_assinatura(termo, t):
    """Tira das definições as assinaturas da equipe e a marca [Acrescentado]; o texto da definição fica."""
    novo = t
    for rx, sub in _assinaturas:
        novo = rx.sub(sub, novo)
    novo = clean(novo)
    if novo != t:
        alteracoes.append(termo)
    return novo

def sem_marca(t):
    """Na Fonte só sai a marca [Acrescentado]; os nomes ficam, porque ali são autores de obras citadas."""
    return clean(_assinaturas[-1][0].sub('', t))

# Nota de escopo: é contexto da definição e é publicada; os comentários de trabalho da mesma coluna, não.
# Entra no app (1) o texto registrado em notas_de_escopo.json e (2) todo parágrafo da planilha que
# começa por "Nota de escopo:" ou "Nota:". O resto da célula é comentário e fica de fora.
LIMPA = bool(d.get('planilha_limpa'))      # planilha de seleção na forma nova (aba "Propostas de definição")
NOTAS = {k: v for k, v in json.load(open(D + 'notas_de_escopo.json', encoding='utf-8')).items() if not k.startswith('_')}
_rot_nota = re.compile(r'^\s*nota(?:\s+de\s+escopo)?\s*:\s*', re.I)   # "Nota de escopo:" ou só "Nota:"
notas_usadas = []
def nota_de_escopo(termo, celula):
    if LIMPA:                                 # a coluna traz só a nota final
        if clean(celula): notas_usadas.append(termo)
        return clean(celula)
    if termo in NOTAS:
        notas_usadas.append(termo)
        return clean(NOTAS[termo])
    pars = [p.strip() for p in re.split(r'\n\s*\n', celula or '')]
    pub = [_rot_nota.sub('', p).strip() for p in pars if _rot_nota.match(p)]
    pub = [p if p[-1:] in '.!?)”"' else p + '.' for p in pub if p]
    if pub: notas_usadas.append(termo)
    return clean('\n\n'.join(pub))

# ---- ajustes validados que ainda não estão na planilha (fonte/ajustes.json)
AJ = json.load(open(D + 'ajustes.json', encoding='utf-8'))
avisos, aplicados = [], []
def nz(t):
    t = unicodedata.normalize('NFD', str(t).lower())
    return re.sub(r'\s+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()
def igual(a, b):
    return re.sub(r'\s+', ' ', a or '').strip() == re.sub(r'\s+', ' ', b or '').strip()

# ---- verbetes do dicionário (a coluna Análise, com os nomes de quem analisou, não é publicada)
# As linhas "Ver também ..." escritas dentro da proposta de definição saem dela e vão para um campo próprio.
_vt = re.compile(r'(?im)^[ \t]*ver também[ \t]+(.+?)[ \t.]*$')
def separa_ver_tambem(t):
    refs = [m.group(1).strip() for m in _vt.finditer(t)]
    return (clean(_vt.sub('', t)) if refs else t), '; '.join(refs)
verbetes = []
for v in d['verbetes']:
    termo = clean(v['termo'])
    proposta, ver = separa_ver_tambem(sem_assinatura(termo, clean(v['proposta'])))
    verbetes.append([termo, proposta, sem_assinatura(termo, clean(v['definicoes'])), sem_marca(clean(v['fonte'])),
                     clean(v['classificacao']), clean(v['outras']), nota_de_escopo(termo, clean(v['escopo'])),
                     clean(v['gramatica']), clean(v['linguas']), '', ver])
# verbetes validados que ainda não estão na planilha (deixam de ser acrescentados quando a planilha os trouxer)
_nomes = {nz(v[0]) for v in verbetes}
for n in AJ.get('verbetes_novos', []):
    if nz(n['termo']) in _nomes: avisos.append('verbete novo já está na planilha, vale a planilha: ' + n['termo']); continue
    verbetes.append([n['termo'], n.get('proposta', ''), n.get('definicoes', ''), n.get('fonte', ''), n.get('classificacao', ''),
                     n.get('outras', ''), n.get('nota', ''), n.get('gramatica', ''), n.get('linguas', ''), '', n.get('ver_tambem', '')])
    aplicados.append('%s (verbete novo)' % n['termo'])
_faltam = [] if LIMPA else sorted(set(NOTAS) - set(v[0] for v in verbetes))
if _faltam:
    raise SystemExit('notas_de_escopo.json cita termos que não estão na planilha: ' + ', '.join(_faltam))

_CAMPO = {'termo': 0, 'proposta': 1, 'classificacao': 4, 'outras': 5, 'ver_tambem': 10}
_VI = {v[0]: v for v in verbetes}
for a in sorted(AJ['verbetes'], key=lambda a: a['campo'] == 'termo'):      # a troca de nome fica por último
    v, i = _VI.get(a['termo']), _CAMPO[a['campo']]
    if v is None:
        if not (a['campo'] == 'termo' and a['para'] in _VI):
            avisos.append('ajuste ignorado: o verbete "%s" não está na planilha' % a['termo'])
    elif igual(v[i], a['para']):
        pass                                                               # a planilha já traz o texto validado
    elif igual(v[i], a['de']):
        v[i] = a['para']; aplicados.append('%s (%s)' % (a['termo'], a['campo']))
    else:
        avisos.append('ajuste não aplicado: a planilha mudou o campo "%s" de "%s"; vale a planilha' % (a['campo'], a['termo']))
_VERB = {nz(v[0]): v for v in verbetes}

# ---- árvore de domínio (a observação é anotação de trabalho: não é publicada)
# Parte da árvore da planilha, aplica as trocas de nome e as inclusões validadas e refaz os códigos:
# os irmãos ficam em ordem alfabética (os sub-ramos do ramo 6 mantêm a ordem da planilha).
# 'planilha' é o código que está na planilha de seleção; 'antigo' é o código que a planilha de diagnóstico usa
# para o mesmo termo. As duas planilhas têm de estar na mesma numeração da árvore.
DIAG_ATUAL = bool(d.get('diagnostico_atual'))   # diagnóstico na versão 0.4 ou posterior (códigos na numeração atual)
if LIMPA and not DIAG_ATUAL:
    raise SystemExit('A planilha de seleção está na versão 0.4, mas a de diagnóstico ainda traz os códigos da árvore antiga.\n'
                     'Use a planilha de diagnóstico na versão 0.4 ou posterior (coluna "Código na árvore 0.4").')
nos = [{'planilha': a['codigo'], 'antigo': a['codigo'], 'termo': clean(a['termo']), 'classe': clean(a['classificacao']), 'relacao': clean(a.get('relacao', ''))} for a in d['arvore']]
_dup = [c for c, k in collections.Counter(n['planilha'] for n in nos).items() if k > 1]
if _dup:
    raise SystemExit('A árvore da planilha tem códigos repetidos: %s\n'
                     'Confira se algum código foi digitado como número (4.10 vira 4.1) ou duplicado.' % ', '.join(_dup))
_por_cod = {n['planilha']: n for n in nos}
for n in nos:
    n['pai'] = _por_cod.get(n['planilha'].rsplit('.', 1)[0]) if '.' in n['planilha'] else None
def _no(nome):
    return next((n for n in nos if nz(n['termo']) == nz(nome)), None)
for r in AJ['arvore']['renomear']:
    n = _no(r['de'])
    if n: n['termo'] = r['para']
    elif not _no(r['para']): avisos.append('árvore: não achei o nó "%s" para renomear' % r['de'])
for inc in AJ['arvore']['incluir']:
    if _no(inc['termo']): continue
    pai = _no(inc['sob']) if inc.get('sob') else _por_cod.get(str(inc.get('ramo')))
    if not pai:
        avisos.append('árvore: não achei o nó-pai de "%s"' % inc['termo']); continue
    irmaos = collections.Counter(n['classe'] for n in nos if n['pai'] is pai and n['classe'])
    classe = re.sub(r'[ \t]*/[ \t]*', ' / ', (_VERB.get(nz(inc['termo'])) or [''] * 5)[4])
    if not classe or '\n' in classe: classe = irmaos.most_common(1)[0][0] if irmaos else ''
    nos.append({'planilha': '', 'antigo': '', 'termo': inc['termo'], 'classe': classe, 'pai': pai})
# nós que mudam de lugar na árvore (e, se indicado, de classificação)
for m in AJ['arvore'].get('mover', []):
    n = _no(m['termo'])
    pai = _no(m['sob']) if m.get('sob') else _por_cod.get(str(m.get('ramo')))
    if n is None or pai is None:
        avisos.append('árvore: não consegui mover "%s"' % m['termo']); continue
    n['pai'] = pai
    if m.get('classe'): n['classe'] = m['classe']
    if m.get('relacao') is not None: n['relacao'] = m['relacao']
# nós retirados da árvore (só se não tiverem filhos nem forem verbete)
for r in AJ['arvore'].get('retirar', []):
    n = _no(r)
    if n is None:
        if not any(nz(a['termo']) == nz(r) for a in d['arvore']):
            avisos.append('árvore: não achei o nó "%s" para retirar' % r)
        continue
    if any(x['pai'] is n for x in nos) or nz(r) in _VERB:
        avisos.append('árvore: "%s" não pode ser retirado (tem subordinados ou é verbete)' % r); continue
    nos.remove(n)
def _ordem_antiga(n):
    return [int(x) for x in n['planilha'].split('.')] if n['planilha'] else [9999]
ordenados = []
def _numerar(pai):
    filhos = [n for n in nos if n['pai'] is pai]
    filhos.sort(key=_ordem_antiga if (pai and pai['planilha'] == '6') or pai is None else (lambda n: nz(n['termo'])))
    for i, f in enumerate(filhos, 1):
        f['cod'] = f['planilha'] if pai is None else '%s.%d' % (pai['cod'], i)
        ordenados.append(f); _numerar(f)
_numerar(None)
if len(ordenados) != len(nos):
    _fora = sorted(n['termo'] for n in nos if n not in ordenados)
    raise SystemExit('árvore: %d nós ficaram fora da numeração (um nó foi posto sob ele mesmo ou sob um subordinado seu): %s'
                     % (len(_fora), ', '.join(_fora)))
_dupn = [k for k, q in collections.Counter(nz(n['termo']) for n in ordenados).items() if q > 1]
if _dupn:
    raise SystemExit('árvore: o mesmo nome aparece em mais de um nó: %s' % ', '.join(_dupn))
MAPA = {n['antigo']: n['cod'] for n in ordenados if n['antigo']}
for r in AJ['arvore'].get('retirar', []):
    for a in d['arvore']:
        if nz(a['termo']) == nz(r): MAPA[a['codigo']] = ''
arvore = [[n['cod'], n['termo'], n['cod'].split('.')[0] if '.' in n['cod'] else n['cod'], n['classe'], n.get('relacao', '')] for n in ordenados]
_NO = {nz(n['termo']): n['cod'] for n in ordenados}

# Todo verbete tem de estar na árvore: como nó, ou como remissiva ligada ao nó do termo para o qual remete.
REMETE = {}
for r in AJ['arvore'].get('remissivas', []):
    k = nz(r['termo'])
    if k in _NO: continue                                   # a planilha já deu nó próprio ao termo
    if k not in _VERB:
        avisos.append('árvore: a remissiva "%s" não é verbete da planilha' % r['termo']); continue
    cods = [_NO[nz(x)] for x in r['no'] if nz(x) in _NO]
    for x in r['no']:
        if nz(x) not in _NO: avisos.append('árvore: a remissiva "%s" aponta para "%s", que não é nó da árvore' % (r['termo'], x))
    if cods: REMETE[_VERB[k][0]] = cods
    else: avisos.append('árvore: não achei o nó de destino da remissiva "%s"' % r['termo'])
_REM = {nz(k): v for k, v in REMETE.items()}
_rep = sorted(t for t, n in collections.Counter(nz(v[0]) for v in verbetes).items() if n > 1)
if _rep:
    raise SystemExit('Há verbetes repetidos, e a árvore e o dicionário deixariam de ter o mesmo número de termos: ' + ', '.join(_rep))
_sem = sorted(v[0] for v in verbetes if nz(v[0]) not in _NO and nz(v[0]) not in _REM)
if _sem:
    raise SystemExit('Todo verbete precisa de posição na árvore de domínio. Estão sem posição: ' + ', '.join(_sem) +
                     '.\nInclua o termo na árvore da planilha ou registre-o em fonte/ajustes.json, em "arvore": '
                     '"incluir" (nó novo) ou "remissivas" (termo que remete a um nó existente).')

# ---- categoria: um só valor por termo, o do ramo em que está; no ramo 5, instrumento ou método (planilha na forma nova)
_CAT = {'1': {'Agente'}, '2': {'Coisa'}, '3': {'Processo'}, '4': {'Operação'}, '5': {'Instrumento', 'Método'}, '6': {'Propriedade'}, '7': {'Agente'}, '8': {'Agente'}}
if LIMPA:
    _cod_de = dict(_NO); _cod_de.update({k: v[0] for k, v in _REM.items()})
    for v in verbetes:
        ramo = _cod_de[nz(v[0])].split('.')[0]
        if v[4] not in _CAT[ramo]:
            avisos.append('classificação fora da regra: "%s" está no ramo %s e traz "%s" (esperado: %s)' % (v[0], ramo, v[4], ' ou '.join(sorted(_CAT[ramo]))))

# ---- resoluções
def dt(t):
    m = re.search(r'de (\d{1,2}) de (\w+) de (\d{4})', t or '')
    return f"{m.group(1)} de {m.group(2)} de {m.group(3)}" if m else ''
resolucoes = [[r['n'], dt(r['titulo']), clean(r['ementa']), r['status'], r['anexo'],
               '', r['term_verif'], r['ocorrencias'], clean(r['onde']), '']
              for r in d['resolucoes']]

# ---- termos (diagnóstico)
termos = [[clean(t['termo']), ramo_n(t['ramo']) if t['ramo'] != 'Fora da árvore' else 'X', t['anel'],
           t['ocorrencias'], t['n_res'], t['resolucoes'], t['convergencia'], t['redacoes'],
           t.get('dibrate', t.get('dbta')), t['selecao'], t['codigo_arvore'], t['ind_formal'],
           t['encaminhamento'], ''] for t in d['diagnostico']]

# ---- outras formas do nome dos verbetes, usadas nas resoluções (fonte/equivalencias.json)
EQUIV = {k: v for k, v in json.load(open(D + 'equivalencias.json', encoding='utf-8')).items() if not k.startswith('_')}
_faltam = sorted(k for k in EQUIV if nz(k) not in _VERB)
if _faltam:
    raise SystemExit('equivalencias.json cita verbetes que não estão no dicionário: ' + ', '.join(_faltam))
_ALIAS = {nz(a): nz(k) for k, formas in EQUIV.items() for a in formas}

# ---- situação no dicionário e encaminhamento: a planilha de diagnóstico foi feita com uma versão anterior
# do dicionário e da árvore. Para o termo das resoluções que corresponde a um verbete (pelo nome ou por uma
# das outras formas), vale a regra do próprio diagnóstico:
#   situação "Verbete", com o código do nó (para a remissiva, o do nó a que ela remete);
#   encaminhamento "Harmonizar" se as resoluções trazem definições distintas, "Cotejar com a norma" nos
#   demais casos, "Anel afim" para termo do anel afim.
# Nos demais termos, só o código da árvore é atualizado para a numeração nova.
atualizados = []
_TERMOS_DIAG = {t[0] for t in termos}
for k in AJ['diagnostico']:
    if not k.startswith('_') and k not in _TERMOS_DIAG:
        avisos.append('diagnóstico: "%s" não é termo da planilha de diagnóstico (confira a grafia)' % k)
for t in termos:
    k = nz(t[0]); kv = k if k in _VERB else _ALIAS.get(k)
    antes = (t[9], t[10], t[12])
    _aj = AJ['diagnostico'].get(t[0])
    if isinstance(_aj, dict):                               # anel e ramo validados que diferem do diagnóstico
        t[2], t[1] = _aj.get('anel', t[2]), str(_aj.get('ramo', t[1]))
    if kv:
        t[9], t[10] = 'Verbete', _NO.get(kv) or _REM[kv][0]
        t[12] = 'Anel afim' if t[2] == 'afim' else ('Harmonizar' if t[6] == 'Definições distintas' else 'Cotejar com a norma')
    else:
        t[10] = MAPA.get(t[10], t[10])
    if t[0] in AJ['diagnostico'] and isinstance(AJ['diagnostico'][t[0]], dict):
        t[12] = AJ['diagnostico'][t[0]].get('encaminhamento', t[12])
    if (t[9], t[12]) != (antes[0], antes[2]):
        atualizados.append('%s: %s / %s -> %s / %s' % (t[0], antes[0], antes[2], t[9], t[12]))

# ---- prévia da definição de cada termo (para as listas)
def curta(t, n=170):
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n: return t
    return t[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'
grupos = {}
for c in d['compilacao']:
    grupos.setdefault(clean(c['termo']), []).append(c)
def melhor(oc):
    boas = [c for c in oc if c['tipo'] != 'Remissiva' and not clean(c['definicao']).lower().startswith('ver ')]
    if not boas: return curta(clean(oc[0]['definicao'])) if oc else ''
    boas.sort(key=lambda c: (c['res'] != '23', c['tipo'] != 'Glossário', int(c['res'] or 999)))
    return curta(clean(boas[0]['definicao']))
for t in termos:
    t.append(melhor(grupos.get(t[0], [])))

# ---- cruzamento dicionário x conarq
# (um registro por nó da árvore; os nós novos são preenchidos com os dados do termo correspondente)
# No diagnóstico 0.4 a aba traz uma linha por verbete (as remissivas com o código do termo a que remetem):
# a ligação é pelo nome. Nas versões anteriores era uma linha por nó, ligada pelo código.
_cz = {nz(c['termo']): c for c in d['cruzamento']} if DIAG_ATUAL else {c['codigo']: c for c in d['cruzamento']}
_TERM = {nz(t[0]): t for t in termos}
cruz = []
for n in ordenados:
    c = _cz.get(nz(n['termo']) if DIAG_ATUAL else n['antigo'])
    if DIAG_ATUAL and nz(n['termo']) not in _VERB:
        cruz.append([n['cod'], n['termo'], 'Agrupamento' if '.' in n['cod'] else 'Ramo', 'Não', 0, '', ''])
    elif c:
        cruz.append([n['cod'], n['termo'], c['situacao'], c['definido'], c['ocorrencias'], c['resolucoes'], c['convergencia']])
    else:
        t = _TERM.get(nz(n['termo'])) or next((_TERM[a] for a, k in _ALIAS.items() if k == nz(n['termo']) and a in _TERM), None)
        cruz.append([n['cod'], n['termo'], 'Verbete', 'Sim' if t else 'Não', t[3] if t else 0, t[5] if t else '', t[6] if t else ''])

# As abas "Linhas retiradas", "Equilíbrio dos ramos" e os dois "Leia-me" são de trabalho: não são publicadas.

# ---- indicadores e séries dos gráficos (recalculados dos dados)
S = d['sintese_raw']
_SL = [[c for c in r if c] for r in S]                      # só as células preenchidas de cada linha da aba Síntese
def _apos(rotulo, n=0):
    """Linhas de dados logo depois da linha de cabeçalho de uma tabela (a n-ésima cujo primeiro texto começa por 'rotulo').
    As tabelas são achadas pelo cabeçalho, e não pela posição, para a aba poder ganhar ou perder linhas."""
    idx = [i for i, c in enumerate(_SL) if len(c) >= 2 and c[0].startswith(rotulo)]
    out = []
    for c in _SL[idx[n] + 1:]:
        if len(c) < 2: break
        out.append(c)
    return out
def tabela(rotulo, n=0):
    return [[c[0], int(float(c[-1]))] for c in _apos(rotulo, n)]

# todos os indicadores são contados dos dados (os últimos três, mais abaixo, depois dos ajustes)
kpis = [
    ['Resoluções examinadas', len(resolucoes)], ['Com terminologia', sum(1 for r in resolucoes if r[7] > 0)],
    ['Ocorrências compiladas', len(d['compilacao'])], ['Termos distintos', len(termos)],
    ['Anel nuclear', 0], ['Verbetes a harmonizar', 0], ['Candidatos prioritários', 0],
]
por_ramo = [[ramo_n(c[0]), int(float(c[1])), int(float(c[2])), int(float(c[3]))] for c in _apos('Ramo da árvore')]
graficos = {
    'ramo_anel': por_ramo,
    'encaminhamento': tabela('Encaminhamento'),
    'convergencia': tabela('Situação'),
    'tipo': tabela('Tipo de ocorrência'),
    'formais': tabela('Indicador'),
    'por_res': [[c[0].replace('Res. nº ',''), int(float(c[1]))] for c in _apos('Resolução') if c[0].startswith('Res')],
    'notaRes': next(c[0] for c in _SL if c and 'omitida do gráfico' in c[0]),
}

# os números que dependem do anel, do ramo e do encaminhamento são contados dos dados, já com os ajustes
graficos['notaRes'] = clean(graficos['notaRes'])
_ra = collections.Counter((t[1], t[2]) for t in termos)
graficos['ramo_anel'] = [[r[0], _ra[(r[0], 'nuclear')], _ra[(r[0], 'afim')], _ra[(r[0], 'nuclear')] + _ra[(r[0], 'afim')]] for r in por_ramo]
kpis[4][1] = sum(1 for t in termos if t[2] == 'nuclear')
_enc = collections.Counter(t[12] for t in termos)
graficos['encaminhamento'] = [[rot, _enc[rot]] for rot, _ in graficos['encaminhamento']]
kpis[5][1], kpis[6][1] = _enc['Harmonizar'], _enc['Candidato prioritário']

core = {'ramos': RAMOS, 'arvore': arvore, 'verbetes': verbetes, 'resolucoes': resolucoes,
        'termos': termos, 'cruz': cruz, 'kpis': kpis, 'graficos': graficos,
        'equiv': {nz(k): v for k, v in EQUIV.items()}, 'renumeracao': {a: n for a, n in MAPA.items() if a != n},
        'remete': REMETE}

# ---- ocorrências (arquivo separado, carregado sob demanda; conferência e observação não são publicadas)
oc = [[clean(c['termo']), clean(c['como_consta']), clean(c['definicao']), c['res'],
       clean(c['fonte_doc']), clean(c['local']), c['tipo'],
       (AJ['diagnostico'].get(clean(c['termo'])) or {}).get('anel', c['anel']) if isinstance(AJ['diagnostico'].get(clean(c['termo'])), dict) else c['anel'],
       clean(c['superordenado']),
       c['i_repete'], c['i_artigo'], c['i_periodos'], c['i_exemplos'], c['i_negativa'],
       c['extensao'], '', clean(c['outras']), clean(c['fonte_citada']),
       clean(c['relacao']), ''] for c in d['compilacao']]

# ---- trava: nada de trabalho interno pode ir para os arquivos publicados
# Procura os nomes da equipe e as marcas em tudo o que será gravado. A coluna Fonte dos verbetes fica de
# fora, porque ali os nomes são de autores de obras citadas (referência bibliográfica).
_proc = re.compile('|'.join(re.escape(x) for x in EQUIPE + MARCAS), re.I)
sobras = []
def confere(onde, valor):
    for m in _proc.finditer(str(valor)):
        t = str(valor)
        sobras.append('%s: …%s…' % (onde, t[max(0, m.start()-50):m.end()+50].replace('\n', ' ')))
for v in verbetes:
    for i, x in enumerate(v):
        if i != 3: confere('verbete %s, coluna %d' % (v[0], i), x)
        elif any(m.lower() in x.lower() for m in MARCAS): sobras.append('verbete %s, fonte: %s' % (v[0], x[:120]))
for nome, linhas in [('árvore', arvore), ('resoluções', resolucoes), ('termos', termos), ('cruzamento', cruz), ('ocorrências', oc)]:
    for l in linhas:
        for i, x in enumerate(l): confere('%s %s, coluna %d' % (nome, l[0], i), x)
confere('indicadores', json.dumps([kpis, graficos], ensure_ascii=False))
if avisos and not PERMITIR_AVISOS:
    print('\nATENÇÃO: há ajustes que não puderam ser aplicados. Nada foi gravado.')
    for x in avisos: print('  -', x)
    print('Corrija fonte/ajustes.json (ou a planilha). Para gravar assim mesmo: python3 build_data.py --permitir-avisos')
    raise SystemExit(1)
if sobras:
    print('\nATENÇÃO: sobrou anotação de trabalho nos dados. Nada foi gravado.')
    for s in sobras[:40]: print('  -', s)
    raise SystemExit(1)

with open(OUT+'core.js','w', encoding='utf-8') as f:
    f.write('window.CORE=' + json.dumps(core, ensure_ascii=False, separators=(',',':')) + ';')
with open(OUT+'../data/ocorrencias.json','w', encoding='utf-8') as f:
    json.dump({'rows': oc}, f, ensure_ascii=False, separators=(',',':'))

import os
print('core.js', os.path.getsize(OUT+'core.js')//1024, 'KB')
print('ocorrencias.json', os.path.getsize(OUT+'../data/ocorrencias.json')//1024, 'KB')
print('ramos:', RAMOS)
print('por_res count:', len(graficos['por_res']), graficos['por_res'][:3])
print('kpis ok, graficos keys:', {k: len(v) for k,v in graficos.items()})
print('assinaturas retiradas em %d verbetes: %s' % (len(set(alteracoes)), ', '.join(sorted(set(alteracoes)))))
print('ajustes validados aplicados: %d' % len(aplicados))
print('árvore: %d nós; %d mudaram de código; %d remissivas ligadas a um nó' % (len(arvore), sum(1 for a, n in MAPA.items() if a != n), len(REMETE)))
print('situação ou encaminhamento atualizados em %d termos das resoluções:' % len(atualizados))
for x in atualizados: print('   ', x)
for x in avisos: print('AVISO:', x)
print('notas de escopo publicadas: %d de %d células preenchidas' % (len(notas_usadas), sum(1 for v in d['verbetes'] if clean(v['escopo']))))
