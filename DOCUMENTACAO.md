# Documentação técnica

Este documento descreve como o aplicativo é construído, de onde vêm os dados e como mantê-lo. Para o uso do app e a instalação no celular, veja o [README.md](README.md). Para o fluxo de sugestões e os critérios terminológicos, veja o [CONTRIBUINDO.md](CONTRIBUINDO.md).

## Visão geral

O aplicativo é um site estático, publicado pelo GitHub Pages a partir da raiz do ramo `main`. Os apps de Android (Kotlin) e de iPhone (Swift) levam esse mesmo site dentro deles. Os dados ficam embutidos na própria página, que funciona sem internet. As sugestões dos usuários vão para o banco de dados do dicionário (PostgreSQL, hoje no plano gratuito do Supabase), que também guarda o dicionário, as versões e o histórico de cada verbete; veja [fonte/banco/LEIA-ME.md](fonte/banco/LEIA-ME.md). Sem o banco configurado, as sugestões são registradas como *Issues* deste repositório.

```
planilhas (.xlsx)  →  extract.py  →  fonte/dados.json  →  build_data.py  →  fonte/core.js
                                                                          →  data/ocorrencias.json
fonte/app_tpl.html + fonte/core.js + fonte/atualizacoes.json  →  build_site.py  →  index.html, sw.js, manifest.webmanifest
```

As planilhas são a fonte oficial do dicionário. Tudo o que está em `index.html`, `sw.js`, `manifest.webmanifest`, `fonte/core.js` e `data/ocorrencias.json` é gerado e não deve ser editado à mão.

## Estrutura do repositório

| Caminho | O que é | Editar à mão? |
|---|---|---|
| `index.html` | o app completo, com os dados principais embutidos | não (gerado) |
| `sw.js` | *service worker*: guarda o app para uso sem internet | não (gerado) |
| `manifest.webmanifest` | nome, cores e ícones para instalar na tela inicial | não (gerado) |
| `data/ocorrencias.json` | as 2.085 definições literais das resoluções, carregadas quando se abre a ficha de um termo | não (gerado) |
| `icons/` | ícones do app | gerados por `fonte/make_icons.py` |
| `fonte/app_tpl.html` | modelo do app: toda a aparência (CSS) e todo o comportamento (JavaScript) | **sim** |
| `fonte/atualizacoes.json` | registro interno das versões; o app mostra só a versão e a data atuais | **sim** |
| `fonte/notas_de_escopo.json` | notas de escopo, só para planilhas no formato anterior | **sim** |
| `fonte/equivalencias.json` | outras formas do nome dos verbetes, usadas nas resoluções | **sim** |
| `fonte/ajustes.json` | ajustes validados que ainda não estão na planilha: definições, árvore e encaminhamentos | **sim** |
| `fonte/extract.py` | lê as duas planilhas e grava `fonte/dados.json` | sim |
| `fonte/build_data.py` | transforma `dados.json` nos arquivos de dados do app | sim |
| `fonte/build_site.py` | monta o site na raiz do repositório | sim |
| `fonte/exportar_sugestoes.py` | exporta as sugestões incorporadas para CSV | sim |
| `fonte/exportar_arvore.py` | exporta a árvore de domínio do app para planilha | sim |
| `arvore/` | a árvore de domínio em planilha, uma por versão | não (gerado) |
| `fonte/make_icons.py` | desenha os ícones | sim |
| `fonte/core.js` | dados principais, em formato compacto | não (gerado) |
| `.github/ISSUE_TEMPLATE/` | formulários de sugestão para quem chega direto pelo GitHub | sim |
| `android/` | app para Android, em Kotlin | sim |
| `ios/` | app para iPhone, em Swift | sim |
| `.github/workflows/apps.yml` | compila os dois apps a cada atualização | sim |
| `.nojekyll` | avisa o GitHub Pages para publicar os arquivos como estão | não |

`fonte/dados.json` (intermediário, grande), `fonte/equipe.txt` (nomes da equipe, usados só para filtrar as anotações) e `sugestoes.csv` não são enviados ao repositório; estão no `.gitignore`. As planilhas também não ficam no repositório.

## Requisitos

