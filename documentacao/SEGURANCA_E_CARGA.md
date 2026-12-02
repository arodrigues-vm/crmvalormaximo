# F5-02 — Segurança, acessos e carga

Relatório da F5-02 (Plano V1.0, cap. 29; AT-01 a AT-15). Só dados fictícios. A capacidade **não** fica garantida por
estes números: têm de ser repetidos na VPS (F5-03), com o mesmo comando.

## 1. Acessos e segurança (testes automáticos)

| Cenário | Como se verifica | Resultado |
|---|---|---|
| Nenhuma rota da API dá dados sem sessão | `core/tests/test_seguranca_global.py`: percorre **todas** as rotas (≈1 000) com GET, POST, PATCH e DELETE sem sessão; só 7 rotas públicas aprovadas (entrar, recuperar palavra-passe, verificação em dois passos, CSRF, saúde, avisos do Brevo com código) | Aprovado |
| Os erros não mostram detalhes internos | O mesmo teste procura «Traceback» em todas as respostas | Aprovado |
| Defesas de produção | Cookies `Secure`/`HttpOnly`/`SameSite`, HSTS configurável, `nosniff`, `X-Frame-Options: DENY`, permissão por omissão «autenticado», transação por pedido | Aprovado |
| Âmbitos (Consultor só vê o seu, Responsável a equipa) | Testes de cada módulo (`test_permissoes.py`, `…/tests/test_api.py`: ficha alheia → 404, criar sem permissão → 403) | Aprovado |
| Exportações, PDFs e relatórios | `relatorios/tests/test_api.py` (sem permissão de exportar → 403; só registos visíveis; ficha PDF de imóvel alheio → 404) | Aprovado |
| Conflitos de edição | Todos os módulos gravam com `versao`: gravação sobre versão antiga → 409 | Aprovado |
| Administradores com verificação em dois passos | Sem a configurar, a API recusa (403 `mfa_configuracao_obrigatoria`) — confirmado no ensaio de carga | Aprovado |
| Importação | Prévia não grava; confirmação expressa; módulo de permissões próprio | Aprovado |
| Anexos (Documentos) | O módulo Documentos ainda não existe | Por fazer quando existir |

Zero falhas críticas encontradas.

## 2. Ensaio de carga

Comando (nunca corre em produção):

```bash
python manage.py ensaio_carga --gerar 20000
python manage.py ensaio_carga --medir --saida resultado.md
python manage.py ensaio_carga --limpar --sim
```

Base de dados separada (`crm_carga`), 20 000 entidades com telefone, 10 000 imóveis com proprietário, 5 000
oportunidades, 5 000 procuras, 4 000 tarefas. Ambiente de desenvolvimento (não é a VPS). Mediana de 5 pedidos,
medido com um Administrador (vê tudo: o caso mais pesado). O comando passou depois a usar um utilizador próprio
de ensaio (perfil Responsável, dono dos dados do ensaio), para não tocar na verificação em dois passos.

- Entidades: 20000 · Imóveis: 10000 · Procuras: 5000
- Base de dados: 82 MB · memória máxima deste processo: 172 MB
- 5 repetições por pedido (a primeira inclui o aquecimento).

| Pedido | Mediana (ms) | Pior (ms) | Consultas à BD | Resposta (KB) | Estado |
|---|---:|---:|---:|---:|---|
| Entidades: lista (1.ª página) | 113 | 186 | 13 | 7 | 200 |
| Entidades: pesquisa por nome | 279 | 333 | 13 | 3 | 200 |
| Entidades: pesquisa por telefone | 70 | 71 | 10 | 0 | 200 |
| Imóveis: lista | 73 | 82 | 15 | 10 | 200 |
| Oportunidades: lista | 71 | 101 | 17 | 9 | 200 |
| Procuras: lista | 143 | 155 | 21 | 9 | 200 |
| Tarefas: lista | 67 | 84 | 23 | 12 | 200 |
| Dashboard: o meu dia | 75 | 81 | 44 | 4 | 200 |
| Dashboard: contadores | 116 | 125 | 112 | 1 | 200 |
| Estatísticas | 154 | 265 | 127 | 4 | 200 |
| Estatísticas da angariação | 43 | 52 | 30 | 1 | 200 |
| Procura: imóveis compatíveis | 566 | 814 | 27 | 34 | 200 |
| Entidade: ficha | 35 | 41 | 23 | 2 | 200 |

