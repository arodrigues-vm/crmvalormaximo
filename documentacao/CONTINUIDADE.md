# Continuidade do desenvolvimento

Estado real do repositório. Atualizar no fim de cada tarefa.

Legenda: **Implementado** → **Testado (automático)** → **Verificado pelo proprietário** → **Aceite** → **Em produção**.
Estes estados não são equivalentes.

## Fase 0 — Preparação
| Tarefa | Estado | Notas |
|--------|--------|-------|
| F0 | Concluída | Repositório novo; fontes normativas em `documentacao/fontes/`; decisões D-11 a D-17. |

## Fase 1 — Fundação
| Tarefa | Estado | Notas |
|--------|--------|-------|
| F1-01 Estrutura inicial | Implementado, testado | Django 5.2 + DRF + drf-spectacular; React 19 + TS + Vite + PWA; navegação lateral com os 23 módulos; endpoint `/api/saude/`. |
| F1-02 PostgreSQL e ambientes | Implementado, testado | `DATABASE_URL` por variável de ambiente; `.env` fora do Git; Docker Compose (db/backend/frontend); CI com PostgreSQL 16. |
| F1-03 Identidade e padrões de interação | Implementado, testado | Componentes reutilizáveis: Bloco expansível (abre com erros), campos com erro por campo, seleção múltipla explícita, diálogo, guarda de saída (navegação + fecho do separador), paginação, ações de contacto (Ligar/WhatsApp/Email sem envio), seletor de telefone internacional, seletor CAOP dependente. Router de dados (React Router). |
| F1-04 Autenticação | Implementado, testado | Login por email (sessão Django, CSRF obrigatório incluindo no login), limite de 10 tentativas/min, mensagem genérica, recuperação por email com token (2 h), auditoria de entradas/saídas/falhas. MFA concluída (F1-04b). |
| F1-04b MFA | Implementado, testado | TOTP (Google/Microsoft Authenticator) obrigatório para Administrador (configurável: `CRM_MFA_PERFIS_OBRIGATORIOS`; D-40: o Administrador pode torná-lo opcional no parâmetro `mfa_obrigatoria` e cada utilizador desligá-lo em «A minha conta»); segredo cifrado; anti-reutilização de códigos; 10 códigos de recuperação de uso único; até configurar, a API e o admin ficam bloqueados; o Administrador pode repor o MFA de um utilizador no admin. Mudar a `DJANGO_SECRET_KEY` invalida as configurações MFA. |
| F1-05 Permissões no servidor | Implementado, testado | 4 perfis; matriz perfil × módulo × operação → âmbito (nenhum/atribuídos/equipa/todos), configurável no admin; exceções por utilizador; serviço `filtrar()` e permissão DRF `PermissaoModulo` (nega por omissão). Matriz por omissão é proposta — ver DECISOES. |
| F1-06 Partilha, transferência, auditoria | Concluída | Auditoria imutável; partilha e transferência com pedidos e autorização (D-65, 04/12/2026). |
| F1-07 Motor no-code (âmbito D-13) | Por fazer | |
| F1-08 Qualidade contínua | Parcial | CI ativo (ruff, pytest, eslint, vitest, build). |