- Python 3.
- `openpyxl`, para ler as planilhas (`pip install openpyxl`).
- `Pillow`, só para refazer os ícones (`pip install pillow`), com `python3 fonte/make_icons.py icons`.

O app em si não tem dependências nem etapa de compilação: é HTML, CSS e JavaScript puros. As fontes (Lora e Nunito Sans) vêm do Google Fonts; sem conexão, o app usa as fontes com e sem serifa do próprio aparelho.

## Como gerar o site

```
python3 fonte/extract.py <planilha de seleção e árvore>.xlsx <planilha de diagnóstico>.xlsx
```

```
python3 fonte/build_data.py
```

```
python3 fonte/build_site.py
```

- Mudou uma planilha: rode os três.
- Mudou só a aparência, um texto do app ou o `atualizacoes.json`: basta o terceiro.

Depois, envie as mudanças ao ramo `main`. O GitHub Pages publica sozinho em um ou dois minutos.

Para ver o resultado antes de publicar:

```
python3 -m http.server 8000
```

e abra `http://localhost:8000/` no navegador.

## Os dados

### Planilha de seleção de termos e árvore

| Aba | Uso no app |
|---|---|
| `Propostas de definição` (antes `Plan1`) | os verbetes do dicionário. Colunas, na ordem: termo, proposta de definição, definições recolhidas, fonte, classificação, outras denominações, nota de escopo, indicativo de gramática, termo em outras línguas, análise |
| `Árvore de domínio - ver 0.2` | a árvore de domínio (código, termo, ramo, classificação) |
| `Equilíbrio dos ramos`, `Linhas retiradas`, `Leia-me` | não são usadas no app: são material de trabalho |
| `Árvore de domínio -versao 0.1` | não é usada no app; serviu para conferir os códigos da versão 0.2 |

**Atenção aos códigos da árvore.** Na aba da árvore, o Excel converteu códigos em datas (`1.1` virou 01/01/2026, `2.3.1` virou uma data com ano). O `extract.py` reconstrói o código a partir do dia, do mês e, quando o formato da célula mostra ano, do ano. Para evitar o problema na origem, formate a coluna de códigos como **Texto** antes de digitar.

**Abas que podem faltar.** O `extract.py` só precisa da aba `Propostas de definição` (ou `Plan1`, nas planilhas anteriores) e da aba da árvore (achada pelo nome; se houver mais de uma versão, vale a mais recente). As demais abas da planilha de seleção não são lidas.

**Outras formas do nome.** Quando as resoluções do Conarq usam outra forma do nome de um verbete (por exemplo, "documento audiovisual" para o verbete *Documentação audiovisual*), registre-a em `fonte/equivalencias.json` (nome do verbete → lista das outras formas). A ficha de cada nome aponta para a outra, e o termo das resoluções passa a constar como verbete. O `build_data.py` para se o arquivo citar um verbete que não existe.

### Ajustes validados (`fonte/ajustes.json`)

Guarda o que a Câmara Técnica já validou e ainda não está nas planilhas. Tem quatro partes.

**`verbetes`**: troca o texto de um campo (`proposta`, `classificacao`, `outras`, `ver_tambem` ou `termo`). Cada item diz o verbete, o campo, o texto que estava na planilha (`de`) e o texto validado (`para`). O ajuste só vale enquanto a planilha trouxer o texto de `de`:

- se a planilha já traz o texto de `para`, o ajuste é ignorado;
- se a planilha traz outro texto, **vale a planilha**, e o `build_data.py` avisa que o ajuste não foi aplicado.

Assim, uma planilha nova nunca é sobrescrita por um ajuste antigo. Quando a planilha incorporar um ajuste, apague-o do arquivo.

**`verbetes_novos`**: acrescenta um verbete validado que a planilha ainda não traz (`termo`, `proposta`, `definicoes`, `fonte`, `classificacao`, `outras`, `nota`, `gramatica`). Quando a planilha passar a trazer o termo, vale a planilha, e o `build_data.py` avisa.

**`arvore`**: muda a árvore de domínio em relação à planilha.

