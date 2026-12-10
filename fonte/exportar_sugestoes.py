"""Exporta as sugestões recebidas para um CSV com as colunas da Plan1.

As sugestões vêm do banco de dados do dicionário (fonte/banco), quando ele está configurado; senão, das
Issues do GitHub. Do banco, a planilha traz também o e-mail de quem sugeriu: não publique o arquivo.

Uso:
    python3 fonte/exportar_sugestoes.py                  # só as incorporadas
    python3 fonte/exportar_sugestoes.py --todas          # inclui as que estão em análise
    python3 fonte/exportar_sugestoes.py --github         # lê do GitHub mesmo com o banco configurado
    python3 fonte/exportar_sugestoes.py --saida x.csv    # escolhe o nome do arquivo
    python3 fonte/exportar_sugestoes.py --arquivo i.json # lê as Issues de um arquivo, sem usar a internet
"""
import argparse, csv, json, re, urllib.request

REPO = 'seanvogel01/dicionario-terminologia-arquivistica'
SITUACAO = {'completed': 'Incorporada', 'not_planned': 'Não acolhida', 'duplicate': 'Duplicada'}
TIPO = {'novo': 'Novo termo', 'alterar': 'Alteração', 'arvore': 'Árvore', 'correcao': 'Correção'}
CAMPO = {'definicao': 'Definição', 'escopo': 'Nota de escopo', 'outras': 'Outras denominações', 'fonte': 'Fonte',
         'gramatica': 'Indicativo de gramática', 'linguas': 'Termo em outras línguas', 'classificacao': 'Classificação',
         'outro': 'Outro campo'}
# as oito primeiras colunas seguem a ordem da Plan1
COLUNAS = ['Termo', 'Proposta de definição', 'Fonte', 'Classificação', 'Outras denominações', 'Nota de escopo',
           'Indicativo de gramática', 'Termo em outras línguas', 'Termo desaconselhado', 'Termo superordenado', 'Ramo',
           'Tipo de sugestão', 'Campo alterado', 'Como deve ficar', 'O que está errado', 'Tipo de mudança',
           'Termo relacionado', 'Justificativa', 'Proponente', 'Instituição', 'Situação', 'Nº', 'Data', 'Link',
           'Texto (sugestões feitas direto no GitHub)', 'E-mail', 'Decisão da Câmara Técnica']


def baixar():
    itens, pagina = [], 1
    while True:
        url = 'https://api.github.com/repos/%s/issues?state=all&per_page=100&page=%d' % (REPO, pagina)
        req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'exportar-sugestoes'})
        lote = json.load(urllib.request.urlopen(req, timeout=30))
        itens += lote
        if len(lote) < 100:
            return itens
        pagina += 1


def situacao(i):
    if i.get('state') == 'open':
        return 'Em análise'
    return SITUACAO.get(i.get('state_reason') or '', 'Encerrada')


def linha(i):
    corpo = i.get('body') or ''
    m = re.search(r'<!-- dados: (\{.*\}) -->', corpo, re.S)
    d = {}
    if m:
        try:
            d = json.loads(m.group(1))
        except ValueError:
            d = {}
    t = re.match(r'\[([^\]]+)\]\s*(.*)', i.get('title') or '')
    tipo = d.get('tipo', '')
    alt_def = tipo == 'alterar' and d.get('campo') == 'definicao'
    return {
        'Termo': d.get('termo') or (t.group(2) if t else i.get('title', '')),
        'Proposta de definição': d.get('def') or (d.get('novo', '') if alt_def else ''),
        'Fonte': d.get('fonte', ''), 'Classificação': d.get('classe', ''), 'Outras denominações': d.get('outras', ''),
        'Nota de escopo': d.get('escopo', ''), 'Indicativo de gramática': d.get('gram', ''),
        'Termo em outras línguas': d.get('linguas', ''), 'Termo desaconselhado': d.get('desac', ''),
        'Termo superordenado': d.get('sup', ''), 'Ramo': d.get('ramo', ''),
        'Tipo de sugestão': TIPO.get(tipo) or (t.group(1) if t else ''),
        'Campo alterado': CAMPO.get(d.get('campo', ''), ''), 'Como deve ficar': '' if tipo == 'novo' else d.get('novo', ''),
        'O que está errado': d.get('erro', ''), 'Tipo de mudança': d.get('rel', ''), 'Termo relacionado': d.get('relac', ''),
        'Justificativa': d.get('just', ''), 'Proponente': d.get('nome', ''), 'Instituição': d.get('inst', ''),
        'Situação': situacao(i), 'Nº': i.get('number', ''), 'Data': (i.get('created_at') or '')[:10],
        'Link': i.get('html_url', ''),
        'Texto (sugestões feitas direto no GitHub)': '' if d else corpo.strip(),
    }


