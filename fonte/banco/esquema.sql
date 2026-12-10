-- Banco de dados do Dicionário de Terminologia Arquivística (PostgreSQL)
--
-- Guarda o dicionário (verbetes, árvore de domínio, remissivas), o diagnóstico da terminologia nas
-- resoluções do Conarq, as versões publicadas, o histórico de cada verbete e as sugestões da comunidade.
-- Pode ser executado mais de uma vez: cria o que falta e não apaga dados.
--
-- Acesso público (o site, com a chave pública):
--   - lê o dicionário e o diagnóstico, que já são publicados no app;
--   - envia sugestões pela função enviar_sugestao;
--   - não lê as sugestões, as versões nem o histórico, e não altera nem apaga nada.
-- As sugestões, as decisões, as versões e o histórico são de uso interno da Câmara Técnica, pelo painel do banco.

-- ------------------------------------------------------------------ dicionário
create table if not exists ramos (
  n     text primary key,
  nome  text not null
);

create table if not exists nos_arvore (
  codigo   text primary key,                 -- notação decimal: 4.26.1
  termo    text not null,
  ramo     text not null references ramos(n),
  classe   text not null default '',          -- categoria: Agente, Coisa, Processo, Operação, Instrumento, Método, Propriedade, Agrupamento
  relacao  text not null default '',          -- com o termo superior: genérica, partitiva ou vazio
  pai      text,                              -- código do nó superior (vazio no ramo)
  ordem    integer not null                   -- posição na árvore, para listar em ordem
);

create table if not exists verbetes (
  termo           text primary key,
  proposta        text not null default '',
  definicoes      text not null default '',
  fonte           text not null default '',
  classificacao   text not null default '',
  outras          text not null default '',   -- outras denominações
  nota_escopo     text not null default '',
  gramatica       text not null default '',
  linguas         text not null default '',   -- termo em outras línguas
  ver_tambem      text not null default '',
  codigo_arvore   text                        -- nó próprio; a remissiva fica em remissivas
);

create table if not exists remissivas (
  termo    text not null,                     -- verbete que remete
  destino  text not null,                     -- código do nó para o qual remete
  primary key (termo, destino)
);

-- ------------------------------------------------------------------ diagnóstico das resoluções do Conarq
create table if not exists resolucoes (
  numero       text primary key,
  data         text not null default '',
  ementa       text not null default '',
  situacao     text not null default '',
  anexo        text not null default '',
  terminologia text not null default '',
  ocorrencias  integer not null default 0,
  onde         text not null default ''
);

create table if not exists termos_diagnostico (
  termo             text primary key,
  ramo              text not null default '',
  anel              text not null default '',
  ocorrencias       integer not null default 0,
  n_resolucoes      integer not null default 0,
  resolucoes        text not null default '',
  convergencia      text not null default '',
  redacoes          integer not null default 0,
  dibrate           text not null default '',
  situacao          text not null default '',   -- Verbete ou Não consta
  codigo_arvore     text not null default '',
  indicador_formal  integer not null default 0,
  encaminhamento    text not null default ''
);

create table if not exists ocorrencias (
  n               integer primary key,          -- ordem da transcrição
  termo           text not null,
  como_consta     text not null default '',
  definicao       text not null default '',
  resolucao       text not null default '',
  documento       text not null default '',
  local           text not null default '',
  tipo            text not null default '',
  anel            text not null default '',
  superordenado   text not null default '',
  repete_termo    smallint not null default 0,
  artigo_ou_verbo smallint not null default 0,
  mais_periodos   smallint not null default 0,
  exemplos        smallint not null default 0,
  negativa        smallint not null default 0,
  extensao        integer not null default 0,
  outras          text not null default '',
  fonte_citada    text not null default '',
  relacao         text not null default ''
);

-- ------------------------------------------------------------------ versões e histórico
create table if not exists versoes (
  app        text primary key,                  -- versão do app: 0.6.8
  arvore     text not null default '',          -- versão da árvore de domínio: 0.4
  data       date,
  titulo     text not null default '',
  itens      text[] not null default '{}',
  carregada  timestamptz not null default now()
);