- `renomear`: troca o nome de um nó.
- `incluir`: cria um nó, sob o nó indicado em `sob` (pelo nome) ou direto no ramo indicado em `ramo`.
- `mover`: muda um nó de lugar, com os seus subordinados (`sob` = nome do novo nó superior, ou `ramo` = número do ramo); com `classe`, muda também a classificação do nó.
- `retirar`: tira da árvore um nó que não é verbete nem tem subordinados.
- `remissivas`: liga um verbete que só remete a outro ao nó desse outro, sem criar nó novo (em `no` vai o nome do nó, ou dos nós).

A planilha de seleção na versão 0.4 já traz a árvore **0.4** e todos os ajustes anteriores; por isso essas listas estão vazias e só voltam a ser usadas quando houver decisão nova ainda não lançada na planilha. Depois delas os códigos são refeitos: os irmãos ficam em ordem alfabética e a numeração é contínua (os quatro sub-ramos do ramo 6 mantêm a ordem da planilha). Os códigos que o diagnóstico das resoluções traz são convertidos para a numeração nova.

**`diagnostico`**: anel, ramo e encaminhamento validados que diferem da planilha de diagnóstico ou fogem à regra geral (veja abaixo). Cada item pode ter `anel` (nuclear ou afim), `ramo` (número) e `encaminhamento`. Os números do *Início* e o gráfico por ramo são contados dos dados já ajustados.

**Classificação e relação.** Cada termo tem uma só classificação, a do ramo em que está (agente, coisa, processo, operação, instrumento ou método, propriedade); a remissiva tem a do termo para o qual remete. O `build_data.py` avisa quando a planilha traz outro valor. Tipo e parte não são classificação: a aba da árvore tem a coluna *Relação com o termo superior* (genérica ou partitiva), que o app mostra na árvore ("tipo", "parte") e na ficha ("tipo de …", "parte de …").

**Planilha de diagnóstico.** A partir da versão 0.4, a planilha de diagnóstico traz os códigos na numeração atual da árvore (coluna *Código na árvore 0.4*), segue os critérios do documento de Requisitos e Metodologia (aba *Critérios*) e tem a aba *Dicionário x Conarq* com uma linha por verbete. O `build_data.py` para se a planilha de seleção estiver na versão 0.4 e a de diagnóstico ainda trouxer a numeração antiga. As tabelas da aba *Síntese* são achadas pelo cabeçalho, e não pela posição.

**Todo verbete tem de estar na árvore.** Cada verbete precisa ser um nó da árvore ou uma remissiva ligada a um nó. Se a planilha trouxer um verbete sem posição, o `build_data.py` para, lista os que faltam e não grava nada. Para resolver, inclua o termo na aba da árvore ou registre-o em `arvore.incluir` ou `arvore.remissivas`.

**Conferências da geração.** O `extract.py` confere o cabeçalho de cada aba antes de ler as colunas: se uma coluna for incluída, retirada ou trocada, ele para e diz qual. O `build_data.py` para, sem gravar nada, quando um ajuste de `fonte/ajustes.json` não pode ser aplicado (por exemplo, um nome com erro de digitação em `retirar`, `remissivas` ou `diagnostico`), quando a árvore tem códigos ou nomes repetidos e quando um nó fica fora da numeração. Para gravar mesmo com avisos de ajuste: `python3 fonte/build_data.py --permitir-avisos`.

**Ver também.** As linhas "Ver também ..." escritas dentro da célula da proposta de definição saem do texto da definição e aparecem na ficha em campo próprio.

**Situação no dicionário e encaminhamento.** A planilha de diagnóstico foi feita com uma versão anterior do dicionário e da árvore. Ao gerar os dados, o termo das resoluções que corresponde a um verbete (pelo nome ou por uma das outras formas) recebe a situação "Verbete", o código do nó (para a remissiva, o do nó a que ela remete) e o encaminhamento pela regra do próprio diagnóstico: "Harmonizar" se as resoluções trazem definições distintas, "Cotejar com a norma" nos demais casos e "Anel afim" para termo do anel afim. As exceções validadas ficam em `ajustes.json`, parte `diagnostico`. Os números do *Início* que dependem do encaminhamento são contados dos dados já ajustados.

### Planilha de diagnóstico das resoluções