## Fase 2 — Núcleo CRM
| Tarefa | Estado | Notas |
|--------|--------|-------|
| F2-01 Entidades | Implementado, testado | Pessoa singular/coletiva, NIF/NIPC validado (PT), telefones múltiplos E.164 com país, email, morada FT-01 + freguesia CAOP, papéis (6 da especificação, configuráveis), origem (configurável, nenhuma instalada), responsável, partilhas, RGPD (consentimento com data, oposição). Pesquisa sem acentos; deteção de duplicados (NIF/email/telefone bloqueiam com confirmação; nome semelhante só avisa; sem revelar dados de registos não acessíveis). Controlo de versão (409), lixeira e restauro, histórico (simple-history) e auditoria com campos alterados, transferência de responsável só com permissão e âmbito. |
| F2-01c Relações entre entidades | Implementado, testado | D-22. Tipos configuráveis (direto/inverso, simétricos), sem auto-relação nem duplicados (também ao contrário nos simétricos), exige acesso às duas entidades, entidade sem acesso aparece anónima, auditoria e histórico. Seletor pesquisável reutilizável (teclado e toque). |
| F1-07a Listas de valores | Implementado, testado | D-23. Listas com chave estável, valores ordenáveis, renomear, desativar/reativar (sem apagar), auditoria; ecrã Configurações → Listas de valores (só Administrador); valores desativados mantêm-se nos registos e não podem ser escolhidos de novo. |
| F2-02 Imóveis | Implementado, testado | D-24. Referência IMO-, listas editáveis, operação, status, preço (NULL ≠ 0), localização administrativa/comercial/descritiva, áreas, características, zonas exteriores; proprietários com quotas (soma ≤ 100 %, proprietários sem acesso preservados e anónimos); secção na ficha da Entidade; filtros/pesquisa; versão, lixeira, histórico com nomes legíveis, auditoria. Fotografia principal (D-26): validada e re-codificada em WebP (sem EXIF/GPS), 1600 px + miniatura 480 px, armazenamento privado servido só com permissão. Operação e Status como listas com categoria (D-25). Ligações externas genéricas (qualquer módulo) para pastas OneDrive/outros. |
| F2-03 Angariações/CMI | Implementado, testado | D-27. Contrato (imóvel, n.º, operação, regime, assinatura, início original, prazo, fim calculado, fim em vigor), partes com fotografia própria (pré-preenchidas com os proprietários), remuneração por modalidade/operação, IVA, condições de pagamento; dados contratuais bloqueados após assinatura; correção material (aprovar, motivo, evidência, registo); renovações como ciclos autónomos; impedimento de sobreposição exclusiva; estados derivados; avisos 120/60/30 configuráveis (Parâmetros); concluir/cancelar/reabrir; ligações; histórico/auditoria; secção no imóvel. **Ligação ao Plano de Marketing (F4-03/F4-04) por fazer.** |
| F2-04 Vistas Lista e Quadro | Concluída | D-66 (04/12/2026) e D-68 (05/12/2026, sem Cartões): Entidades (agrupar por Status/Situação/Classificação), Imóveis, Angariações (Status manual), Oportunidades, Procuras, Visitas, Interesses, Propostas, Transações (mover abre «Mudar estado») e Tarefas. |
| F1-07b Parâmetros | Implementado, testado | Configurações → Parâmetros (limiares de aviso do CMI), validação e auditoria. |
| F3-01 Oportunidades e Procuras | Implementado, testado | D-32, D-33 (procura: «O cliente pretende: Comprar/Arrendar» em vez de operação). Oportunidades (proprietário, imóvel existente ou provisório, estado, qualificação, origem, motivação, preço, prazo, conversão expressa e idempotente em imóvel/CMI). Procuras (interessado, operação, estado, urgência, qualificação, orçamento + tolerância, critérios com importância, localização por concelho/freguesia/zona). Interações genéricas (diário de contactos). Secções na ficha da entidade. |
| Alterações 17/11 (D-34) | Implementado, testado | Listas suspensas de escolha múltipla; Entidades (Tipo de cliente, Status em lista, quem recomendou, imóvel de contacto, visitou/porquê, dados pessoais, entidades relacionadas com aniversário); pesquisa de imóveis por palavras; CMI sem data de assinatura, data fim de contrato única, sinal mínimo, momento do pagamento, acompanhamento (prioridade, comercialização, ACM, vendido), tempo restante com cores e comissão prevista; Oportunidades e Procuras com qualificação completa, prazos em texto, URL do anúncio; Imóvel com todos os campos dos Excel em blocos novos; listas novas com os valores do Excel «Listas suspensas». **Falta:** verificação pelo proprietário e atualizar as capturas do manual. |
| Alterações 19/11 (D-35) | Implementado, testado | Imóvel em 10 separadores, campos novos, garagem → lugares, Duplicar imóvel; CMI só a partir do imóvel e partes = proprietários; oportunidade cria só o imóvel; Procuras com valor de aquisição previsto, critério casas de banho e nova ordem. **Falta:** verificação pelo proprietário e capturas do manual. |
| F3-03 Visitas e interesses | Implementado, testado | D-36. Visitas (VIS-: imóvel, cliente, acompanhantes, data/horas, estado, avaliação da ficha de visita), Interesses (INT-: um por cliente/imóvel, automáticos a partir das visitas e manuais, grau, estado, acompanhamentos), secções nas fichas do imóvel e da entidade, permissões por registo. Na Agenda (F4-02) aparece a mesma visita, sem cópia. |
| F2-05 Equipa, Agentes e Agências | Implementado, testado | D-37, D-41 (Equipa: membros, equipas, responsável nos formulários de Imóveis e Entidades). Agências (AGC-) e Agentes (AGT-) com tipos/status configuráveis, contactos validados, morada CAOP, pesquisa por agência, ligação opcional a utilizador. Visitas: imóvel não registado, agentes obrigatórios. **Falta da F2-05:** Glossário; campo Responsável nos restantes módulos. |
| F3-04 Propostas | Implementado, testado | D-39. Propostas (PRP-) com rondas de negociação, participantes em fotografia, Gerar Proposta a partir de visita (prévia sem gravar, sem duplicados), imóveis não registados, uma aceite por imóvel. AT-08 testado. **Próximo:** F3-05 Gerar Transação a partir de proposta aceite. |
| Disposição dos ecrãs (D-43) | Implementado, testado | Servidor (`Disposicao`, `/api/disposicoes/<módulo>/`, só o Administrador altera, auditado), ecrã Configurações → Disposição dos ecrãs, componente `BlocosConfiguraveis`. Aplicado à edição e à consulta de Entidades, Imóveis, Angariações, Oportunidades, Procuras, Visitas, Interesses, Propostas, Agentes, Agências e Equipa (membros). Secções de registos ligados (angariações, visitas, rondas, ligações, histórico…) ficam fixas no fim. **Falta:** verificação pelo proprietário. |
| Campos acrescentados e nomes configuráveis (D-44) | Implementado, testado | Princípio do proprietário: tudo configurável sem pôr em risco o funcionamento. `CampoPersonalizado` (14 tipos da Especificação §3.2, exceto «calculado»), valores em `RegistoBase.campos_personalizados` (JSON, sem mudar a base de dados), validados no servidor por tipo; listas criadas automaticamente em Listas de valores; ligações a registos de outros módulos com respeito pelas permissões; obrigatório; desativar/reativar; remover só sem dados; histórico e auditoria. Nomes de campos alterados na Disposição dos ecrãs (`Disposicao.rotulos`), aplicados na edição e na consulta. Em todos os módulos exceto Equipa. Colunas nas listas, filtros e campos calculados: D-67 (04/12/2026). Nomes alterados também no histórico e nos títulos das colunas: D-76. |
| Seguimento Compradores (D-45) | Implementado, testado | Interesses com entrada própria no menu («Seguimento Compradores», caminho `/visitas/interesses`, permissões de Visitas); separadores Visitas/Interesses retirados; títulos e Configurações com o novo nome; manual capítulo 8. |
| Responsáveis (D-46) | Implementado, testado | Imóvel: Angariação (Própria/Rede/Externa) e Responsável da Equipa ou de Agentes; Responsável sempre visível (só leitura quando não se pode mudar) em Imóveis, Entidades, Oportunidades e Procuras; Visitas e Propostas com responsáveis vindos das fichas (`consultor_imovel`/`consultor_comprador` ou agentes), «Angariação» / «O cliente é» (Equipa/Rede/Externo) com cliente de fora só com nome e agentes filtrados pelo tipo (D-77; substitui o «Cliente externo»). **Falta:** verificação pelo proprietário; registar os agentes reais na VPS. |
| F3-05/F3-06 Transações (D-47) | Implementado, testado | Módulo Transações (TRA-): gerar a partir de proposta aceite (prévia sem gravar, CMI expresso, sem duplicados), participantes em fotografia, estados configuráveis (venda: preparação/CPCV/escritura marcada/concluída/cancelada; arrendamento sem CPCV/escritura), datas previstas/efetivas, mudar estado com efeitos sugeridos confirmáveis (imóvel Vendido/Arrendado, CMI concluído) e desfazer ao reabrir, ligações, contactos, histórico, disposição configurável e campos acrescentados. AT-09 aprovado (testes). **A seguir:** F3-07 Comissões (a partir do CMI escolhido). |
| F3-07 Comissões (D-48) | Implementado, testado | Módulo Faturação e Comissões (COM-): apurar a partir da transação (fotografia do CMI, cálculo em Decimal, por apurar ≠ zero), lados angariação/venda (parâmetro 50 %), lados nossos pelos responsáveis, consultores por % do lado ou lado − valor fixo (habitual na ficha da Equipa), exceções com pedido/aprovação independente, recalcular, histórico, disposição configurável e campos acrescentados. **A seguir:** F3-08 faturação (documentos externos), recebimentos parciais, IVA e estornos. |
| F3-08 Faturação dos consultores (D-49) | Implementado, testado | Prestações por consultor a partir do momento de pagamento do CMI (proposta confirmável); documentos consultor → agência (DOC-) com IVA, retenção, total e duplicados; notas de crédito; pagamentos parciais; livro imutável; estornos com aprovação independente e saldo reservado; resumo por consultor na comissão; separador «Documentos e pagamentos dos consultores». AT-07 aprovado (testes). **Fora de âmbito por escolha do proprietário:** faturas da agência aos clientes e entre agências. **A seguir (plano):** F3-09 Pós-Venda e documentos transacionais. |
| F3-09 Pós-Venda (D-50) | Implementado, testado | Módulo Pós-Venda (TAR-): modelos de tarefa configuráveis (Configurações → Modelos de tarefas, só o Administrador, auditados), propostos ao concluir a transação (efeitos confirmáveis) ou depois na ficha da transação, sem duplicar; prazo pela data da escritura/contrato; responsável pelo comprador; lista com separadores Por fazer / Atrasadas / Concluídas / Todas; ficha com notas, histórico, disposição configurável e campos acrescentados; documentos do negócio por tipo nas ligações da transação, com lista de verificação (venda/arrendamento). AT-11 completo. **A seguir (plano):** Fase 4 (Agenda, Tarefas gerais, Marketing). |
| F4-02 Agenda e avisos (D-51) | Implementado, testado | Módulo Agenda: vistas Dia/Semana/Mês/Lista; compromissos (AGE-) com tipo, início/fim, local, entidade e/ou imóvel, estados por ação expressa (cancelar/reabrir com motivo), histórico, notas; acontecimentos derivados sem cópias (visitas, tarefas de pós-venda, aniversários com 29/02→28/02), permissões Agenda + origem, filtro por pessoa pelo âmbito; avisos internos no sino (compromisso 24 h, visita 60 min, tarefa no dia; antecedências em Parâmetros; dispensar por pessoa). Parâmetros numéricos passam a editar-se no ecrã. **Falta (plano):** nada da F4-02. |
| F4-01 Tarefas gerais (D-52) | Implementado, testado | Menu «Tarefas»: lista central (gerais + pós-venda) em Lista, Cartões e Quadro (Kanban, arrastar ou «Mover para»), filtros por tipo, separadores Por fazer / Atrasadas / Concluídas / Todas, pesquisa; tarefas soltas ou ligadas às 8 fichas comerciais (acesso verificado), bloco «Tarefas» em cada uma; permissões por tipo (módulo «tarefas» / «pos-venda»); mudar estado por ação expressa (reabrir e cancelar com motivo); modelos por módulo com proposta confirmável; tarefas gerais na Agenda e nos avisos. **A seguir (plano):** F4-03 Plano de Marketing de Imóveis (45 tarefas). |
| F4-03 Plano de Marketing de Imóveis (D-53) | Implementado, testado | Catálogo literal de 45 ocorrências / 8 semanas; «Criar plano inicial» no CMI assinado com prévia (45 marcadas) e confirmação, sem duplicar; ocorrências como tarefas (Tarefas tipo «Marketing», Agenda com filtro); «Incluir» por checkbox; contadores e cores por semana; recálculo pedido pelo consultor e aprovado por outra pessoa (concluídas preservadas); blocos nas fichas do imóvel e do CMI; menu com lista e ficha por semanas. AT-05 aprovado (testes). |
| F4-04 Renovação e novo ciclo de Marketing (D-54) | Implementado, testado | Proposta de novo ciclo no CMI após renovação; prévia com origem (catálogo / seleção anterior) e destino das pendentes (manter / encerrar como «Não executada — Plano substituído»); confirmação expressa; ciclo com identidade e datas próprias; plano anterior preservado e inativo, com ligações anterior/seguinte; sem duplicações (bloqueio); recálculo pela data da renovação. |
| F4-05 Marketing de Entidades (D-55) | Implementado, testado | Motor sem planos instalados (teste); Configurações → Marketing de Entidades (planos, público por critérios com pré-visualização, fundamento RGPD, gatilhos, tarefas com prazo, periodicidade e responsável); inscrições MKE- (à mão, para o público com confirmação, ou por gatilho); RGPD aplicado na inscrição, nas repetições e quando a entidade muda (termina e cancela); tarefas centrais na ficha, em Tarefas e na Agenda; bloco «Marketing» na ficha da entidade; menu com inscrições.  |
| F4-06 Dashboard e Estatísticas (D-56) | Implementado, testado | App `painel`: Dashboard por utilizador (10 quadros, ligar/desligar, ordem, nome, contadores escolhidos, repor), números clicáveis com filtro, sem acesso → sem quadro; serviço único de métricas (vendas pela escritura, Ticket Médio, Comissão Média com 0 € e sem «por apurar», comissões sem IVA, pago aos consultores pela data efetiva); página Estatísticas com filtros período/equipa/responsável, gráficos e tabela mês a mês, contagens por estado; filtro «sem contacto» nas Oportunidades; parâmetro `painel_leads_dias`. AT-06 aprovado (testes). Manual cap. 16. |
| F4-07 Brevo, remetentes e limites (D-57) | Implementado, testado (simulador) | App `comunicacao`: menu Comunicação (EML-): email individual (ficha da entidade → Emails) e campanha (plano de Marketing de Entidades), preparar → destinatários com exclusões e motivos → enviar com confirmação do número; estados por destinatário (preparado/submetido/aceite/entregue/falhou/excluído), tentativas e avisos do Brevo (webhook com código secreto; abertura só informativa); reserva de quota atómica (bloqueio PostgreSQL), sem reenvios; limites por dia/mês da empresa, de cada utilizador (exceções por pessoa) e do plano Brevo (nunca ultrapassado), aviso a 80 % nos Alertas; exceder limite interno: pedido → Administrador autoriza/recusa, ou Administrador excede com motivo; Configurações → Emails (ligação, domínios SPF/DKIM, remetentes central/individuais, verificar no Brevo, limites por pessoa); 9 parâmetros novos; modo de ensaio sem chave (variáveis `BREVO_API_KEY`, `BREVO_MODO`, `BREVO_WEBHOOK_TOKEN` só no `.env`). AT-14 (parte Brevo) aprovado por testes. Manual cap. 17. **Por fazer antes de produção:** criar a conta Brevo, autenticar valormaximo.pt (SPF/DKIM/DMARC na Amen), registar remetentes, pôr a chave no servidor e ensaiar com envios reais a endereços internos; validar com o responsável de proteção de dados o texto do fim das campanhas e a regra do email individual. |
| F4-08 WhatsApp, relatórios e exportações (D-58) | Implementado, testado | WhatsApp: mensagens-modelo (`comunicacao.ModeloMensagem`, Configurações → Emails e WhatsApp), ligação wa.me gerada no servidor (entidade e telefone verificados, abertura auditada), pergunta «Enviou?» e registo do contacto no novo diário «Contactos registados» das Entidades (`InteracoesMixin` partilhado). App `relatorios`: catálogo de colunas por ecrã (campos do modelo + calculadas + campos acrescentados; nomes de `nomes.json`, gerado do ecrã com `npm run nomes-relatorios` e verificado por teste, e alterações do Administrador), filtros (período, listas, responsáveis), ordem, totais; pré-visualização (100 linhas), exportação xlsx/csv/pdf em memória e auditada; modelos guardados (só eu / todos); «Exportar» em 9 listas (`ExportarMixin`, filtros da lista); ficha do imóvel em PDF (sem proprietários/morada exata); módulo de permissões «relatorios»; dependências `openpyxl` e `reportlab`. AT-14 aprovado (testes, falta ensaio Brevo real); AT-01 com testes de exportação. Manual cap. 19 e 17.7. |
| F4-09 Notificações e configuração operacional (D-59) | Implementado, testado | App `notificacoes`: notificações persistidas por pessoa e chave (sem repetições), 9 tipos, configuração do Administrador (ligado, canais por omissão, obrigatório) e preferências pessoais; entregas email (remetente central, avisos do Brevo confirmam entrega, conta para o limite real) e Web Push (`pywebpush`, VAPID do `.env` ou gerado e guardado, subscrições por aparelho, 404/410 desativa) com estados pendente/emitida/entregue/falhou/sem_meio/limite e máximo diário (parâmetro `notificacoes_max_dia`); sino novo (substitui os avisos calculados da Agenda); «A minha conta → Notificações» (preferências, aparelhos, teste); `public/push-sw.js` no service worker. Motor de automações (gatilhos de criação e de datas, condições por listas, ações criar tarefa/avisar, sem alterar campos), execuções únicas e registadas, não contorna permissões, 4 exemplos desligados (migração). Comando `ciclo_operacional` + serviço `operacional` no docker-compose de produção (5 min, bloqueio PostgreSQL). Manual cap. 20. **Por confirmar na VPS:** o serviço operacional a correr e um teste de notificação no telemóvel (HTTPS). **A seguir (plano):** Fase 5 — F5-01 Importação seletiva Excel/CSV e Outlook. |


