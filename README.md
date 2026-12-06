# Dicionário de Terminologia Arquivística (ver 0.6.9)

Aplicativo desenvolvido pela **Câmara Técnica de Terminologia Arquivística**, para celular (Android e iPhone) e computador. Reúne:

- a **árvore de domínio** da Arquivologia (versão 0.4, 170 termos em 8 ramos), também em [planilha](arvore/Arvore_de_dominio_versao_0.4.xlsx);
- o **dicionário em construção** (170 verbetes);
- o **diagnóstico da terminologia nas resoluções do Conarq** (60 resoluções, 2.085 ocorrências, 1.491 termos);
- uma **ficha de sugestão**, para propor termos, alterações e correções, e o **histórico de atualizações** do dicionário.

## Como usar

Abra **https://seanvogel01.github.io/dicionario-terminologia-arquivistica/** no celular.

- **iPhone:** no Safari, toque em Compartilhar › *Adicionar à Tela de Início*.
- **Android:** no Chrome, toque no menu ⋮ › *Instalar app* (ou *Adicionar à tela inicial*).

Depois de instalado, o app abre em tela cheia e funciona sem internet.

### Apps para Android e iPhone

Além do site, o repositório traz o app em versão própria para cada sistema, com o mesmo conteúdo:

- **Android**, escrito em Kotlin (pasta `android/`). O arquivo de instalação (`.apk`) da versão de teste fica em [Releases](https://github.com/seanvogel01/dicionario-terminologia-arquivistica/releases): baixe no celular e toque nele para instalar.
- **iPhone**, escrito em Swift (pasta `ios/`). Para instalar em um iPhone ou publicar na App Store é preciso uma conta de desenvolvedor da Apple; o projeto está pronto para isso.

Os detalhes estão em [DOCUMENTACAO.md](DOCUMENTACAO.md#apps-para-android-e-iphone).

## O que há no app

| Tela | O que mostra |
|---|---|
| Início | atalhos, os oito ramos e os números do diagnóstico em gráficos |
| Árvore | a árvore de domínio, ramo por ramo |
| Dicionário | os verbetes, com busca, filtro e índice alfabético |
| Termos | os termos definidos nas resoluções, com filtros por ramo, anel e encaminhamento |
| Resoluções | as resoluções examinadas e os termos que cada uma define |
| Ficha do termo | posição na árvore, verbete, situação no diagnóstico e todas as definições encontradas |
| Sugerir | ficha de sugestão, com conferência da redação da definição |
| Sugestões e atualizações | as sugestões recebidas, a situação de cada uma e o que mudou no dicionário |

## Como sugerir

No app, toque em **Sugerir um termo** (no Início, na ficha de um termo ou depois de uma busca sem resultado). A ficha de sugestão confere a redação da definição pelos critérios da ISO 704 / ABNT NBR 13789 e envia a proposta direto ao banco de dados do dicionário, sem que seja preciso ter conta em algum serviço. A Câmara Técnica a analisa e registra a decisão, que aparece no próprio app, na lista de sugestões recebidas, junto com o histórico de atualizações. Se o banco não responder, o app oferece o envio pelas *Issues* deste repositório.

O fluxo completo e os critérios terminológicos estão em [CONTRIBUINDO.md](CONTRIBUINDO.md).

## Documentação

| Documento | Para quê |
|---|---|
| [CONTRIBUINDO.md](CONTRIBUINDO.md) | como sugerir, critérios terminológicos, como a Câmara Técnica analisa e encerra as sugestões |
| [DOCUMENTACAO.md](DOCUMENTACAO.md) | como o app é construído, formato dos dados, como gerar e publicar o site |

## Origem dos dados

Duas planilhas de trabalho da Câmara Técnica: a de seleção de termos e árvore de domínio, e a de diagnóstico da terminologia nas resoluções do Conarq.
O app publica o conteúdo terminológico dessas planilhas; as anotações internas de trabalho não são publicadas (veja a [documentação](DOCUMENTACAO.md#o-que-não-é-publicado)).
Na aba *Árvore de domínio – ver 0.2*, o Excel havia convertido os códigos em datas (por exemplo, `1.1` virou 01/01/2026);
os códigos foram reconstruídos e conferidos com a versão 0.1 e com a aba *Dicionário x Conarq*.

## Arquivos

| Caminho | O que é |
|---|---|
| `index.html` | o app, com os dados principais embutidos |
| `data/ocorrencias.json` | as definições literais das resoluções (carregadas sob demanda) |
| `sw.js`, `manifest.webmanifest`, `icons/` | instalação na tela inicial e uso sem internet |
| `fonte/` | modelo do app e scripts usados para gerar o site a partir das planilhas |
| `fonte/atualizacoes.json` | histórico de atualizações mostrado no app |
| `fonte/notas_de_escopo.json` | notas de escopo, só para planilhas no formato anterior |
| `fonte/equivalencias.json` | outras formas do nome dos verbetes, usadas nas resoluções |
| `fonte/ajustes.json` | ajustes validados que ainda não estão na planilha: definições, árvore e encaminhamentos |
| `android/` | app para Android, em Kotlin |
| `ios/` | app para iPhone, em Swift |
| `.github/workflows/apps.yml` | compila os dois apps a cada atualização |
| `fonte/exportar_sugestoes.py` | exporta as sugestões incorporadas para colar na planilha |
| `fonte/banco/` | banco de dados do dicionário: esquema, carga a partir das planilhas e guia ([LEIA-ME](fonte/banco/LEIA-ME.md)) |
| `.github/workflows/banco.yml` | leitura semanal que mantém o banco ativo |
| `arvore/` | a árvore de domínio em planilha (versão 0.4; a 0.3 fica para consulta), gerada por `fonte/exportar_arvore.py` |
| `.github/ISSUE_TEMPLATE/` | modelos de sugestão para quem chega direto pelo GitHub |

Para regenerar o site:

1. `python3 fonte/extract.py <planilha de seleção e árvore>.xlsx <planilha de diagnóstico>.xlsx` (lê as planilhas e grava `fonte/dados.json`)
2. `python3 fonte/build_data.py` (gera `fonte/core.js` e `data/ocorrencias.json`)
3. `python3 fonte/build_site.py` (monta `index.html`, `sw.js` e `manifest.webmanifest`)
4. `python3 fonte/banco/atualizar_banco.py` (leva ao banco de dados o que foi publicado e registra no histórico o que mudou em cada verbete)

Os passos 1, 2 e 4 só são necessários quando as planilhas mudam; para mudanças na aparência basta o passo 3.

Os detalhes estão em [DOCUMENTACAO.md](DOCUMENTACAO.md).

## Licença dos dados

Os dados do dicionário (árvore de domínio, verbetes e diagnóstico) são publicados sob a licença Creative Commons Atribuição-SemDerivações 3.0 (CC BY-ND 3.0), a mesma do portal do Conarq. Podem ser reproduzidos, com indicação da fonte. A adaptação e a incorporação em outros vocabulários dependem de autorização do Conarq.

## Autoria

Aplicativo desenvolvido pela **Câmara Técnica de Terminologia Arquivística**. Repositório mantido por [seanvogel01](https://github.com/seanvogel01).