create table if not exists historico_verbetes (
  id         bigint generated always as identity primary key,
  verbete    text not null,
  campo      text not null,                     -- termo, proposta, fonte, classificação... ou "verbete" (incluído/retirado)
  antes      text,
  depois     text,
  versao     text references versoes(app),
  sugestao   bigint,                            -- sugestão que motivou a mudança, quando houver
  registrado timestamptz not null default now()
);
create index if not exists historico_verbetes_verbete on historico_verbetes (verbete);

-- ------------------------------------------------------------------ sugestões da comunidade
create table if not exists sugestoes (
  id            bigint generated always as identity primary key,
  criada_em     timestamptz not null default now(),
  tipo          text not null check (tipo in ('novo', 'alterar', 'arvore', 'correcao')),
  termo         text not null check (char_length(termo) between 1 and 200),
  dados         jsonb not null default '{}' check (pg_column_size(dados) <= 30000),  -- campos da ficha
  nome          text not null default '' check (char_length(nome) <= 200),
  instituicao   text not null default '' check (char_length(instituicao) <= 200),
  email         text not null default '' check (char_length(email) <= 200),        -- nunca é público
  mostrar_nome  boolean not null default false,                                     -- reservado; as sugestões não são publicadas
  origem        text not null default 'app',                                         -- app ou github
  github        integer,                                                             -- número no GitHub, se veio de lá
  -- preenchidos pela Câmara Técnica
  situacao      text not null default 'Em análise'
                check (situacao in ('Em análise', 'Incorporada', 'Não acolhida', 'Duplicada', 'Encerrada')),
  decisao       text not null default '',       -- justificativa da decisão
  decidida_em   date,
  verbete       text not null default '',       -- verbete a que se refere a decisão
  versao        text not null default '',       -- versão do app em que foi incorporada
  oculta        boolean not null default false  -- spam ou conteúdo impróprio
);
create unique index if not exists sugestoes_github on sugestoes (github) where github is not null;
-- "Encerrada": sugestão antiga do GitHub fechada sem motivo registrado
alter table sugestoes drop constraint if exists sugestoes_situacao_check;
alter table sugestoes add constraint sugestoes_situacao_check
  check (situacao in ('Em análise', 'Incorporada', 'Não acolhida', 'Duplicada', 'Encerrada'));
-- marca de quem enviou, para o freio por pessoa: é um resumo cifrado do endereço de internet, não o endereço
alter table sugestoes add column if not exists remetente text not null default '';
create index if not exists sugestoes_remetente on sugestoes (remetente, criada_em);
-- sal do resumo cifrado (só o banco lê; criado uma vez)
create table if not exists sal (valor text not null);
insert into sal (valor) select md5(random()::text || clock_timestamp()::text) where not exists (select 1 from sal);

-- a data da decisão é preenchida sozinha quando a situação deixa de ser "Em análise"
create or replace function marcar_decisao() returns trigger language plpgsql as $$
begin
  if new.situacao <> 'Em análise' and new.decidida_em is null then new.decidida_em := current_date; end if;
  if new.situacao = 'Em análise' then new.decidida_em := null; end if;
  return new;
end $$;
drop trigger if exists sugestoes_decisao on sugestoes;
create trigger sugestoes_decisao before insert or update of situacao on sugestoes
  for each row execute function marcar_decisao();

