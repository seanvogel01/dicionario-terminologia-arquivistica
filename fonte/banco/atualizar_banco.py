"""Atualiza o banco de dados do dicionário com o que foi publicado no app.

Lê o que fonte/build_data.py produz (fonte/core.js e data/ocorrencias.json) e o histórico de versões
(fonte/atualizacoes.json), grava nas tabelas carga_* do banco e chama aplicar_carga, que registra no
histórico o que mudou em cada verbete e troca o conteúdo publicado de uma vez. Rodar duas vezes seguidas
não muda nada.

Uso:
    python3 fonte/banco/atualizar_banco.py                 # envia ao banco (projeto em fonte/banco/projeto.json)
    python3 fonte/banco/atualizar_banco.py --sql carga.sql # só gera o SQL, para colar no editor de SQL do banco
    python3 fonte/banco/atualizar_banco.py --github i.json # importa sugestões do GitHub (lista de Issues em JSON)
    python3 fonte/banco/atualizar_banco.py --copia c.json  # cópia de segurança: sugestões, versões e histórico

O envio usa a API de gestão do Supabase. O token de acesso vem da variável SUPABASE_ACCESS_TOKEN; em ambiente
que já injeta o token nas chamadas a api.supabase.com, a variável pode ficar vazia. Em outro servidor PostgreSQL
(por exemplo, o do Conarq), use --sql: rode antes fonte/banco/esquema.sql e depois o arquivo gerado.
"""
import argparse, json, os, re, sys, unicodedata, urllib.error, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
FONTE = os.path.join(RAIZ, 'fonte')


def nz(t):
    t = unicodedata.normalize('NFD', str(t).lower())
    return re.sub(r'\s+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()


def lit(v):
    """Valor como literal SQL."""
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, (list, tuple)):
        return 'array[' + ','.join(lit(x) for x in v) + ']::text[]' if v else "'{}'::text[]"
    return "'" + str(v).replace("'", "''") + "'"