## Propostas em análise
| Proposta | Estado | Notas |
|----------|--------|-------|
| Módulo «Apoio à Angariação» | **Fases A a F implementadas e testadas** (D-60); módulo concluído, antes da Fase 5 | Pacote em `documentacao/modulo-angariacao/` (especificação, conteúdo em JSON, protótipo, notas das formações), preparado noutra sessão e integrado a 28/11/2026. Não implementado. Antes de começar: decisões **D-60** (secção 9 da especificação; renumeradas de «D-40», que já estava usada). A especificação foi escrita antes de F3-05…F4-09: ver a secção 0 (adenda) com as adaptações ao estado atual. |

### Apoio à Angariação — Fase A (D-60)
App `apoio_angariacao`: guiões (GUI-), objeções (OBJ-), fases da checklist (CHK-), perguntas (TRP-) e simulações
(TRS-) de treino, princípios (PRI-), todos `RegistoBase` (versão, histórico) com `original` para «Repor original»;
partes estruturadas em JSON validado no servidor (passos, caminhos, itens, opções, árvore da simulação). Listas
configuráveis novas: categorias de guião, origem do conteúdo (categoria fixa `nao_recomendado`), fontes, momentos,
grupos de princípios. Importação idempotente dos JSON (`apps/apoio_angariacao/dados/`, cópia de
`documentacao/modulo-angariacao/dados/`) em cada `migrate` (só cria o que falta) e comando
`importar_conteudos_angariacao [--repor --sim]`. Permissões do módulo «apoio-angariacao» (todos consultam; Administrador
e Responsável criam/editam; configurável, D-60 c). Edição no ecrã de tudo (D-60 k), com versões (ver e voltar a uma
versão), campos acrescentados e disposição configurável nos guiões e objeções. Ecrãs: menu Apoio à Angariação
(Guiões, Objeções, Reunião, Treino com perguntas e simulações jogáveis e editor sem JSON, Método). Manual cap. 21.

### Apoio à Angariação — Fase B (D-60)
«Contactar» (`/angariacao/contactar?oportunidade=|entidade=`): contexto no servidor (`/api/angariacao/contactar/`:
valores dos campos variáveis — nome, forma de tratamento, tipologia, zona, urbanização, preço, consultor, agência
própria e AMI —, telefones, último contacto, guiões sugeridos); preenchimento no ecrã (`preencher`, «Sr.
{proprietario}» → tratamento da ficha). `RegistoContacto` (CNT-) 1:1 com a Interação (da oportunidade ou da entidade),
com guião e **versão**, resultado (lista `resultados_contacto` com categorias), objeções, causa, reunião, próximo
contacto, nota; cria Tarefa (próximo contacto) e Compromisso (reunião); «não recomendado» só com confirmação
(auditada); oposição a marketing bloqueia próximo contacto salvo pedido do cliente; sugestão do estado seguinte
devolvida para confirmar (não muda sozinho). Tabela configurável `SugestaoGuiao` (separador Sugestões; último resultado
pesa mais do que o estado; não recomendados excluídos; valores iniciais semeados). Entidade: `forma_tratamento` (lista
`formas_tratamento`). Parâmetro `angariacao_dias_recontacto` (30). Manual 21.8–21.9.

### Apoio à Angariação — Fase C (D-60)
`ReuniaoAngariacao` (REU-, `apps/apoio_angariacao/reunioes.py`): oportunidade (fixa), imóvel (da oportunidade), data,
participantes (por omissão entidade + proprietários do imóvel; editáveis), **checklist em fotografia** (cópia da
biblioteca na criação; o PATCH só muda `feito`/`nota`, a estrutura é validada no servidor), serviços apresentados
(lista `servicos_angariacao`; só valores ativos em novos registos, D-60 e), regime pretendido (`regimes_cmi`),
objeções, causa, resultado (lista `resultados_reuniao` com categorias acordo_exclusivo/acordo_nao_exclusivo/
nova_reuniao/recusou), CMI ligado (tem de ser do imóvel; o CMI continua a criar-se na ficha do imóvel), compromisso
(ligado ao último contacto que marcou reunião), observações, campos acrescentados. Permissões das Oportunidades
(criar exige EDITAR na oportunidade); não se apaga; histórico e auditoria. `opcoes` só revela CMIs a quem consulta a
oportunidade. Ecrã: bloco «Reuniões de angariação» na oportunidade, ficha com checklist clicável (grava a cada marca,
com `versao`), formulário com disposição configurável (`ECRA_REUNIAO`). Manual 21.10.

### Apoio à Angariação — Fase D (D-60)
**Angariação reativa** (`apps/apoio_angariacao/reativa.py`, `GET /api/angariacao/reativa/?procura=`): oportunidades
visíveis, não angariadas, «perdida» ou com último contacto/última reunião de categoria `recusou`; com imóvel → motor
`procuras/correspondencias.avaliar` (preço pretendido se o imóvel não tiver preço); sem imóvel → campos provisórios
(tipo, tipologia, localidade em texto livre, preço pretendido) como «por confirmar»; exclui só o que comprovadamente não
cumpre um obrigatório. Bloco «Proprietários que recusaram» na Procura (pesquisa só a pedido) → «Contactar» com
`&procura=`: os campos {tipologia}, {zona}, {preco} passam a ser os do comprador (nunca o nome) e {dia} vem do próximo
contacto combinado. `SugestaoGuiao.com_comprador` (linhas que só contam vindo de uma Procura e pesam mais; semeada
«Segundo telefonema»; migração 0004 acrescenta-a a instalações existentes). **Ferramentas de preço**
(`preco.py`, `GET /api/angariacao/preco/<cmi>/?mercado=&pedido=&taxa=`): alvo de ajuste por visitas realizadas e
propostas desde o início do CMI (com propostas não sugere; antes dos dias mínimos «cedo»); tempo até ao valor pedido
= ln(pedido/mercado)/ln(1+taxa)×12 em `Decimal` (pedido ≤ mercado → 0; sem taxa → não calcula). Parâmetros novos:
`preco_alvo_dias_minimos` (30), `preco_alvo_visitas_muitas` (10), `preco_alvo_pct_muitas` (5),
`preco_alvo_pct_poucas` (5 a 8), `preco_alvo_pct_nenhuma` (10 a 12), `preco_valorizacao_anual` (vazio),
`preco_valorizacao_fonte` (vazio). **Os valores 30 dias e 10 visitas são propostas por confirmar pelo proprietário**
(as gravações não os fixam). O ecrã de Parâmetros passou a mostrar também os parâmetros de texto. Manual 21.11–21.12.

### Apoio à Angariação — Fase E (D-60)
`apps/apoio_angariacao/estatisticas.py`, `GET /api/angariacao/estatisticas/?inicio=&fim=&equipa=&responsavel=&origem=&zona=`
(filtros validados contra o que a pessoa pode escolher; âmbito das Oportunidades e dos CMI, D-18). Funil: contactos
(pela data da Interação, não anulados), reuniões marcadas (resultado `reuniao_marcada`), reuniões realizadas (data no
período e resultado registado), acordos exclusivo/não exclusivo; rácios em `Decimal` com aviso abaixo dos mínimos;
dias até à venda (D-60 j: início do CMI → última ronda da proposta aceite, no período); carteira de exclusivos
residenciais em vigor face à meta (situação de hoje). Por consultor (responsável da oportunidade/CMI). Objeções mais
ouvidas (contactos + reuniões) com % de acordo nas reuniões com essa objeção. Guiões por versão (D-60 k). Parâmetros:
`angariacao_racio_min_reuniao` (20), `angariacao_racio_min_acordo` (30), `angariacao_meta_exclusivos` (10). Lista
`tipos_imovel` ganhou categorias `residencial`/`outro` (migração 0005: Apartamento e Moradia residenciais; os outros
«outro»). Ecrã: separador Estatísticas no Apoio à Angariação e ligação na página Estatísticas. Manual 21.13.