| Aba | Uso no app |
|---|---|
| `Resoluções` | as 60 resoluções examinadas (número, data, ementa, situação, anexo, ocorrências) |
| `Compilação` | cada definição encontrada, com o texto literal, o lugar no documento e os cinco indicadores formais |
| `Diagnóstico por termo` | um registro por termo: ramo, anel (nuclear ou afim), convergência das redações, situação no dicionário, encaminhamento |
| `Dicionário x Conarq` | liga os termos das resoluções aos nós da árvore |
| `Síntese` | números e gráficos do *Início* |
| `Leia-me` | não é usada no app |

### O que não é publicado

As planilhas guardam, junto com o conteúdo terminológico, anotações de trabalho da equipe. Elas não vão para o app nem para os arquivos do repositório. O `build_data.py` cuida disso:

| O que fica de fora | Como |
|---|---|
| Coluna *Análise* da `Plan1` (quem analisou cada verbete) | a coluna é gravada vazia |
| Assinaturas no meio das definições (`- Nome`, `(Nome)`, `Nome:`) e a marca `[Acrescentado]` | a função `sem_assinatura` tira só a assinatura e a marca; o texto da definição fica |
| Comentários da coluna *Nota de escopo* | só entra o que é contexto da definição (veja abaixo) |
| Observações da árvore e do diagnóstico, "conferência literal", terminologia "na planilha de origem" | as colunas são gravadas vazias |
| Abas `Equilíbrio dos ramos`, `Linhas retiradas` e os dois `Leia-me`; tabela "Outros indicadores" | não são lidas para o app |

As colunas esvaziadas continuam existindo, vazias, para que as posições das demais não mudem.

**Nota de escopo.** Na planilha de seleção na versão 0.4 (aba `Propostas de definição`), a coluna traz só a nota final, e é ela que o app publica. Nas planilhas anteriores (aba `Plan1`), a coluna misturava notas de escopo e comentários de trabalho; nesse caso entra no app:

1. o texto registrado em `fonte/notas_de_escopo.json` para o termo (a chave é o termo, escrito como na planilha); ou
2. na falta dele, todo parágrafo da célula que começa por `Nota de escopo:` ou por `Nota:`.

Os textos de `notas_de_escopo.json` foram redigidos a partir dos comentários da planilha, guardando o que é contexto da definição (uso do termo, abrangência, base legal, relação com outros termos) e deixando de fora nomes, propostas anteriores e decisões de trabalho. Para mudar uma nota, edite esse arquivo, ou escreva o parágrafo `Nota de escopo: ...` na planilha e apague a entrada do arquivo. Células que só têm comentário ficam sem nota no app.

**Trava.** Antes de gravar, o `build_data.py` procura em tudo o que será publicado os nomes da equipe e as marcas de trabalho (`MARCAS`). Os nomes ficam em `fonte/equipe.txt`, um por linha; esse arquivo é local e não vai para o repositório (sem ele, o script para e avisa). Se achar alguma, mostra onde e não grava nada. Na coluna *Fonte* os nomes são aceitos, porque ali são autores de obras citadas. Ao entrar alguém novo na equipe, acrescente o nome a esse arquivo.

### Formato de `fonte/core.js`

Um único objeto, `window.CORE`, com listas em formato compacto (cada registro é uma lista, na ordem fixa abaixo). Os índices estão declarados no começo do JavaScript de `fonte/app_tpl.html` (`A_`, `V_`, `R_`, `T_`).

| Chave | Conteúdo | Campos de cada registro |
|---|---|---|
| `ramos` | os 8 ramos | `{n, nome}` |
| `arvore` | 172 nós (8 ramos, 4 agrupamentos e 160 termos; com as 10 remissivas, 170 termos) | código, termo, ramo, classificação, relação com o termo superior |
| `verbetes` | 170 verbetes | as dez colunas da `Plan1`, na mesma ordem (a nota de escopo vem tratada e a análise vem vazia), mais as remissões "Ver também" |
| `resolucoes` | 60 resoluções | número, data, ementa, situação, anexo, (vazio), tem terminologia, ocorrências, onde, (vazio) |
| `termos` | 1.491 termos | termo, ramo, anel, ocorrências, nº de resoluções, resoluções, convergência, redações, DIBRATE, seleção, código na árvore, indicadores formais, encaminhamento, (vazio), prévia da definição |
| `cruz` | cruzamento dicionário × Conarq | |
| `kpis`, `graficos` | números e gráficos do *Início* | |
| `equiv` | outras formas do nome dos verbetes | nome do verbete (sem acentos nem maiúsculas) → lista das outras formas |
| `remete` | remissivas | nome do verbete → código do nó (ou dos nós) em que ele fica na árvore |
| `renumeracao` | códigos da árvore que mudaram | código na planilha → código atual |