-- envio de sugestão pelo site: valida, descarta robôs e devolve o número da sugestão
create or replace function enviar_sugestao(
  tipo text, termo text, dados jsonb default '{}', nome text default '', instituicao text default '',
  email text default '', mostrar_nome boolean default false, confirmacao text default ''
) returns bigint
language plpgsql security definer set search_path = public as $$
declare novo bigint; cab jsonb; ip text; quem text := '';
begin
  -- campo-armadilha: invisível para as pessoas; se vier preenchido, é robô (o app avisa que não foi enviado)
  if coalesce(confirmacao, '') <> '' then return 0; end if;
  if tipo not in ('novo', 'alterar', 'arvore', 'correcao') then raise exception 'tipo de sugestão inválido'; end if;
  if char_length(btrim(coalesce(termo, ''))) = 0 then raise exception 'falta o termo'; end if;
  if char_length(btrim(termo)) > 200 then raise exception 'o termo passa de 200 caracteres'; end if;
  if jsonb_typeof(coalesce(dados, '{}')) <> 'object' then raise exception 'dados inválidos'; end if;
  if octet_length(coalesce(dados, '{}')::text) > 20000 then raise exception 'a sugestão é longa demais'; end if;
  if char_length(coalesce(nome, '')) > 200 or char_length(coalesce(instituicao, '')) > 200 or char_length(coalesce(email, '')) > 200
    then raise exception 'nome, instituição ou e-mail longo demais'; end if;
  if coalesce(email, '') <> '' and email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' then raise exception 'e-mail inválido'; end if;
  -- um envio por vez, para a contagem abaixo não ser furada por envios simultâneos
  perform pg_advisory_xact_lock(hashtext('enviar_sugestao'));
  -- freio por pessoa: no máximo 5 sugestões a cada 10 minutos do mesmo endereço de internet
  begin cab := nullif(current_setting('request.headers', true), '')::jsonb; exception when others then cab := null; end;
  ip := btrim(split_part(coalesce(cab->>'cf-connecting-ip', cab->>'x-forwarded-for', cab->>'x-real-ip', ''), ',', 1));
  if ip <> '' then
    quem := md5(ip || (select valor from sal limit 1));
    if (select count(*) from sugestoes s where s.remetente = quem and s.criada_em > now() - interval '10 minutes') >= 5 then
      raise exception 'muitas sugestões em pouco tempo; tente de novo daqui a alguns minutos';
    end if;
  end if;
  -- freio geral contra envio em massa
  if (select count(*) from sugestoes s where s.criada_em > now() - interval '10 minutes') >= 100 then
    raise exception 'muitas sugestões em pouco tempo; tente de novo daqui a alguns minutos';
  end if;
  insert into sugestoes (tipo, termo, dados, nome, instituicao, email, mostrar_nome, remetente)
  values (tipo, btrim(termo), coalesce(dados, '{}') - 'nome' - 'inst' - 'email',
          btrim(coalesce(nome, '')), btrim(coalesce(instituicao, '')), btrim(coalesce(email, '')), coalesce(mostrar_nome, false), quem)
  returning id into novo;
  return novo;
end $$;

-- as sugestões não são publicadas: só a Câmara Técnica as lê, pelo painel do banco
drop view if exists sugestoes_publicas;

-- ------------------------------------------------------------------ carga a partir das planilhas
-- As tabelas carga_* recebem os dados novos; aplicar_carga compara com o que está publicado,
-- registra no histórico o que mudou nos verbetes e troca o conteúdo, tudo de uma vez.
create table if not exists carga_ramos (like ramos);
create table if not exists carga_nos_arvore (like nos_arvore);
create table if not exists carga_verbetes (like verbetes);
create table if not exists carga_remissivas (like remissivas);
create table if not exists carga_resolucoes (like resolucoes);
create table if not exists carga_termos_diagnostico (like termos_diagnostico);
create table if not exists carga_ocorrencias (like ocorrencias);