### Apoio à Angariação — Fase F (D-60)
Lembrete «Confirmar reunião» (`apps/apoio_angariacao/lembretes.py`): Tarefa ligada à oportunidade (ou entidade),
criada ao registar «reunião marcada» (`RegistoContacto.tarefa_confirmacao`) ou ao criar uma reunião com data futura
(`ReuniaoAngariacao.tarefa_confirmacao`, reaproveita a do contacto que a marcou); prazo no turno anterior (reunião a
partir de `angariacao_hora_tarde` → manhã do próprio dia; antes → tarde do dia anterior; nunca antes de hoje); mudar
a data da reunião atualiza a tarefa não concluída (histórico). Parâmetros `angariacao_confirmar_reuniao` (sim) e
`angariacao_hora_tarde` (13). Os outros lembretes já existiam: recontacto (Fase B), pós-escritura (modelos do
Pós-Venda, D-50: 7/30/365 dias; as formações falam em 8 dias, por confirmar) e aniversário (F4-09). Corrigido:
`titulo_registo` falhava com Oportunidade (`tipo_imovel`), o que impedia abrir tarefas ligadas a oportunidades.
Manual 21.14.
**A seguir:** Fase 5.

### F5-01 Importação seletiva (Cap. 28, D-09/Q08, AT-12)
App `importacao`: `Lote` (IMP-, `RegistoBase`, histórico), `Linha` (dados brutos, id externo, estado, erros, avisos,
duplicados, decisão, registo), `ModeloMapeamento`. Leitura protegida (`leitura.py`: xlsx `read_only/data_only`, CSV
UTF-8/cp1252 com separador detetado; 20 MB, 100 000 linhas; o ficheiro não é guardado). Destinos: Entidades, Imóveis,
Oportunidades, Procuras (`destinos.py`): catálogo vindo dos serializers (sem consentimentos), campos acrescentados,
especiais (telefones, proprietários, entidade/imóvel), conversões (listas por nome sem acentos, números PT, datas,
sim/não, utilizadores), sugestão de colunas (rótulos + nomes comuns e Outlook PT/EN), ligações por id externo de lotes
anteriores → referência → NIF → email. Processo (`servicos.py`): cada linha criada pelo **ViewSet do módulo** (mesmas
regras); prévia por blocos de 100 com transação revertida; duplicados (Entidades: os do módulo + repetidos no ficheiro;
outros: chaves simples) exigem decisão criar/ignorar/ligar/completar (só campos vazios, PATCH com versão); execução por
blocos só com confirmação; filtros por categoria e período; valores fixos; relatório CSV; cancelar antes de confirmar;
apagar dados brutos depois. Módulo de permissões «importacao» (por omissão só o Administrador). Ecrã: menu Sistema →
Importação de dados (lotes, carregar, colunas, prévia com separadores por estado e decisões, confirmação, progresso,
resultado). Ensaio de 2 100 entidades fictícias (~3 min, prévia + importação). Manual cap. 22.
**Falta (por decisão do proprietário):** ensaio com os ficheiros reais. CMI, visitas e propostas como destinos: D-76.

### F5-02 Segurança e carga (Cap. 29)
`core/tests/test_seguranca_global.py`: percorre todas as rotas da API sem sessão (GET/POST/PATCH/DELETE) — só 7
públicas aprovadas; sem «Traceback»; defesas de produção. Comando `ensaio_carga` (`--gerar N`, `--medir`, `--limpar
--sim`; nunca em produção; utilizador próprio de ensaio, Responsável). Melhorias: queryset de lista enxuto em Imóveis e
Oportunidades + índices `-criado_em,-id` (Imóveis, Oportunidades, Procuras) e `nome_completo,id` (Entidades).
Relatório: `SEGURANCA_E_CARGA.md`.

### F5-03 VPS (Cap. 30)
`infra/verificar-vps.sh` (só leitura: sistema, memória/swap, disco, atualizações, ufw, SSH, fail2ban, portas,
serviços e memória por contentor, `.env.producao`, HTTPS/certificado/HSTS/redirecionamento, nginx -t, cópias) e
`infra/ensaio-carga-vps.sh` (base `crm_carga` separada, apagada no fim; mede memória). Guia: `VPS_VERIFICACAO.md`.
Verificação corrida na VPS a 01/12/2026 (registo em `VPS_VERIFICACAO.md`): após limpeza, atualizações e reinício, só restam
0 avisos a 02/12/2026 (root SSH desligado; `ufw limit` no SSH em vez de fail2ban). Ensaio de carga na VPS (02/12/2026): memória máx. 1 083 MB
de 1 855 MB → **2 GB chegam**; otimizados `filtrar` (partilhas por subconsulta, sem DISTINCT) e o pré-filtro dos imóveis
compatíveis. Confirmado na VPS às 19:38 (Entidades 841→130 ms, ficha 679→75 ms, compatíveis 1 393→967 ms). **F5-03 concluída.**

### F5-04 Cópias automáticas (Cap. 31)
`infra/copia-seguranca.sh` (pg_dump verificado, ficheiros, `.env.producao`, versão, migrações → restic cifrado local
+ externo opcional rclone/OneDrive; retenção 14/8/12 **por confirmar**; verificação ao domingo; regista no CRM com
`aviso_copia`), `infra/instalar-copias.sh` (restic/rclone, chave, repositórios, temporizador systemd 03:17),
`infra/restaurar-ensaio.sh` (repõe na base `crm_restauro` separada e compara contagens, ficheiros, configuração e
migrações). CRM: `core/copias.py` (auditoria `copia.concluida/falhou`, aviso `copia_seguranca` aos Administradores,
alerta no Dashboard após 2 dias sem cópia, só depois da primeira). Ensaiado fora da VPS com Docker simulado (cópia,
reposição, falha). Guia em `COPIAS_SEGURANCA.md`. Instalado na VPS a 01/12/2026 (1.ª cópia 22:24; temporizador diário). Ensaio de reposição local aprovado a 01/12/2026 22:36; cópia externa no OneDrive (rclone v1.76 oficial) ligada a
02/12/2026 e reposição a partir dela aprovada às 12:02. F5-04 concluída na VPS.

### F5-05 RGPD (Cap. 32)
App `rgpd`: exportação dos dados pessoais da entidade (`/api/rgpd/entidades/<id>/exportar/`, JSON, auditada,
permissão Exportar); anonimização (`…/anonimizacao/`: GET dependências, POST com a referência; só Administrador; só
com o parâmetro `rgpd_anonimizacao_ativa` — desligado até validação jurídica; recusada com transações, propostas ou
CMI; sem cascata: limpa campos pessoais, telefones, relações, histórico da entidade, resumos dos contactos e
descrições da auditoria; marca oposição a marketing). `RegraConservacao` (6 categorias, prazos vazios; ativar exige
prazo, base legal e quem validou; auditada) e relatório do que passou o prazo, sem apagar. Ecrã: bloco «Direitos da
pessoa (RGPD)» na ficha da entidade e Configurações → Proteção de dados. Manual cap. 23.

### F5-06 Piloto e aceitação (Cap. 33)
`PILOTO_ACEITACAO.md`: pré-requisitos (F5-03/04/05), percurso integral em 21 passos (PC e telemóvel), critérios
AT, registo de incidentes, riscos aceites e autorização formal. **É executado pelo proprietário.** Pré-teste
automático (02/12/2026): varrimento de 60 páginas no PC e telemóvel (2 correções de largura no telemóvel) e teste
`core/tests/test_percurso_piloto.py` com o percurso integral pela API — aprovado.


### Menu lateral configurável e manual na aplicação (02/12/2026)
- **Menu lateral (D-44):** modelo `configuracao.MenuLateral` (registo único, com histórico) e `/api/menu-lateral/`
  (GET para todos; PUT/DELETE só Administrador; validado no servidor — chaves conhecidas, cada módulo uma vez,
  1–15 grupos, nomes curtos, Configurações nunca escondidas — e auditado `menu.alterado`/`menu.reposto`). Ecrã
  `app/menu.ts` (`aplicarMenu`: módulos não referidos voltam ao grupo de origem) e Configurações → Menu lateral
  (`MenuLateral.tsx`). Esconder não muda permissões.
- **Manual na aplicação:** rotas `/ajuda` e `/ajuda/<capítulo>` (`modulos/manual/`), lê `documentacao/manual`
  copiado para `frontend/public/manual` (`scripts/copiar-manual.mjs` em predev/prebuild; `instalar-vps.sh` copia
  antes do build Docker; pasta fora do Git). Markdown com `marked` 18.2.0 e limpeza com `dompurify` 3.4.18.
  O manual não fica na cache do telemóvel (workbox `globIgnores`). Botão «?» no cabeçalho e entrada «Manual» no
  grupo Sistema (visível para todos). Manual: A.5 e A.6.
- `react-router-dom` atualizado de 6.30.1 para 7.18.6 (falhas de segurança conhecidas na versão 6, sem correção
  nessa linha). `npm audit --omit=dev`: 0 vulnerabilidades. Testes, compilação e varrimento das 60 páginas (PC e
  telemóvel) aprovados. Restam avisos só em ferramentas de desenvolvimento/testes (não vão para a VPS).

### Dashboard: tamanho e posição dos quadros, partida por perfil (D-61, 02/12/2026)
- Servidor (`apps/painel`): cada quadro guarda `largura` (`1/4`…`1`) e `altura` (`auto`/`pequena`/`media`/`grande`),
  validadas; modelo novo `PainelPerfil` (com histórico) e `/api/painel/perfis/<perfil>/` (GET/PUT/DELETE, só
  Administrador, auditado `painel_perfil.alterado`/`reposto`). `disposicao(u)`: pessoal → perfil → origem (campo
  `origem`). Testes `painel/tests/test_disposicao.py`.
- Ecrã: grelha de 12 colunas (`.largura-*`, `.altura-*`); editor partilhado `modulos/painel/EditorPainel.tsx` +
  `estadoEditor.ts`; modo «Arrumar» no Dashboard; Configurações → Dashboard por perfil (`DashboardPerfis.tsx`).
  Manual 16.2 (capturas 113–116).
- Correção (03/12/2026): quem tinha Dashboard pessoal (incluindo por «Arrumar») não via as alterações do perfil.
  Agora: `pessoais` (contagem) e `aplicar_a_todos` no `/api/painel/perfis/<perfil>/` (repõe os pessoais do perfil,
  histórico preservado, auditoria `painel_perfil.aplicado_a_todos`); `perfil_definido` no `/api/painel/` e aviso
  «Usar o do meu perfil» no Dashboard.