`data/ocorrencias.json` traz uma lista por definição encontrada: termo, como aparece, definição, resolução, documento, local, tipo, anel, termo superordenado, os cinco indicadores formais (repete o termo, inicia por artigo ou verbo, mais de um período, contém exemplos, formulação negativa), extensão em palavras, (vazio), outras denominações, fonte citada, relações e (vazio) (índices `O_` no modelo). As posições marcadas como vazias eram anotações de trabalho.

## O aplicativo (`fonte/app_tpl.html`)

Um só arquivo, com três partes: o CSS, a estrutura mínima da página (barra superior, área principal, barra de abas) e o JavaScript.

### Aparência

- As cores são variáveis CSS definidas em `:root`, com um segundo conjunto para o tema escuro (seguindo a preferência do aparelho). A paleta é a "Noite e coral": anil profundo (`--brand`), coral (`--brand-2`), laranja-dourado (`--hi`), violeta (`--wine`) e turquesa (`--lime`), com contraste de texto de pelo menos 4,5:1 nos dois temas. As cores dos 8 ramos (`--r1` a `--r8`) são próprias e identificam o ramo de cada termo. Nada é quadrado: os números dos ramos, os ícones, os pontos das etiquetas e os botões de letra são círculos, e as formas decorativas da abertura, das fichas e dos verbetes são arcos de círculo (regras no fim do bloco de estilos, em "formas arredondadas"). O app não usa os logotipos das instituições.
- `--r1` a `--r8` são as cores dos oito ramos; `--s-nuc` e `--s-afi`, as dos anéis nuclear e afim nos gráficos.
- Duas famílias de letra: Lora, com serifa (títulos, termos, definições e números), e Nunito Sans (interface).
- As telas entram com uma animação curta ao navegar, e os botões respondem ao toque. Quem pede menos movimento nas configurações do aparelho não vê as animações.
- O botão **Sugerir** fica no topo de todas as telas, ao lado da busca. Na ficha de um termo, abre a sugestão de alteração daquele termo; na ficha de uma resolução, uma correção. O **Sobre** fica no fim do Início. No computador, o menu lateral traz as cinco telas e, abaixo, Buscar, Sugerir e Sobre.
- No celular, a navegação fica na barra inferior; em telas largas, vira uma barra lateral.

### Telas

| Endereço | Tela | Função no código |
|---|---|---|
| `#inicio` | Início: atalhos, ramos, números e gráficos do diagnóstico | `vInicio` |
| `#arvore` | Árvore de domínio | `vArvore` |
| `#dicionario` | Verbetes, com busca, filtro por classificação e índice alfabético | `vDicionario` |
| `#termos` | Termos definidos nas resoluções, com filtros | `vTermos` |
| `#resolucoes` | Resoluções do Conarq | `vResolucoes` |
| `#busca` | Busca em tudo | `vBusca` |
| `#sobre` | Sobre: instalação, o que é o app, o que ele traz, como ler e fontes principais | `vSobre` |
| `#sugerir` | Ficha de sugestão | `vSugerir`, `vSugRevisao` |
| (sem endereço) | Ficha de um termo e ficha de uma resolução, abertas por cima da tela atual | `vTermo`, `vRes` |

Cada tela é uma função que devolve HTML. `render()` redesenha a página; `go(tela)` troca de tela; `push(...)` abre uma ficha por cima e `back()` volta. Os cliques são tratados em um único lugar, pelos atributos `data-...` dos botões.

### Sugestões

A ficha de sugestão espelha as colunas da `Plan1` e a estrutura de verbete da ISO 10241-1.