create or replace function aplicar_carga(p_versao text) returns jsonb
language plpgsql set search_path = public as $$
declare mudancas integer;
begin
  if not exists (select 1 from versoes where app = p_versao) then raise exception 'versão % não registrada', p_versao; end if;
  -- carga vazia apagaria o que está publicado
  if not exists (select 1 from carga_verbetes) or not exists (select 1 from carga_nos_arvore) then
    raise exception 'carga vazia: rode atualizar_banco.py para preencher as tabelas carga_* antes';
  end if;
  -- histórico: só quando já havia verbetes (a primeira carga é o ponto de partida)
  if exists (select 1 from verbetes) then
    insert into historico_verbetes (verbete, campo, antes, depois, versao)
    select coalesce(n.termo, a.termo), c.campo, c.antes, c.depois, p_versao
    from verbetes a full join carga_verbetes n on n.termo = a.termo
    cross join lateral (values
      ('verbete',       case when a.termo is null then null else 'no dicionário' end, case when n.termo is null then null else 'no dicionário' end),
      ('proposta',      a.proposta, n.proposta), ('definicoes', a.definicoes, n.definicoes), ('fonte', a.fonte, n.fonte),
      ('classificacao', a.classificacao, n.classificacao), ('outras', a.outras, n.outras), ('nota_escopo', a.nota_escopo, n.nota_escopo),
      ('gramatica',     a.gramatica, n.gramatica), ('linguas', a.linguas, n.linguas), ('ver_tambem', a.ver_tambem, n.ver_tambem),
      ('codigo_arvore', a.codigo_arvore, n.codigo_arvore)
    ) as c(campo, antes, depois)
    where c.antes is distinct from c.depois
      and (c.campo = 'verbete' or (a.termo is not null and n.termo is not null));
    get diagnostics mudancas = row_count;
  else
    mudancas := 0;
  end if;
  truncate ocorrencias, termos_diagnostico, resolucoes, remissivas, verbetes, nos_arvore;
  delete from ramos;
  insert into ramos select * from carga_ramos;
  insert into nos_arvore select * from carga_nos_arvore;
  insert into verbetes select * from carga_verbetes;
  insert into remissivas select * from carga_remissivas;
  insert into resolucoes select * from carga_resolucoes;
  insert into termos_diagnostico select * from carga_termos_diagnostico;
  insert into ocorrencias select * from carga_ocorrencias;
  truncate carga_ramos, carga_nos_arvore, carga_verbetes, carga_remissivas, carga_resolucoes, carga_termos_diagnostico, carga_ocorrencias;
  return jsonb_build_object('versao', p_versao, 'mudancas_no_historico', mudancas,
    'verbetes', (select count(*) from verbetes), 'nos', (select count(*) from nos_arvore),
    'remissivas', (select count(distinct termo) from remissivas), 'termos', (select count(*) from termos_diagnostico),
    'ocorrencias', (select count(*) from ocorrencias), 'resolucoes', (select count(*) from resolucoes));
end $$;

-- ------------------------------------------------------------------ permissões
-- Tudo fechado para o público; depois, abre-se só o necessário.
alter table ramos enable row level security;
alter table nos_arvore enable row level security;
alter table verbetes enable row level security;
alter table remissivas enable row level security;
alter table resolucoes enable row level security;
alter table termos_diagnostico enable row level security;
alter table ocorrencias enable row level security;
alter table versoes enable row level security;
alter table historico_verbetes enable row level security;
alter table sugestoes enable row level security;
alter table sal enable row level security;
alter table carga_ramos enable row level security;
alter table carga_nos_arvore enable row level security;
alter table carga_verbetes enable row level security;
alter table carga_remissivas enable row level security;
alter table carga_resolucoes enable row level security;
alter table carga_termos_diagnostico enable row level security;
alter table carga_ocorrencias enable row level security;

do $$
declare papel text;
begin
  foreach papel in array array['anon', 'authenticated'] loop
    if exists (select 1 from pg_roles where rolname = papel) then
      execute format('revoke all on all tables in schema public from %I', papel);
      execute format('revoke all on all functions in schema public from %I', papel);
      execute format('revoke all on all sequences in schema public from %I', papel);
      -- o que for criado depois (pelo painel, por exemplo) também nasce fechado para o público
      execute format('alter default privileges for role postgres in schema public revoke all on tables from %I', papel);
      execute format('alter default privileges for role postgres in schema public revoke all on functions from %I', papel);
      execute format('alter default privileges for role postgres in schema public revoke all on sequences from %I', papel);
      execute format('grant select on ramos, nos_arvore, verbetes, remissivas, resolucoes, termos_diagnostico, ocorrencias to %I', papel);
      execute format('grant execute on function enviar_sugestao(text, text, jsonb, text, text, text, boolean, text) to %I', papel);
    end if;
  end loop;
end $$;
revoke all on function enviar_sugestao(text, text, jsonb, text, text, text, boolean, text) from public;
revoke all on function aplicar_carga(text) from public;
alter default privileges for role postgres in schema public revoke execute on functions from public;

-- leitura pública só do que o app já publica (sugestões, versões e histórico não têm política: ninguém de fora os lê)
do $$
declare t text;
begin
  foreach t in array array['ramos', 'nos_arvore', 'verbetes', 'remissivas', 'resolucoes', 'termos_diagnostico', 'ocorrencias'] loop
    execute format('drop policy if exists leitura_publica on %I', t);
    execute format('create policy leitura_publica on %I for select using (true)', t);
  end loop;
end $$;
drop policy if exists leitura_publica on versoes;
drop policy if exists leitura_publica on historico_verbetes;