### Dashboard: cores de fundo (D-62, 03/12/2026)
- Cada quadro: `fundo` e `fundo_campos`; quadro «contadores»: `fundos` {contador: cor}. Paleta `FUNDOS` em
  `painel/views.py` (validada; «normal» não se guarda). Ecrã: listas no `EditorPainel`, classes `fundo-*`/`campos-*`
  em `estilos.css`; `preferencia()` em `estadoEditor.ts` (usada também pelo «Arrumar»). Manual 16.2 (capturas 117–118).

### Documentos e Glossário (D-63, D-64, 03/12/2026)
- **Glossário:** app `apps/glossario` (modelo `Termo`, prefixo GLO, com histórico; `/api/glossario/` com pesquisa
  `unaccent` no termo e na descrição, filtros `categoria` e `letra`, ação `opcoes`). Lista `categorias_glossario`
  em `listas_sistema.py`; ecrã `glossario` em `personalizados.ECRAS` (campos acrescentados). Ecrã
  `modulos/glossario/` (Lista, Consulta, Novo, Editar; disposição `ECRA_GLOSSARIO` registada em `ecras.ts`).
  Testes `glossario/tests/test_api.py` e `modulos/glossario/glossario.test.tsx`. Manual cap. 25.
- **Documentos:** `apps/core/documentos.py` — `/api/documentos/` (lista paginada das `LigacaoExterna` das fichas
  que o utilizador pode consultar, por ecrã de `personalizados.ECRAS`; filtros `pesquisa`, `ecra`, `tipo`,
  `tipo_documento`, `desde`, `ate`), `/api/documentos/opcoes/` e `/api/documentos/<id>/` (PATCH/DELETE com
  permissão de editar a ficha de origem; auditoria `<modelo>.ligacao_alterada`/`ligacao_removida` com `via`).
  Ecrã `modulos/documentos/Documentos.tsx`. `CAMINHOS` (personalizados.ts) passa a cobrir todos os ecrãs.
  Testes `core/tests/test_documentos.py`. Manual cap. 24 (capturas 119–123).
- Os dois módulos passam a disponíveis no menu.

### Partilhar e transferir registos (D-65, F1-06, AT-02, 04/12/2026)
- Servidor: modelo `core.MovimentoTitularidade` (migração `core.0006`; não se apaga) e `apps/core/titularidade.py`:
  `/api/titularidade/<ecrã>/<id>/` (GET estado e permissões; POST transferência/partilha/fim de partilha — executa
  se tiver TRANSFERIR/PARTILHAR no registo e o destino no seu âmbito, senão cria pedido se puder EDITAR),
  `/api/titularidade/<ecrã>/<id>/<mov>/decidir/` (aprovar/recusar/cancelar) e `/api/titularidade/pendentes/`.
  Ecrãs de `personalizados.ECRAS` exceto `SEM_TITULARIDADE`. Avisos `aprovacao_pendente` e o tipo novo
  `registo_recebido`. `registar_edicao` chamado no `update` do `RegistoViewSet` e das Entidades.
  Testes `core/tests/test_titularidade.py`.
- Ecrã: `componentes/Titularidade.tsx` (bloco «Responsável e partilhas», diálogos de pedido e decisão) em todas as
  fichas com responsável; teste `componentes/titularidade.test.tsx`. Manual cap. 26 (capturas 124–128).
- Transferência em massa e lista central de pedidos pendentes: D-76 (menu Pedidos e transferências).

### Vistas Lista, Cartões e Quadro (D-66, F2-04, AT-03, 04/12/2026)
- Servidor: ação `quadro` no `RegistoViewSet` (`apps/core/vistas.py`, `GET /api/<módulo>/quadro/`), configurada por
  `campo_quadro`, `lista_quadro` e `quadro_editavel` em cada ViewSet; mesmos filtros e permissões da lista
  (`QUADRO_MAX = 300`), colunas de `opcoes_lista`, por registo `quadro_coluna`, `versao` e `quadro_editavel`
  (permissão EDITAR). Mover = PATCH normal com versão. Testes `core/tests/test_quadro.py`.
- Ecrã: `componentes/Vistas.tsx` (`AlternarVista`, `Cartoes`, `QuadroRegistos`) e `componentes/modoVista.ts`
  (parâmetro `modo` no endereço) nas 7 listas; o quadro recebe a mesma consulta da lista, incluindo o separador.
  Teste `componentes/vistas.test.tsx`. Manual cap. 27 (capturas 129–132).

### Campos acrescentados nas listas e filtros; campos calculados (D-67, 04/12/2026)
- Servidor: `CampoPersonalizado` com `na_lista`, `nos_filtros`, `formula`, `formato` e tipo `calculado` (migração
  `configuracao` «campos_lista_filtros_calculados»). `apps/configuracao/calculos.py`: `referencias(ecra)`,
  `validar_formula` (árvore `ast` com lista branca; nunca `eval`), `calcular`/`calcular_todos` (Decimal; falta ou
  ÷0 = None). `personalizados.textos_lista` (texto por linha, em lote) e `filtrar_personalizados` (parâmetros
  `cp_…`, `cp_…__de`, `cp_…__ate`). `PersonalizadosMixin.filter_queryset` (lista, quadro, exportação) e `list`
  (acrescenta `campos_lista`); `com_personalizados` junta os calculados à ficha; relatórios mostram calculados.
  GET `/api/campos-personalizados/` devolve `referencias` e `formatos`. Testes `configuracao/test_calculados.py`.
- Ecrã: `componentes/ColunasPersonalizadas.tsx` (`CabecalhosCp`, `CelulasCp`, `FiltrosCp`) e
  `componentes/camposLista.ts` (`useCamposLista`, `textoCp`) em 17 listas; diálogo do campo com coluna, filtro,
  fórmula («Inserir campo») e formato. Teste `componentes/colunasPersonalizadas.test.tsx`. Manual A.4
  (capturas 133–136).

### Pedido de 05/12/2026: sem Cartões, Status manual, Quadro em Entidades e Angariações (D-68)
- Servidor: `QuadroMixin` (`apps/core/vistas.py`) usado pelo `RegistoViewSet` e pelas Entidades; `quadros`
  ({campo: (lista, nome)}, `?agrupar=`), `quadro_acao` (Transações: «mudar_estado»; o ecrã abre o diálogo).
  Campos novos `Entidade.classificacao`/`situacao` (listas `classificacoes_entidade`, `situacoes_entidade`) e
  `Angariacao.status` (lista `status_angariacao`); migrações `entidades.0012` e `angariacoes.0005`; filtros
  `situacao`, `classificacao` (Entidades) e `status` (Angariações). Testes em `core/tests/test_quadro.py`.
- Ecrã: `AlternarVista` só Lista/Quadro; `QuadroRegistos` com «Agrupar por» e `aoPedirMover`;
  `MoverTransacao`/`DialogoEstado` com `estadoInicial`; Entidades e Angariações com Quadro e filtros novos.
  Teste `componentes/vistas.test.tsx`. Manual cap. 27 refeito, 3, 5 e 13B (capturas 130–132, 137–139, 56).

### Pedido de 06/12/2026: campos do Excel antigo cancelados
O proprietário cancelou a integração dos campos do ficheiro «Tabelas Completo.xlsx» (Q09). Já não é pendente
(ver `DECISOES.md`, «Pendentes do proprietário»). Campos que façam falta acrescentam-se como campos personalizados.

### Pedido de 06/12/2026: colunas e filtros na Agenda, Apoio à Angariação e Agentes/Agências (D-69)
- Servidor: Agentes, Agências, guiões, objeções e reuniões já tinham `campos_lista` e filtros `cp_…` pelo
  `PersonalizadosMixin` (D-67). Agenda: `servicos.eventos(..., params=)` aplica `filtrar_personalizados("agenda")`
  aos compromissos, junta `campos_lista` a cada compromisso e, com filtro preenchido
  (`personalizados.ha_filtros_personalizados`), deixa de fora visitas, tarefas e aniversários.
  Testes em `core/tests/test_colunas_outros_modulos.py`.
- Ecrã: `ValoresCp` (linha «Nome: valor» para listas sem tabela) em `ColunasPersonalizadas.tsx`; `temFiltroCp`
  em `camposLista.ts`; Agentes/Agências (`agentes/Paginas.tsx`), Guiões, Objeções, Reuniões da oportunidade e
  Agenda (filtros, valores e aviso). Testes em `componentes/colunasPersonalizadas.test.tsx`.
- Manual: Anexo A (capturas 140 e 141). Com isto, todos os módulos com lista mostram os campos acrescentados.

### Pedido de 06/12/2026: relatório da angariação para os proprietários (D-70)
- Servidor: `apps/relatorios/relatorio_proprietario.py` (`dados()` junta imóvel, contrato, tarefas do plano de
  marketing e outras, contactos próprios/partilha, visitas com opinião, propostas com a última ronda; `gerar()` faz
  o PDF com ReportLab); ação `POST /api/angariacoes/<id>/relatorio-proprietario/` (exportar; auditoria
  `angariacao.relatorio_proprietario`); `seccoes_relatorio` nas opções das Angariações.
  Testes em `relatorios/tests/test_relatorio_proprietario.py` (conteúdo, período, permissões, sem contactos no PDF).
- Ecrã: `angariacoes/RelatorioProprietario.tsx` (período, secções com `CampoMultiplo`, mensagem) e botão na ficha.
  Teste `angariacoes/relatorioProprietario.test.tsx`.
- Manual 5.7 (capturas 142–144). **Por confirmar pelo proprietário:** a base legal para partilhar os nomes dos
  interessados com os proprietários.

### Pedido de 07/12/2026: ecrã do relatório com gráficos e impressão (D-71)
- Servidor: `relatorio_proprietario.py` ganhou `indicadores`, `mensal`, `funil`, `opiniao_media`, `compraria`
  (`_extras`), `_anonimizar` e `para_json`; secções novas `resumo` («Resumo em números») e `graficos` (o PDF
  simples salta `graficos`). Ações novas `GET relatorio-proprietario/dados/` (de, ate, nomes) e
  `POST relatorio-proprietario/impresso/` (auditoria, forma «ecrã»), ambas com exportar. Testes no mesmo ficheiro.