**Melhorias feitas durante o ensaio:** a lista de Imóveis passou de **1 169 ms para 73 ms** e a de Oportunidades de
**371 ms para 71 ms** (a lista deixou de juntar as ~28 listas da ficha; índices novos pela ordem das listas em
Imóveis, Oportunidades, Procuras e Entidades).

**Observações:**
- A pesquisa de imóveis compatíveis com uma procura avalia todos os imóveis disponíveis (≈0,6 s com 10 000): aceitável;
  se a carteira crescer muito, passa a pré-filtrar na base de dados.
- A pesquisa de entidades por nome (sem acentos, em qualquer parte do nome) ≈0,3 s com 20 000 entidades.
- Todas as listas são paginadas (25 por página): o tamanho da resposta não cresce com o número de registos.
- Importação: 2 100 entidades em ≈3 minutos (prévia + importação), por blocos de 100 linhas.

## 3. Ensaio na VPS (F5-03, 02/12/2026)

`infra/ensaio-carga-vps.sh` (base separada, apagada no fim), utilizador de ensaio **Responsável** (o caso real de um
consultor: só vê os seus registos e os partilhados).

| Pedido | VPS (ms, antes das melhorias) | Desenvolvimento como Responsável: antes → depois (ms) |
|---|---:|---:|
| Entidades: lista | 841 | 316 → 70 |
| Entidades: pesquisa por nome | 566 | 343 → 260 |
| Imóveis: lista | 280 | 210 → 76 |
| Oportunidades: lista | 717 | 237 → 83 |
| Procuras: lista | 735 | 188 → 114 |
| Entidade: ficha | 679 | 118 → 44 |
| Procura: imóveis compatíveis | 1 393 | 923 → 396 |

**Memória da VPS durante o ensaio:** máximo **1 083 MB de 1 855 MB**. **Decisão: os 2 GB chegam; não é preciso passar a
4 GB** (reavaliar se a carteira crescer muito).

**Melhorias feitas a partir deste ensaio:**
- Âmbito «os meus e os partilhados comigo»: a regra passou a usar uma subconsulta em vez de juntar a tabela das
  partilhas e eliminar repetidos (DISTINCT) — beneficia todas as listas e fichas para Consultores e Responsáveis.
- Imóveis compatíveis: a base de dados afasta logo os imóveis acima do preço máximo e os de tipo/tipologia
  obrigatórios diferentes (o resultado é o mesmo).

**Confirmação na VPS depois da atualização (02/12/2026 19:38):**

| Pedido | VPS antes (ms) | VPS depois (ms) |
|---|---:|---:|
| Entidades: lista | 841 | **130** |
| Entidades: pesquisa por nome | 566 | 566 |
| Imóveis: lista | 280 | **173** |
| Oportunidades: lista | 717 | **155** |
| Procuras: lista | 735 | **260** |
| Dashboard: contadores | 467 | **231** |
| Estatísticas | 446 | 374 |
| Procura: imóveis compatíveis | 1 393 | **967** |
| Entidade: ficha | 679 | **75** |

Memória máxima: 1 076 MB de 1 855 MB. Com 20 000 entidades, todas as páginas respondem em menos de 1 s.
**Possível melhoria futura** (só se for preciso): índice de pesquisa sem acentos para a pesquisa por nome
(≈0,6 s com 20 000 entidades).
