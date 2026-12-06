# Banco de dados do dicionário

O banco guarda o dicionário (verbetes, árvore de domínio, remissivas), o diagnóstico da terminologia nas
resoluções do Conarq, as versões publicadas, o histórico de mudanças de cada verbete e as sugestões da
comunidade. É um PostgreSQL comum. Hoje ele fica no plano gratuito do Supabase, e pode ser levado para o
servidor do Conarq sem mudar nada no esquema.

A equipe continua trabalhando nas planilhas. O banco é atualizado a partir delas. As sugestões chegam pelo
app, direto no banco, sem que quem sugere precise de conta em algum serviço.

## Arquivos

| Arquivo | O que é |
|---|---|
| `esquema.sql` | Cria as tabelas, as regras de acesso e as funções. Pode ser executado de novo sem apagar dados. |
| `atualizar_banco.py` | Leva ao banco o que foi publicado no app e registra no histórico o que mudou. |
| `projeto.json` | Endereço do banco e chave pública. A chave pública pode ficar no site. |
| `../../.github/workflows/banco.yml` | Leitura semanal que impede o plano gratuito de pausar o banco. |

O token de acesso e a chave secreta nunca ficam no repositório.

## Depois de atualizar as planilhas

Na mesma ordem de sempre, com um passo a mais no fim:

```
python3 fonte/extract.py <seleção.xlsx> <diagnóstico.xlsx>
python3 fonte/build_data.py
python3 fonte/build_site.py
python3 fonte/banco/atualizar_banco.py
```

O último comando grava a versão do app (a mais recente de `fonte/atualizacoes.json`), troca o conteúdo do
banco e registra em `historico_verbetes` cada campo de verbete que mudou, com o texto de antes e o de depois.
Rodar duas vezes seguidas não muda nada. Ele usa a API de gestão do Supabase com o token de acesso, na
variável `SUPABASE_ACCESS_TOKEN`.

Sem o token, `python3 fonte/banco/atualizar_banco.py --sql carga.sql` gera o mesmo conteúdo num arquivo, que
pode ser colado no editor de SQL do painel do Supabase (SQL Editor › Run).

## Como a Câmara Técnica registra as decisões

No painel do Supabase, em **Table Editor › sugestoes**, cada sugestão é uma linha. Para decidir, preencha:

- **situacao**: Em análise, Incorporada, Não acolhida ou Duplicada. A data da decisão é preenchida sozinha.
- **decisao**: a justificativa, que aparece na lista pública do app.
- **verbete**: o verbete a que a decisão se refere.
- **versao**: a versão do app em que a sugestão entrou, quando incorporada.
- **oculta**: marque para spam ou conteúdo impróprio. A sugestão some da lista pública.

As colunas **nome**, **instituicao** e **email** são de quem sugeriu. O e-mail nunca aparece no app, e o nome e
a instituição só aparecem quando **mostrar_nome** está marcado.

Para levar as sugestões incorporadas à planilha: `python3 fonte/exportar_sugestoes.py`. O arquivo traz o
e-mail de quem sugeriu: não publique.

## O que o público pode fazer

Com a chave pública, que está no site:

- ler o dicionário, a árvore, o diagnóstico, as versões e o histórico;
- ler a lista pública de sugestões (`sugestoes_publicas`), sem e-mail e sem as ocultas;
- enviar sugestões pela função `enviar_sugestao`, que confere os campos, descarta robôs e limita envios em massa.

Não pode ler a tabela de sugestões, alterar nem apagar nada. Essas regras estão em `esquema.sql`, na parte
"permissões".

## Cópia de segurança

O plano gratuito não faz cópia automática. De vez em quando:

```
python3 fonte/banco/atualizar_banco.py --copia copia-banco.json
```

O arquivo traz as sugestões (com nome e e-mail), as versões e o histórico. O resto do banco é refeito a
partir das planilhas. Guarde a cópia fora do repositório: ela tem dados pessoais.

## Sugestões que vieram pelo GitHub

Antes do banco, as sugestões eram registradas como Issues no GitHub. Para trazê-las ao banco, salve a lista
de Issues em JSON e rode `python3 fonte/banco/atualizar_banco.py --github issues.json`. As que já estiverem no
banco são ignoradas.

## Levar para o servidor do Conarq

1. Num PostgreSQL do Conarq, execute `esquema.sql`.
2. Gere a carga com `atualizar_banco.py --sql carga.sql` e execute o arquivo.
3. Leve as sugestões com a cópia de segurança.
4. Para o site falar com o banco, o servidor precisa de uma camada de acesso pela internet com as mesmas
   regras. O Supabase usa o PostgREST, que é gratuito e também pode ser instalado no servidor do Conarq.
   Depois, troque o endereço e a chave em `projeto.json` e monte o site de novo.

## Dados pessoais

Nome, instituição e e-mail de quem sugere são usados somente na análise das sugestões (Lei nº 13.709/2018,
Lei Geral de Proteção de Dados Pessoais). O aviso ao público está na tela Sobre do app.