- Ecrã: `angariacoes/relatorio/` (`RelatorioAngariacao.tsx`, `Graficos.tsx` com colunas, barras, barra repartida
  e medidor em HTML/CSS, `formato.ts`); rota `/angariacoes/:id/relatorio`; estilos `relatorio-*`/`rel-*` e
  `@media print` (A4) em `estilos.css`. Saiu a janela `RelatorioProprietario.tsx`. Teste
  `relatorio/relatorioAngariacao.test.tsx`.
- Manual 5.7 reescrito (capturas 142–144 novas).

### Pedido de 07/12/2026: enviar, histórico, ligação e comparação do relatório (D-72)
- Servidor: modelos `angariacoes.LigacaoRelatorio` (com histórico) e `RelatorioEnviado` (só acréscimo);
  `Envio.relatorio` (o PDF vai em anexo, gerado em `comunicacao.servicos._anexos`; fornecedor com `anexos`;
  ligações clicáveis no HTML). `angariacoes/relatorio_envio.py` (ligação, histórico, envio); ações
  `relatorio-proprietario/{historico,envio,enviar,ligacoes,ligacoes/<id>}` (exportar; enviar exige criar em
  Comunicação); página pública `angariacoes/publico.py` (`/api/publico/relatorio/<codigo>/` e `/fotografia/`,
  limite `relatorio_publico`). Comparação `relatorio_proprietario.comparacao()` e parâmetros `comparacao_*`.
  Testes no fim de `relatorios/tests/test_relatorio_proprietario.py`; rotas públicas em `test_seguranca_global`.
- Ecrã: `relatorio/Partilhar.tsx` (email, ligação, histórico), `relatorio/RelatorioPublico.tsx` (rota pública
  `/relatorio/:codigo`), secção de comparação na `Folha`. Testes em `relatorio/relatorioAngariacao.test.tsx`.
- Manual 5.7 (capturas 145–148). Migrações novas: angariacoes 0006 e comunicacao 0003.

### Pedido de 07/12/2026: relatório de atividade — desenho, Resumo configurável, síntese e anexos (D-73)
- Servidor (`relatorios/relatorio_proprietario.py`): `QUADROS`, `QUADROS_PADRAO`, `CORES`, `EXTENSOES`,
  `normalizar_apresentacao()`, `_quadros()` (valores e cores já calculados), `_agrupar()`/`_por_mes()`;
  `para_json` com `nome_relatorio`, `apresentacao`, `quadros`, `grupos`, `recentes`; `gerar()` reescrito
  (síntese + anexos com `PageBreak`). Lista `cores_relatorio` (`listas_sistema.py`), parâmetros
  `relatorio_titulo` e `relatorio_recentes`. Campo `apresentacao` em `LigacaoRelatorio` e `RelatorioEnviado`
  (migração angariacoes 0007); `apresentacao` no `RelatorioProprietarioSerializer` (JSON na query de `dados/`).
  Opções do CMI com `quadros_relatorio`, `cores_relatorio`, `apresentacao_relatorio`, `extensoes_relatorio`.
  Testes D-73 no fim de `relatorios/tests/test_relatorio_proprietario.py`.
- Ecrã (`relatorio/RelatorioAngariacao.tsx`): capa nova, quadros coloridos, cartões «Atividade em destaque»,
  `Anexos` (fechados em `<details>` na página pública), editor `EditorResumo`, campo «Ao imprimir ou no PDF»;
  CSS `rel-quadro*`, `rel-destaque*`, `rel-anexos`, `relatorio-quadros*` e regras de impressão. Testes D-73 em
  `relatorio/relatorioAngariacao.test.tsx`.
- Manual 5.7 reescrito (capturas 142–144 e 148 atualizadas; 149–152 novas).

### Pedido de 08/12/2026: Atividade em destaque configurável e painel lateral independente (D-74)
- Servidor (`relatorios/relatorio_proprietario.py`): `DESTAQUES`, `DESTAQUES_PADRAO`, `_destaques()` (cartões
  já com fundo/texto); `normalizar_apresentacao()` valida também `destaques`; `para_json` com `destaques`;
  `gerar()` desenha os cartões pela ordem e cores escolhidas (texto e barras claros em fundos escuros).
  Opções do CMI com `destaques_relatorio`. Teste `test_destaques_quais_ordem_e_cor`. Sem migrações.
- Ecrã: `EditorBlocos` genérico (quadros e destaques), cartões `.rel-destaque.preenchido`; `.relatorio-config`
  com `position: sticky`, altura máxima do ecrã e deslocamento próprio (`overscroll-behavior: contain`).
  Testes D-74 em `relatorio/relatorioAngariacao.test.tsx`.
- Manual 5.7: secção «Atividade em destaque: quais cartões, ordem e cores» e nota do painel (capturas 153–154).

### Pedido de 08/12/2026: paleta de cores do Dashboard alargada (D-75)
- Servidor (`painel/views.py`): `FUNDOS_SUAVES`, `FUNDOS_FORTES`, `FUNDOS` (24 chaves; as antigas mantêm-se);
  `_opcoes()` envia `forte` em cada cor. Testes `test_paleta_alargada_suaves_e_fortes` e
  `test_cada_cor_tem_estilo_no_ecra` (garante que cada chave tem `.fundo-*` e `.campos-*` no CSS).
- Ecrã: `estilos.css` — cada `.fundo-*`/`.campos-*` define fundo, borda e cor do texto (`--texto-cfg`,
  `--campo-texto`); a cor do contador prevalece sobre a dos campos. `EditorPainel.tsx` — `OpcoesFundo` com
  `<optgroup>` «Tons suaves»/«Tons fortes». Teste D-75 em `painel/painel.test.tsx`.
- Manual 16 («Cores de fundo», captura 155). Sem migrações.

### Pedido de 08/12/2026: pequenas melhorias (D-76)
- (a) Colunas/filtros de campos acrescentados na Agenda, Apoio e Agentes/Agências: já feitos em D-69.
- (b) `configuracao/personalizados.py`: `rotulos_ecra()` e `nomear_alteracoes()` (acrescenta `nome` aos campos
  renomeados no histórico de `core/vistas.py` e `entidades/views.py`). Ecrã: `useNomesLista()` em
  `componentes/disposicao.ts`, usado nos títulos das colunas de 17 listas; `Ficha.tsx`/`EntidadeConsulta.tsx`
  mostram `a.nome`. Testes `test_historico_usa_os_nomes_alterados` e `colunasPersonalizadas.test.tsx`.
- (c) `core/titularidade.py`: `em_massa` (`/api/titularidade/em-massa/`; GET pessoas/destinos/prévia, POST atómico
  com `confirmar_total`, âmbito, auditoria `titularidade.transferencia_em_massa`, um aviso). Ecrã
  `modulos/responsaveis/Responsaveis.tsx` (menu Organização → Pedidos e transferências, chave `responsaveis`).
  Testes `test_transferencia_em_massa_*` e `responsaveis.test.tsx`. Manual cap. 26 (capturas 156–157).
- (d) `importacao/destinos.py`: destinos `angariacoes`, `visitas`, `propostas` (ronda inicial via `ronda_*`);
  duplicados em `servicos._duplicados_outros`. Migração só de `choices`. Teste
  `test_cmi_visitas_e_propostas_como_destinos`. Manual cap. 22.
- (e) `painel/cores.py` + lista de sistema `cores_dashboard` (categorias = chaves das cores); `_opcoes()` segue a
  ordem/ativos da lista e mantém cores já guardadas; `_validar_cores()` recusa cores inativas novas. Teste
  `test_cores_vem_da_lista_configuravel`. Manual 16 (captura 158).

### Pedido de 10/12/2026: agentes, responsáveis e origem (D-77)
- (a) `agentes`: sem `utilizador` no serializer/vistas/ecrã (coluna mantida, sem uso); `tipo_categoria`, filtro
  `categoria_tipo`; `validar_categoria_agente()`. Lista `tipos_agente` com categorias rede/externa (migração
  `configuracao/0015`, desativa «Consultor» sem categoria). Teste `test_tipos_de_agente_com_categoria_e_filtro`.
- (b) `imoveis/serializers.py`: responsável de Rede/Externa validado pela categoria; ecrã pesquisa com
  `procurarCategoria()`. Manual cap. 4.
- (c) `componentes/Titularidade.tsx`: `dl.grelha-dados.titularidade` com `div.dado` (captura 161, cap. 26).
- (d) Lista de sistema `origens_negocio`; campos `imovel_origem`, `cliente_origem`, `cliente_nome` (entidade
  opcional) em Visita, Proposta e Transação (migrações visitas 0005, propostas 0004, transacoes 0002). Regra
  única em `visitas/servicos.derivar_responsaveis`; Transação copia da proposta. Nomes de cliente em comissões,
  tarefas, automações e relatório do proprietário caem para `cliente_nome`. Ecrã: `ClienteNegocio.tsx`,
  `CampoResponsavelVisita` com `categoria`. Testes `test_imovel_nao_registado_rede_ou_externo`,
  `test_cliente_da_rede_ou_externo_so_com_nome`, `test_comprador_da_rede_ou_externo_e_transacao`. Manual 8, 9,
  10, 18 e A (capturas 159–160).
- **Falta:** verificação pelo proprietário; o Administrador confirmar o Tipo de cada agente na VPS.
- Uniformização (10/12/2026): o campo «O imóvel é» passa a chamar-se **«Angariação»**, como nos Imóveis
  (ecrã, disposição, `verbose_name` — migrações visitas 0006, propostas 0005, transacoes 0003, só nome).

### Piloto (11/12/2026) — passo 1, Entidades (D-78)
- Pré-teste automático repetido: 154 páginas no PC e no telemóvel simulado, sem problemas; percurso automático aprovado.
- `entidades/servicos.py`: `primeiros_nomes_parecidos()` (trigramas sem acentos, limiar 0,3) filtra o motivo «nome».
  Teste `test_nome_parecido_exige_primeiro_nome_parecido`.