- **Tipos:** novo termo, alteração de verbete, árvore e relações, correção. Os campos obrigatórios de cada tipo estão em `REQ`.
- **Conferência da definição** (`conferir`): aplica à definição digitada os critérios formais da ISO 704 / ABNT NBR 13789, que são os mesmos cinco indicadores do diagnóstico, mais um aviso de tamanho. São avisos; não impedem o envio. O resultado segue junto com a sugestão.
- **Aviso de termo existente** (`avisoTermo`): compara o termo com os verbetes, com os termos das resoluções e com a árvore.
- **Rascunho:** o que a pessoa escreve fica guardado no próprio aparelho (`localStorage`, chave `dta-sugestao`) até ela limpar a ficha.
- **Envio** (`enviarSugestao`): com o banco configurado (`window.BANCO`, gerado por `build_site.py` a partir de `fonte/banco/projeto.json`), o app chama a função `enviar_sugestao` do banco com a chave pública e mostra o número recebido. A ficha tem um campo-armadilha invisível contra robôs. Se o banco não responder, ou sem banco configurado, o app monta um título padronizado (`[Novo termo] acervo`) e um texto e abre a página de nova *Issue* do GitHub com os dois já preenchidos (`montarSugestao`). O e-mail nunca vai para o texto do GitHub, e o nome só vai se a pessoa autorizar.
- **Bloco de dados:** no fim do texto vai um comentário invisível, `<!-- dados: {...} -->`, com os campos da ficha em JSON. É dele que o `exportar_sugestoes.py` lê os campos, sem depender da formatação do texto.

O app não mostra as sugestões recebidas nem o histórico de atualizações: são de uso interno da Câmara Técnica, no banco de dados. Quem sugere vê só o número da sua sugestão, na confirmação do envio. O endereço antigo `#sugestoes` leva à ficha de sugestão.

O endereço do repositório que recebe as sugestões está em `REPO`, no começo de `fonte/build_site.py` e de `fonte/exportar_sugestoes.py`. Se o repositório mudar de nome ou de dono, altere nos dois.

### Uso sem internet

O `sw.js` guarda a página, os dados, os ícones e as fontes na primeira visita. A página é sempre buscada primeiro na rede, para que as atualizações cheguem, e vem do aparelho quando não há conexão. O envio de sugestões vai sempre pela rede; sem internet, o app avisa e oferece o caminho do GitHub. O nome do cache muda sozinho quando o conteúdo muda, o que faz os aparelhos baixarem a versão nova.

## Apps para Android e iPhone

Os dois apps mostram o mesmo conteúdo do site (`index.html`, `data/`, `icons/`), guardado dentro do próprio app. Por isso abrem sem internet e não precisam ser reescritos quando o dicionário muda: basta gerar o site e compilar de novo. O conteúdo reconhece que está dentro de um app pela marca `DTA-App` (variável `window.NATIVO`): nesse caso não mostra as instruções de instalação pelo navegador nem usa o `sw.js`.

| | Android | iPhone |
|---|---|---|
| Linguagem | Kotlin | Swift |
| Pasta | `android/` | `ios/` |
| Código | `app/src/main/java/.../MainActivity.kt` | `Terminologia/TerminologiaApp.swift`, `Terminologia/TelaWeb.swift` |
| De onde vem o conteúdo | copiado da raiz do repositório na compilação (tarefa `copiarConteudo`, em `app/build.gradle.kts`) | o projeto aponta para os arquivos da raiz do repositório (grupo *Conteudo*) |
| Identificador | `io.github.seanvogelcloud.terminologia` | o mesmo |
| Versão mínima | Android 7 | iOS 15 |

O que cada app faz além de mostrar o conteúdo: serve os arquivos por um endereço interno, sem sair do aparelho; abre no navegador os links de fora (o GitHub, para enviar e acompanhar sugestões); acompanha o tema claro ou escuro do aparelho. No Android, o botão Voltar volta uma tela dentro do app (função `window.appVoltar`, em `fonte/app_tpl.html`) e só sai na tela inicial.

**Compilação automática.** A cada mudança enviada ao ramo `main`, o GitHub compila os dois apps (`.github/workflows/apps.yml`, aba *Actions*). O arquivo de instalação do Android é publicado em *Releases*, na versão "Android (versão de teste)". O app do iPhone é só compilado, para conferir que o código está correto.

**Compilar no computador.**

Android (com o Android Studio instalado, ou só o Android SDK):

```
cd android
```