def inteiro(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def txt(v):
    return '' if v is None else str(v)


# ------------------------------------------------------------------ leitura do que o app publica
def ler():
    core = json.loads(open(os.path.join(FONTE, 'core.js'), encoding='utf-8').read()[len('window.CORE='):-1])
    oc = json.load(open(os.path.join(RAIZ, 'data', 'ocorrencias.json'), encoding='utf-8'))['rows']
    atual = json.load(open(os.path.join(FONTE, 'atualizacoes.json'), encoding='utf-8'))
    tpl = open(os.path.join(FONTE, 'app_tpl.html'), encoding='utf-8').read()
    m = re.search(r'Versão (\d+(?:\.\d+)+), com', tpl)
    arvore_versao = m.group(1) if m else ''
    return core, oc, atual, arvore_versao


def tabelas(core, oc):
    no_de = {nz(a[1]): a[0] for a in core['arvore']}
    t = {}
    t['ramos'] = [[r['n'], r['nome']] for r in core['ramos']]
    t['nos_arvore'] = [[a[0], a[1], a[2], txt(a[3]), txt(a[4]) if len(a) > 4 else '',
                        a[0].rsplit('.', 1)[0] if '.' in a[0] else None, i] for i, a in enumerate(core['arvore'])]
    t['verbetes'] = [[v[0], txt(v[1]), txt(v[2]), txt(v[3]), txt(v[4]), txt(v[5]), txt(v[6]), txt(v[7]), txt(v[8]),
                      txt(v[10]) if len(v) > 10 else '', no_de.get(nz(v[0]))] for v in core['verbetes']]
    t['remissivas'] = [[nome, c] for nome, cods in core['remete'].items() for c in cods]
    t['resolucoes'] = [[txt(r[0]), txt(r[1]), txt(r[2]), txt(r[3]), txt(r[4]), txt(r[6]), inteiro(r[7]), txt(r[8])]
                       for r in core['resolucoes']]
    t['termos_diagnostico'] = [[x[0], txt(x[1]), txt(x[2]), inteiro(x[3]), inteiro(x[4]), txt(x[5]), txt(x[6]), inteiro(x[7]),
                                txt(x[8]), txt(x[9]), txt(x[10]), inteiro(x[11]), txt(x[12])] for x in core['termos']]
    t['ocorrencias'] = [[i + 1, r[0], txt(r[1]), txt(r[2]), txt(r[3]), txt(r[4]), txt(r[5]), txt(r[6]), txt(r[7]), txt(r[8]),
                         inteiro(r[9]), inteiro(r[10]), inteiro(r[11]), inteiro(r[12]), inteiro(r[13]), inteiro(r[14]),
                         txt(r[16]), txt(r[17]), txt(r[18])] for i, r in enumerate(oc)]
    # conferências mínimas antes de mexer no banco
    sem_posicao = [v[0] for v in t['verbetes'] if not v[10] and v[0] not in core['remete']]
    if sem_posicao:
        sys.exit('verbetes sem posição na árvore: ' + ', '.join(sem_posicao))
    return t


def versoes(atual, arvore_versao):
    com_numero = [u for u in atual if u.get('versao')]
    if not com_numero:
        sys.exit('fonte/atualizacoes.json não tem nenhuma versão numerada')
    ordem = sorted(com_numero, key=lambda u: [int(x) for x in re.findall(r'\d+', u['versao'])])
    corrente = ordem[-1]['versao']
    linhas = [[u['versao'], arvore_versao if u['versao'] == corrente else '', u.get('data') or None,
               u.get('titulo', ''), u.get('itens', [])] for u in ordem]
    return corrente, linhas


# ------------------------------------------------------------------ SQL
def sql_carga(t, corrente, linhas_versoes, lote=300):
    blocos = ['truncate carga_ramos, carga_nos_arvore, carga_verbetes, carga_remissivas, carga_resolucoes, '
              'carga_termos_diagnostico, carga_ocorrencias;']
    vs = ',\n'.join('(%s,%s,%s,%s,%s)' % (lit(a), lit(b), lit(c) + ('::date' if c else ''), lit(d), lit(e))
                    for a, b, c, d, e in linhas_versoes)
    # a versão é registrada no mesmo comando que troca os dados: se a troca falhar, a versão nova não fica registrada
    sql_versoes = ('insert into versoes (app, arvore, data, titulo, itens) values\n' + vs +
                   '\non conflict (app) do update set data = excluded.data, titulo = excluded.titulo, itens = excluded.itens,'
                   " arvore = coalesce(nullif(excluded.arvore, ''), versoes.arvore);")
    for nome, linhas in t.items():
        for i in range(0, len(linhas), lote):
            vals = ',\n'.join('(' + ','.join(lit(x) for x in l) + ')' for l in linhas[i:i + lote])
            blocos.append('insert into carga_%s values\n%s;' % (nome, vals))
    final = sql_versoes + '\nselect aplicar_carga(%s) as resultado;' % lit(corrente)
    return blocos, final


def sql_github(itens):
    """Sugestões que já estavam no GitHub (Issues), no formato da API do GitHub."""
    sys.path.insert(0, FONTE)
    from exportar_sugestoes import situacao
    out = []
    for i in itens:
        if 'pull_request' in i:
            continue
        corpo = i.get('body') or ''
        m = re.search(r'<!-- dados: (\{.*\}) -->', corpo, re.S)
        try:
            d = json.loads(m.group(1)) if m else {}
        except ValueError:
            d = {}
        tt = re.match(r'\[([^\]]+)\]\s*(.*)', i.get('title') or '')
        tipo = d.get('tipo') if d.get('tipo') in ('novo', 'alterar', 'arvore', 'correcao') else 'correcao'
        termo = (d.get('termo') or (tt.group(2) if tt else i.get('title') or '')).strip()[:200] or '(sem termo)'
        dados = {k: v for k, v in d.items() if k not in ('nome', 'inst', 'email', 'v')}
        if not d:
            dados = {'texto': corpo.strip()}
        sit = situacao(i)
        sit = sit if sit in ('Em análise', 'Incorporada', 'Não acolhida', 'Duplicada', 'Encerrada') else 'Encerrada'
        out.append('insert into sugestoes (criada_em, tipo, termo, dados, nome, instituicao, origem, github, situacao) values '
                   '(%s, %s, %s, %s::jsonb, %s, %s, \'github\', %d, %s) on conflict (github) where github is not null do nothing;'
                   % (lit(i.get('created_at')), lit(tipo), lit(termo), lit(json.dumps(dados, ensure_ascii=False)),
                      lit((d.get('nome') or '')[:200]), lit((d.get('inst') or '')[:200]), int(i['number']), lit(sit)))
    return out


# ------------------------------------------------------------------ envio
def projeto():
    return json.load(open(os.path.join(AQUI, 'projeto.json'), encoding='utf-8'))


def consulta(sql):
    p = projeto()
    req = urllib.request.Request('https://api.supabase.com/v1/projects/%s/database/query' % p['ref'],
                                 data=json.dumps({'query': sql}).encode('utf-8'), method='POST',
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'atualizar-banco'})
    token = os.environ.get('SUPABASE_ACCESS_TOKEN')
    if token:
        req.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit('o banco recusou o comando (%d): %s' % (e.code, e.read().decode('utf-8', 'replace')[:500]))