- `core/paises.py` (245 países, nomes pt-PT do CLDR); lista de sistema `paises_fiscais` (categorias = códigos ISO).
  `EntidadeSerializer.validate` só aceita países ativos da lista (valor gravado mantém-se); `nomes.pais_fiscal`.
  Ecrã: `CampoSelecao` no formulário, nome na consulta. Testes `test_pais_fiscal_da_lista_configuravel` e
  `entidades.test.tsx`. Manual 3 e A; incidentes 1 e 2 em `PILOTO_ACEITACAO.md`.
- Países fiscais com os 245 países (Portugal em primeiro, depois alfabético sem acentos: `core/paises.ordem_paises`) e
  descrição simples; migração `configuracao/0016` acrescenta os em falta a uma lista já existente.

### Piloto (13/12/2026) — passo 3: forma de tratamento (D-79)
- Lista `formas_tratamento` com categorias masculino/feminino (`CAT_TRATAMENTO`, migração `configuracao/0017`).
- `apoio_angariacao/contactos.valores` devolve `genero`; o contexto do Contactar traz `entidade.singular`,
  `forma_tratamento`, `pode_editar` e `formas_tratamento`. Teste `test_tratamento_feminino_e_escolha_no_contactar`.
- Ecrã: `preencher()` (apoio-angariacao/api.ts) com artigo e frases no feminino; sem tratamento só o nome.
  `Contactar.tsx`: título com a forma de tratamento da ficha e aviso com ligação «Indicar na ficha» quando falta
  (15/12/2026: retirado o seletor no Contactar, a pedido do proprietário). Entidade:
  `forma_tratamento` no bloco Identificação (disposição de origem; uma disposição já gravada pelo Administrador
  mantém a posição antiga). Testes em `contactar.test.tsx`. Manual 3, 21 e A; incidente 3 do piloto.

### Piloto (15/12/2026) — passos 3 e 4 aprovados; passo 5, CMI (D-80)
- Parâmetro `cmi_taxa_iva_omissao` (23): `AngariacaoSerializer.create` usa-o quando o pedido não traz `taxa_iva`;
  `opcoes` devolve `taxa_iva_omissao`; `AngariacaoFormulario` preenche-o num CMI novo. Teste
  `test_taxa_iva_por_omissao_configuravel`.
- `apoio_angariacao/reunioes.imoveis_possiveis()`: CMI do imóvel da oportunidade ou, sem imóvel ligado, dos imóveis
  do proprietário; `opcoes` filtra por permissão e devolve `oportunidade_tem_imovel`; ao ligar sem imóvel, a
  reunião fica com o imóvel do CMI. Teste `test_cmi_quando_a_oportunidade_nao_tem_imovel_ligado`.
- Manual 5, 21 e A; incidentes 4 e 5 do piloto.

### Piloto (15/12/2026) — passo 5 aprovado; passo 6, filtros nas Tarefas (D-81)
- `TarefaViewSet.filtros`: `estado`, `prioridade`, `categoria`, `responsavel` (só números; senão 400),
  `prazo_desde`/`prazo_ate` (datas ISO; senão 400) e `sem_prazo=1`. `opcoes` devolve `responsaveis` (quem tem
  tarefas visíveis). Teste `test_filtros_da_lista`.
- Ecrã: `modulos/tarefas/FiltrosTarefas.tsx`, usado em `TarefasCentral` (sem Estado no Quadro; o pedido do Quadro
  ignora `estado`) e em `TarefasLista` (Pós-Venda); «Limpar filtros». Teste vitest. Manual 13B; incidente 6.

### Piloto (15/12/2026) — passo 6 aprovado; passo 7, localizações oficiais e códigos postais (D-82)
- `localizacao/caop.py` (`ler`, `carregar`, usados pelo comando `importar_caop` — que sem argumento usa o ficheiro
  oficial — e pela migração `0002_caop2025`); `dados/caop2025.csv` (DGT, obtido a 15/12/2026 do serviço
  `infogeo.dgterritorio.gov.pt`: FreguesiaCAOP2025 + Madeira + 3 grupos dos Açores; ver `dados/LEIA-ME.md`).
  DICOFRE alfanumérico nos 2 últimos. Testes ajustados (a base de testes já tem a CAOP oficial).
- `localizacao/ctt.py` + modelo `CodigoPostal` (migração `0003`): `texto_do_ficheiro` (zip/txt, latin-1),
  `agrupar` (por CP7), `importar` (substitui tudo, atómico). API `codigos-postais/?pesquisa=` (prefixo de código
  ou palavras sem acentos ≥ 3 letras; 20 resultados) e `codigos-postais/importacao/` (GET estado; POST só com
  ADMINISTRAR em configuracoes; auditoria). Comando `importar_codigos_postais`. Ficheiro real (325 mil linhas,
  191 816 códigos) importado em ~15 s; pesquisa < 70 ms. Testes em `localizacao/test_codigos_postais.py`.
- Ecrã: `componentes/CampoCodigoPostal.tsx` (+ `codigosPostais.ts`), usado em Entidades, Imóveis e Agências;
  `SeletorLocalizacao` com `sugestao` (distrito/concelho). `configuracoes/CodigosPostais.tsx` (separador
  «Códigos postais»). Testes vitest. Manual 3, 4 e A.7; incidente 7 do piloto.
- Ambiente de desenvolvimento novo «crmvalormaximo» (acesso a `infogeo.dgterritorio.gov.pt`).

### Piloto (15/12/2026) — passo 7: freguesia opcional, Oportunidades com localização e compradores (D-83)
- `localizacao/morada.py`: `LocalizacaoMixin` (campos `concelho`, `freguesia`, `localizacao` só leitura com
  `distrito/concelho/freguesia` e ids; `acertar_localizacao`), `localizacao_json`, `texto_localizacao`. Usado nos
  serializadores de Entidades, Imóveis, Agências e Oportunidades. Novo FK `concelho` (PROTECT) nesses 4 modelos e
  `codigo_postal`/`freguesia` nas Oportunidades; migrações `entidades/0013`, `imoveis/0011`, `agentes/0003`
  (com cópia do concelho da freguesia) e `oportunidades/0006`. Auditoria inclui `concelho_id`.
- Correspondências: `local_do_imovel`, `avaliar_localizacao` (freguesia pedida + imóvel só com concelho →
  desconhecido); imóveis sem operação entram com critério `operacao` desconhecido (obrigatório por confirmar).
  `apoio_angariacao/reativa.py`: `avaliar_oportunidade` usa concelho/freguesia da oportunidade;
  `compradores_para_oportunidade`; ação `oportunidades/{id}/compradores-compativeis/` (CONSULTAR; sem permissão
  em Procuras devolve lista vazia). Converter copia código postal e localização. Relatórios (ficha do imóvel,
  relatório ao proprietário), marketing de entidades (filtro por concelho) e importação ajustados.
- Ecrã: `componentes/local.ts` (`Local`, `localDoRegisto`, `localDoCodigoPostal`, `textoLocalizacao`);
  `SeletorLocalizacao` controlado (três listas sempre visíveis, freguesia «(opcional)»); `CampoCodigoPostal`
  desliza para mostrar a lista (acima da barra Guardar, `z-index`). Oportunidades: campos `codigo_postal` e
  `freguesia` (localização) no bloco Imóvel; bloco «Compradores compatíveis» (`CompradoresDaOportunidade`, em
  `imoveis/ProcurasCompativeis.tsx`). Testes: `localizacao/test_morada.py`; vitest Entidades e Oportunidades.
  Verificado no navegador (PC e telemóvel) com dados fictícios. Manual 3, 4, 6, 7 e 18; incidente 8.
- Incidente 9: `CampoCodigoPostal`, sem resultados, consulta o estado da importação e, se a lista dos CTT
  estiver vazia, diz para a carregar (Configurações → Códigos postais) ou pedir ao Administrador. Chave da
  pesquisa passa a `['codigos-postais', 'pesquisa', termo]` (não colide com o estado). Teste vitest.

### Piloto (16/12/2026) — passo 7: código postal preenche a rua (D-84)
- `ctt.py`: guarda todas as ruas (`arruamentos` separado por « · »; `ruas_do_codigo` lê também importações antigas
  com « …»). `views.codigos_postais`: campo `rua`; código completo ou palavras → uma linha por rua (palavras que não
  são da localidade filtram as ruas; ruas com todas as palavras primeiro; até 200 códigos analisados nas pesquisas
  por palavras, < 30 ms com o ficheiro real); parte do código → uma linha por código, `rua` só se for a única.
  Testes em `test_codigos_postais.py`. Ecrã: `CampoCodigoPostal` mostra a rua; Entidades/Imóveis/Agências
  preenchem `rua` ao escolher. Verificado no navegador com o ficheiro real. **Na VPS: reimportar o ficheiro dos
  CTT** para ficarem todas as ruas (os códigos com mais de 8 ruas tinham só 8). Manual 3, 4 e A.7; incidente 10.
- Incidente 11: ao escolher o código postal, a localidade passa sempre a ser a do código (Entidades, Imóveis,
  Agências, Oportunidades); teste vitest em Entidades; verificado no navegador.
- Incidente 12: `CampoCodigoPostal` guarda o código anterior (ao focar/escolher) e passa `outroCodigo` a `aoEscolher`;
  Entidades/Imóveis/Agências apagam a rua quando muda o código e o novo não traz rua. Testes vitest (rua antiga
  sai; rua escrita antes do 1.º código fica). Verificado no navegador (novo, gravado, Agência, Entidade) com o
  caso 4100-003 → 3100-009. Versão no menu lateral: `infra/instalar-vps.sh` escreve `frontend/.env.local`
  (`VITE_VERSAO`, fora do Git) antes de construir; `Layout.tsx` mostra-a. Agentes/Agências: filtros numéricos
  inválidos → 400 (antes 500); teste.

### Versões do CRM (16/12/2026) — D-85, versão 2026.12.16-1
- `frontend/src/versao.ts` (`VERSAO`) + `documentacao/VERSOES.md` (teste `src/versao.test.ts`: formato e linha no
  topo). `vite.config.ts` emite `versao.json` (não fica no precache do service worker). `app/AvisoVersaoNova.tsx`:
  compara com `/versao.json` (no-store; ao abrir, ao focar, a cada 5 min) e mostra «Atualizar agora» (atualiza o
  service worker e recarrega). Menu lateral: «Versão X (git)». Testes vitest; verificado com a compilação real:
  instalar versão nova por cima → recarregar normal mantinha a antiga → o botão passa para a nova.