```
./gradlew assembleDebug
```

O arquivo sai em `android/app/build/outputs/apk/debug/app-debug.apk`.

iPhone: abra `ios/Terminologia.xcodeproj` no Xcode (em um Mac) e escolha *Product › Run*.

**Limites da versão de teste do Android.** O `.apk` é assinado com uma chave de teste, criada a cada compilação. Por isso, para instalar uma versão mais nova é preciso desinstalar a anterior, e o celular pede permissão para instalar apps de fora da loja.

**Para publicar nas lojas.**

- *Google Play:* conta de desenvolvedor do Google (taxa única); criar a chave de assinatura definitiva e gerar o pacote com `./gradlew bundleRelease`.
- *App Store:* conta de desenvolvedor da Apple (anual) e um Mac com Xcode; informar a equipe em *Signing & Capabilities* e enviar por *Product › Archive*.
- O identificador `io.github.seanvogelcloud.terminologia` pode ser trocado antes da primeira publicação (por exemplo, por um do domínio da instituição). Depois de publicado, não muda mais.
- A versão dos apps acompanha a do `fonte/atualizacoes.json`. A cada versão nova, mude `versionName` e aumente `versionCode` (Android, em `app/build.gradle.kts`) e mude *Version* e aumente *Build* (iPhone, no Xcode; no arquivo do projeto são `MARKETING_VERSION` e `CURRENT_PROJECT_VERSION`).

Os ícones dos dois apps são gerados pelo mesmo `python3 fonte/make_icons.py icons`. O ícone é o monograma DTA (Dicionário de Terminologia Arquivística), em branco e laranja-dourado sobre anil; as letras são da fonte Lora, e os contornos estão guardados no próprio script. O nome mostrado ao salvar o app está em `fonte/build_site.py` (site), em `android/app/src/main/res/values/strings.xml` e, no iPhone, em *Display Name* do projeto.

## Exportar a árvore

```
python3 fonte/exportar_arvore.py 0.4
```

Grava `arvore/Arvore_de_dominio_versao_0.4.xlsx` com a árvore que está no app: código, termo, ramo, classificação, o código que o termo tem na numeração do diagnóstico, quando é outro, e as remissivas de cada nó, mais as abas *Remissivas* e *Mudanças*. O número é a versão da árvore (não a do app). Os códigos saem como texto, para o Excel não os converter em datas. Rode depois do `build_data.py`, sempre que a árvore mudar.

## Histórico de atualizações

`fonte/atualizacoes.json` é uma lista; cada entrada tem `data` (AAAA-MM-DD), `titulo`, `itens` (lista de frases) e `sugestoes` (números das *Issues* atendidas), e pode ter `versao` (por exemplo, `"0.4"`). É um registro interno: o app não mostra o histórico. A versão e a data da entrada mais recente são a versão do aplicativo e aparecem na tela *Sobre* (`window.VERSAO`, gerado por `build_site.py`). A ordem no arquivo não importa. O `atualizar_banco.py` também registra as versões no banco, na tabela `versoes`, que não é pública.

## Exportar as sugestões

```
python3 fonte/exportar_sugestoes.py
```

Grava `sugestoes.csv` com as sugestões incorporadas (separado por ponto e vírgula, pronto para abrir no Excel). Opções: `--todas` inclui as que estão em análise; `--saida arquivo.csv` muda o nome do arquivo; `--arquivo issues.json` lê de um arquivo em vez de consultar o GitHub. As primeiras colunas seguem a ordem da `Plan1`. Sugestões feitas direto pelos formulários do GitHub não têm o bloco de dados e saem com o texto inteiro na última coluna.

## Conferências antes de publicar

- Abrir o site localmente no celular (ou com a largura de um celular) e no computador, nos temas claro e escuro.
- Abrir a ficha de alguns termos e de uma resolução; conferir a busca.
- Na ficha de sugestão, testar uma definição boa e uma com problemas, e conferir o texto na tela de revisão.
- Conferir que nenhuma tela rola para os lados no celular.

## Publicação

O GitHub Pages está configurado em *Settings › Pages*, com origem no ramo `main`, pasta raiz. Endereço: https://seanvogel01.github.io/dicionario-terminologia-arquivistica/