def enviar(blocos, limite=350_000):
    pacote = ''
    for b in blocos:
        if pacote and len(pacote) + len(b) > limite:
            consulta(pacote)
            pacote = ''
        pacote += b + '\n'
    if pacote:
        consulta(pacote)


def main():
    ap = argparse.ArgumentParser(description='Atualiza o banco de dados do dicionário.')
    ap.add_argument('--sql', help='só gera o SQL neste arquivo, sem enviar')
    ap.add_argument('--github', help='importa as sugestões de um arquivo JSON com as Issues do GitHub')
    ap.add_argument('--copia', help='grava neste arquivo uma cópia das sugestões, das versões e do histórico')
    a = ap.parse_args()

    if a.copia:
        r = consulta("select json_build_object("
                     "'sugestoes', (select coalesce(json_agg(s order by s.id), '[]') from sugestoes s),"
                     "'versoes', (select coalesce(json_agg(v order by v.carregada), '[]') from versoes v),"
                     "'historico_verbetes', (select coalesce(json_agg(h order by h.id), '[]') from historico_verbetes h)"
                     ") as copia")
        json.dump(r[0]['copia'], open(a.copia, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        c = r[0]['copia']
        print('cópia gravada em %s: %d sugestões, %d versões, %d mudanças no histórico'
              % (a.copia, len(c['sugestoes']), len(c['versoes']), len(c['historico_verbetes'])))
        print('Atenção: o arquivo tem nome e e-mail de quem sugeriu. Não publique.')
        return

    if a.github:
        cmds = sql_github(json.load(open(a.github, encoding='utf-8')))
        if a.sql:
            open(a.sql, 'w', encoding='utf-8').write('\n'.join(cmds) + '\n')
            print('%d sugestões em %s' % (len(cmds), a.sql))
        else:
            enviar(cmds)
            print('%d sugestões do GitHub enviadas ao banco (as que já estavam lá foram ignoradas)' % len(cmds))
        return

    core, oc, atual, arvore_versao = ler()
    t = tabelas(core, oc)
    corrente, linhas_versoes = versoes(atual, arvore_versao)
    blocos, final = sql_carga(t, corrente, linhas_versoes)
    print('versão do app %s, árvore %s: %s' % (corrente, arvore_versao or '?',
          ', '.join('%d %s' % (len(v), k) for k, v in t.items())))
    if a.sql:
        open(a.sql, 'w', encoding='utf-8').write('begin;\n' + '\n'.join(blocos) + '\n' + final + '\ncommit;\n')
        print('SQL gravado em %s' % a.sql)
        return
    enviar(blocos)
    r = consulta(final)
    print('banco atualizado:', json.dumps(r[0]['resultado'], ensure_ascii=False))


if __name__ == '__main__':
    main()
