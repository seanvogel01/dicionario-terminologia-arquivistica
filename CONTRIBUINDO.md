# Como contribuir com o dicionário

O Dicionário de Terminologia Arquivística é mantido pela **Câmara Técnica de Terminologia Arquivística**. Qualquer pessoa pode propor um termo novo, uma alteração ou uma correção. Este documento explica como sugerir, como a sugestão é analisada e como ela chega ao dicionário.

## Como sugerir

**Pelo aplicativo (recomendado).** Abra https://seanvogel01.github.io/dicionario-terminologia-arquivistica/#sugerir, preencha a ficha de sugestão e toque em *Enviar sugestão*. A ficha confere a redação da definição enquanto você escreve. Não é preciso ter conta em nenhum serviço. A sugestão recebe um número e aparece na lista pública de sugestões recebidas.

Na lista pública aparecem o termo, o texto da sugestão, a situação e a decisão da Câmara Técnica. O nome e a instituição só aparecem se você autorizar na ficha. O e-mail é opcional e nunca é publicado: serve só para a Câmara Técnica responder.

**Direto pelo GitHub.** Em *Issues › New issue*, escolha um dos quatro modelos: novo termo, alteração de verbete, árvore e relações, ou correção. É preciso ter uma conta no GitHub (gratuita), e a sugestão fica pública com o seu usuário. O app também oferece esse caminho quando o banco de dados não responde.

## Critérios terminológicos

A Câmara Técnica segue as normas de trabalho terminológico: **ISO 704** (princípios e métodos), sua correspondente brasileira **ABNT NBR 13789**, **ISO 1087** (vocabulário do trabalho terminológico) e **ISO 10241-1** (estrutura dos verbetes).

### A definição

| Critério | O que significa |
|---|---|
| Gênero e diferença | Começa pelo termo superordenado (o conceito mais amplo e mais próximo) e acrescenta só as características que distinguem o conceito dos seus vizinhos. |
| Sem circularidade | Não usa o próprio termo definido, nem um termo que seja definido por ele. |
| Uma só frase | Cabe em um único período. Explicações vão para a nota de escopo. |
| Começa pelo conceito | Não começa por artigo, por verbo ("é", "refere-se a") nem por "quando" ou "onde". |
| Sem exemplos | Exemplos não delimitam o conceito e ficam na nota de escopo. |
| Forma afirmativa | Diz o que o conceito é, e não o que ele não é. |
| Substituição | Num texto, a definição deve poder ocupar o lugar do termo sem mudar o sentido. |
| Um conceito por verbete | Se o termo tem dois sentidos, são duas definições numeradas. |

Os cinco critérios formais (circularidade, início, um período, exemplos, forma afirmativa) são os mesmos indicadores usados no diagnóstico das resoluções do Conarq, e o aplicativo os confere automaticamente. A conferência é uma triagem: ela aponta o que rever, e a decisão é sempre da Câmara Técnica.

### O verbete

Cada verbete registra: termo; definição; fonte; classificação; outras denominações (sinônimos, variantes, siglas e formas desaconselhadas); nota de escopo; indicativo de gramática; termo em outras línguas.

- **Termo:** no singular e em minúsculas, salvo nome próprio ou uso consagrado no plural.
- **Fonte:** toda definição indica de onde vem, com referência completa e página.
- **Árvore de domínio:** cada termo ocupa uma única posição, sob um único termo superordenado.

## Como a sugestão é analisada

1. **Recebimento.** A sugestão chega ao banco de dados do dicionário e aparece no aplicativo como **Em análise**.
2. **Triagem.** Confere-se se o termo já existe, se a fonte foi indicada e se a definição atende aos critérios formais. Se faltar algo e a pessoa tiver deixado e-mail, pede-se complemento por e-mail.
3. **Deliberação.** A Câmara Técnica decide se acolhe, ajusta ou não acolhe a sugestão, e registra a decisão e a justificativa no banco. A justificativa aparece no aplicativo.
4. **Planilha.** A sugestão acolhida é lançada na planilha de seleção de termos, que continua sendo a fonte oficial do dicionário.
5. **Publicação.** O site é regenerado a partir das planilhas e a mudança é anotada em `fonte/atualizacoes.json`.

## Para quem administra

### Registrar a decisão

No painel do banco de dados (Supabase), em *Table Editor › sugestoes*, preencha na linha da sugestão a **situacao** (Em análise, Incorporada, Não acolhida ou Duplicada), a **decisao** (justificativa, que é pública), o **verbete** e, quando incorporada, a **versao** do app. Marque **oculta** para spam ou conteúdo impróprio. O passo a passo está em [fonte/banco/LEIA-ME.md](fonte/banco/LEIA-ME.md).

Marque como *Incorporada* só depois que a mudança estiver publicada no site.

### Sugestões que chegarem pelo GitHub

A situação de uma sugestão feita direto no GitHub vem da forma como a *Issue* é fechada. Para levá-la ao banco, veja a seção correspondente do [guia do banco](fonte/banco/LEIA-ME.md).

| No GitHub | No aplicativo |
|---|---|
| Aberta | Em análise |
| *Close as completed* | Incorporada |
| *Close as not planned* | Não acolhida |
| *Close as duplicate* | Duplicada |

Feche como *completed* só depois que a mudança estiver publicada no site.

O aplicativo lê o tipo da sugestão no começo do título: `[Novo termo]`, `[Alteração]`, `[Árvore]` ou `[Correção]`. Mantenha esse começo ao editar um título.

### Levar as sugestões para a planilha

```
python3 fonte/exportar_sugestoes.py
```

O script lê as sugestões incorporadas do banco de dados e grava `sugestoes.csv`, com as mesmas colunas da aba *Plan1* (termo, proposta de definição, fonte, classificação, outras denominações, nota de escopo, gramática, outras línguas), para copiar e colar na planilha. Com `--todas` ele inclui também as sugestões em análise. O arquivo traz o e-mail de quem sugeriu: não publique.

### Publicar uma atualização

1. Atualize as planilhas.
2. Acrescente uma entrada em `fonte/atualizacoes.json` com a data, um título, o que mudou e os números das sugestões atendidas:

   ```json
   {
     "data": "2027-01-15",
     "titulo": "Novos verbetes do ramo 3",
     "itens": ["Incluído o verbete acervo híbrido.", "Nova redação da definição de dossiê."],
     "sugestoes": [12, 15]
   }
   ```

3. Regenere o site e atualize o banco com os comandos descritos no `README.md`, e envie as mudanças ao repositório.
4. Marque as sugestões atendidas como *Incorporada*, com a versão.