- Regra em `CLAUDE.md`: cada atualização muda a versão e acrescenta a linha em VERSOES.md.

### Visita «Realizada» e a hora (17/12/2026) — D-86, versão 2026.12.17-1
- Piloto passo 8, incidente 13: `visitas/serializers.py` recusa «Realizada» numa visita de hoje cuja hora de
  entrada ainda não chegou (`timezone.localtime()`, Lisboa). Teste com `mock.patch` da hora (8:55 → recusa às 11:00;
  11:05 → aceita; sem hora → aceita). Testes que criavam visitas realizadas de hoje às 10:00 passam a usar 00:00.

- Piloto passo 8 (Visita) aprovado A/A em 17/12/2026, com o incidente 13 corrigido (versão 2026.12.17-1).

### Visita → proposta (17/12/2026) — incidente 14, versão 2026.12.17-2
- `VisitaSerializer.proposta` ({id, referencia} da proposta ativa gerada da visita, como `transacao` na proposta);
  `VisitaConsulta` mostra «Abrir proposta PRP-…» em vez de «Gerar Proposta». Testes: propostas/test_api
  (campo na visita) e vitest visitas (botão com e sem proposta).

### Sem «ronda» nas propostas (17/12/2026) — D-87, versão 2026.12.17-3
- `Ronda.designacao` («Proposta»/«Contraproposta») exposta no `RondaSerializer`; `PropostaConsulta` mostra
  «Proposta · Comprador», botão «+ Nova proposta / contraproposta», «Registar»; disposição, relatório ao
  proprietário («Última negociação»), manual 9/10/21/22. Migração 0006 só muda o `verbose_name` (sem SQL).
  O modelo `Ronda`, o URL `rondas/` e as ações de auditoria mantêm o nome interno.

- Piloto passo 9 (Proposta) aprovado A/A em 17/12/2026, com o incidente 14 corrigido e D-87 (sem «ronda»), versão 2026.12.17-3.

### Escritura marcada (17/12/2026) — incidente 15, versão 2026.12.17-4
- `transacoes/servicos.validar_mudanca`: ao passar a «Escritura marcada», `data_escritura_prevista` ≥ hoje e ≥
  `data_cpcv`; ao concluir (venda), `data_escritura` ≥ `data_cpcv`. Teste
  `test_escritura_marcada_nao_no_passado_nem_antes_do_cpcv`. O diálogo «Mudar estado» já mostra o erro no campo.
- Incidente 16 (mesma versão): `servicos.validar_datas_efetivas` — `data_cpcv`/`data_escritura` ≥ data da proposta
  aceite (máx. das datas das propostas/contrapropostas); usada em `validar_mudanca` e no `validate` do
  `TransacaoSerializer` (edição). Teste `test_datas_efetivas_nao_antes_da_proposta_aceite`; testes das tarefas
  ajustados (proposta anterior ao CPCV).

### Datas e automatismos Visita → Proposta → Transação (18/12/2026) — D-88, versão 2026.12.18-1
- Revisão pedida pelo proprietário (incidentes 17 e 18). `Proposta.data_aceitacao` (migração 0007 preenche as
  aceites a partir do `HistoricalProposta`, ou da última ronda) e `data_base_transacao`. `PropostaSerializer.
  _validar_aceitacao`: hoje por omissão, não futura, ≥ última ronda; ao sair de «Aceite» apaga-se; com transação
  não pode sair de «Aceite». `RondaSerializer`: previstas/validade ≥ `data` da ronda (também na edição parcial).
- Transações: `servicos.validar_datas_proposta` (previstas e efetivas ≥ data de aceitação) usada em
  `validar_mudanca` e no `validate`; escritura prevista ≥ CPCV previsto. CPCV opcional (já era; teste).
  `diferencas_proposta`/`DADOS_DA_PROPOSTA` + ações `diferencas-proposta` (GET) e `atualizar-da-proposta`
  (POST, só as chaves confirmadas, pelo serializer, auditoria `transacao.atualizada_da_proposta`).
- Frontend: «Data de aceitação» na disposição/formulário/consulta da proposta (aviso de validade expirada);
  `transacoes/AtualizarDaProposta.tsx` (diálogo), aberto na proposta depois de corrigir uma proposta/contraproposta
  e a partir do aviso na transação. `formatar.hojeIso`. Verificado no navegador (contraproposta sem CPCV →
  diálogo → transação atualizada; CPCV antes da aceitação recusado).
- Visitas: sem alterações (regras de data/hora de D-86; a proposta só se gera de visita realizada, logo a data
  da proposta é sempre ≥ à da visita).

### Propostas, visitas e transações (19/12/2026) — D-89, versão 2026.12.19-1
- Propostas: `RondaSerializer._validar_data` (não futura, ≥ ronda anterior e visita de origem, ≤ seguinte e
  `data_aceitacao`); `PropostaSerializer.validate` valida a `ronda_inicial` contra a visita. Frontend: campo «Data da
  proposta/contraproposta» em `CamposRonda` (só enviado se preenchido); `AceitarProposta.tsx` (botão «Aceitar»).
- Visitas: `Visita.mantem_interesse` (lista `sim_nao`, migração), só com estado realizada; `servicos.
  registar_visitou_imovel_contacto` e `aplicar_mantem_interesse` (auditoria `entidade.alterado`/`interesse.alterado`);
  ação `proposta-aceite?imovel=` (aviso no formulário quando a data da visita é posterior à aceitação).
- Transações: `destroy` com motivo obrigatório, bloqueado com comissão ativa, aplica os efeitos a desfazer
  confirmados (`efeitos_a_desfazer`) e envia para a lixeira (auditoria `transacao.lixeira`); ação `antes-de-eliminar`;
  `EliminarTransacao.tsx`. Transações concluídas já podem ir para a lixeira.
- Testes backend e vitest novos; verificado no navegador (Aceitar, aviso na visita, diálogo de eliminar).

### Repartição da comissão por componentes (20/12/2026) — D-90, versão 2026.12.20-1
- Cálculo inalterado (D-48). `comissoes/servicos.resumo` acrescenta `total_componentes`, `total_agencias` (nas
  componentes em partilha, o valor da agência é a componente inteira) e `total_consultores`.
- `ComissaoConsulta.TabelaReparticao`: colunas Componente · Valor Componente · Valor Agência · Consultor (com a regra
  da 2.ª fase) · Valor Consultor; rodapé «Totais»; em partilha só o valor da agência. «Repartição» em `Dado largo`;
  o campo `beneficiarios` da disposição deixa de desenhar a lista na consulta (continua na edição).
- «lado» → «componente» nos rótulos (comissões, Equipa, parâmetro `comissao_reparticao_angariacao`); migrações
  `comissoes/0002` e `contas/0007` só com nomes/escolhas (sem alteração de dados).
- Versão 2026.12.20-2: «Editar repartição» passa do cabeçalho para o separador Repartição (campo `lados`, por baixo da tabela).

### Documento do consultor: base proposta e retenção pela taxa (20/12/2026) — D-91, versão 2026.12.20-3
- `DocumentoConsultor.taxa_retencao` (migração `faturacao/0002_taxa_retencao`); `DocumentoSerializer.validate`
  calcula `retencao = arred(base × taxa / 100)` quando a retenção não é enviada (na criação ou ao mudar base/taxa);
  bloqueada com pagamentos; auditada. `resumo_consultores` devolve `base_por_faturar` (a receber − bases registadas).
- `DocumentoFormulario`: base proposta (prestação ou `base_por_faturar`) ao abrir/escolher consultor/prestação;
  campo «Taxa de retenção na fonte (%)»; mudar base/taxa limpa IVA/retenção (= calculado no servidor).

### Retenções do documento do consultor (21/12/2026) — D-92, versão 2026.12.21-1
- `DocumentoConsultor.taxa_seguranca_social`/`seguranca_social` (migração `faturacao/0003_seguranca_social`);
  `liquido` = total − retenção − SS, usado em `a_pagar`, `resumo_consultores` e `painel/metricas`. O serializer
  calcula retenção e SS pela taxa (quando o valor não é enviado), recusa retenções > total.
- `DocumentoFormulario`: IVA, retenção e SS com o mesmo aspeto — o campo mostra o valor calculado (pré-visualização em
  cêntimos) e só é enviado se o utilizador o escrever; na edição, um valor gravado igual ao calculado não conta como
  manual. «Total do documento» (só leitura) no formulário; disposição com taxa+valor lado a lado.
- Piloto (21/12/2026): passos 10 (Transação), 11 (Comissão) e 12 (Fatura e recebimento) aprovados pelo proprietário (A/A). Segue-se o passo 13 (Pós-Venda).
- Piloto (21/12/2026): passo 13 (Pós-Venda) aprovado (A/A). Segue-se o passo 14 (Dashboard e Estatísticas).- Versão 2026.12.21-2: `apoio_angariacao/estatisticas._dias_ate_venda` usa `Coalesce(data_aceitacao, última ronda)` (D-88); teste em `test_dias_ate_venda_e_carteira`.

### Conceito de transação: pleno = 2, partilha = 1 (21/12/2026) — D-93, versão 2026.12.21-3
- `Transacao.componentes_nossas`/`regime_negocio` (consultor_imovel → angariação; consultor_comprador → venda),
  exposto nos serializers (lista e ficha); campo «Negócio» na disposição e coluna na lista.
- `painel/metricas._linhas_transacoes`: uma linha por componente nossa; comissão = `valor_do_lado`; filtros de
  equipa/responsável pelo consultor da componente; o consultor conta as suas componentes mesmo sem ver a ficha.
  `volume_este_mes` pelas mesmas linhas. Testes `test_pleno_conta_duas_transacoes...` e ajustes AT-06.
- Contagens «por estado» continuam a contar fichas (negócios).
- Piloto: passo 14 aprovado (A/A) em 21/12/2026. Segue o passo 15 (Tarefas e Agenda).