def linha_banco(r):
    """Uma sugestão do banco de dados, no mesmo formato das que vêm do GitHub."""
    d = r.get('dados') or {}
    i = {'title': '[%s] %s' % (TIPO.get(r['tipo'], r['tipo']), r['termo']), 'number': r['id'],
         'created_at': r['criada_em'], 'html_url': '', 'state': 'closed',
         'body': '<!-- dados: %s -->' % json.dumps(dict(d, tipo=r['tipo'], termo=r['termo'], nome=r['nome'], inst=r['instituicao']), ensure_ascii=False)}
    out = linha(i)
    out['Situação'] = r['situacao']
    out['Link'] = 'https://github.com/%s/issues/%s' % (REPO, r['github']) if r.get('github') else ''
    out['E-mail'] = r.get('email', '')
    out['Decisão da Câmara Técnica'] = r.get('decisao', '')
    return out


def do_banco():
    import os, sys
    aqui = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'banco')
    if not os.path.exists(os.path.join(aqui, 'projeto.json')):
        return None
    sys.path.insert(0, aqui)
    from atualizar_banco import consulta
    r = consulta("select coalesce(json_agg(s order by s.id), '[]') as lista from sugestoes s where not oculta")
    return [linha_banco(x) for x in r[0]['lista']]


def main():
    ap = argparse.ArgumentParser(description='Exporta as sugestões do dicionário para CSV.')
    ap.add_argument('--todas', action='store_true', help='inclui também as sugestões em análise')
    ap.add_argument('--saida', default='sugestoes.csv', help='arquivo de saída (padrão: sugestoes.csv)')
    ap.add_argument('--arquivo', help='lê as Issues de um arquivo JSON em vez de consultar o GitHub')
    ap.add_argument('--github', action='store_true', help='lê do GitHub mesmo com o banco configurado')
    a = ap.parse_args()
    linhas = None if (a.arquivo or a.github) else do_banco()
    if linhas is None:
        itens = json.load(open(a.arquivo, encoding='utf-8')) if a.arquivo else baixar()
        itens = [i for i in itens if 'pull_request' not in i]
        linhas = [linha(i) for i in itens]
    itens = linhas
    if not a.todas:
        linhas = [l for l in linhas if l['Situação'] == 'Incorporada']
    linhas.sort(key=lambda l: l['Nº'] or 0)
    # o texto das sugestões vem de fora: um conteúdo que comece por = + - @ seria lido pelo Excel como fórmula
    def sem_formula(v):
        return "'" + v if isinstance(v, str) and v[:1] in ('=', '+', '-', '@', '\t', '\r') else v
    # utf-8 com BOM e ponto e vírgula: abre direto no Excel em português
    with open(a.saida, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=';')
        w.writeheader()
        w.writerows([{k: sem_formula(v) for k, v in l.items()} for l in linhas])
    print('%d sugestões lidas, %d gravadas em %s' % (len(itens), len(linhas), a.saida))


if __name__ == '__main__':
    main()
