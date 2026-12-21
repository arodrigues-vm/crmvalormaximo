# F5-06 — Piloto e aceitação formal

Última etapa antes de usar dados reais (Plano V1.0, cap. 33). O teste é feito **por si**, no PC e num telemóvel real,
com dados **fictícios**, no CRM da VPS. Eu corrijo o que falhar.

**Dados reais e publicação só depois da sua autorização formal (no fim deste documento).**

## 0. Pré-teste automático (feito antes do seu teste)

Feito a 02/12/2026, com dados fictícios, para encontrar e corrigir problemas antes do teste manual:

- **Todos os ecrãs** (60 páginas: listas, fichas, formulários novos, Configurações, Apoio à Angariação, Importação)
  abertos no **PC** e num **telemóvel simulado (iPhone 13)**. Sem erros de página nem respostas de erro do servidor.
- **Corrigido no telemóvel:** os botões da ficha (ex.: compromisso da Agenda) saíam do ecrã → passam para outra linha;
  a «Disposição dos ecrãs» era mais larga do que o ecrã → os controlos passam a várias linhas.
- **Percurso integral automático** (`backend/apps/core/tests/test_percurso_piloto.py`), corre em cada atualização:
  Entidade → Imóvel → Oportunidade → Contactar → Reunião (com lembrete) → CMI → Plano de Marketing → Procura →
  Correspondências → Visita → Proposta (contraproposta, aceitação) → Transação (CPCV, escritura, efeitos) → Pós-Venda →
  Comissão → Prestações → Fatura do consultor → Recebimento → Estatísticas. **Aprovado.**

**Repetido a 11/12/2026** (depois das alterações D-72 a D-77): varrimento automático de **154 páginas** (145 tipos
de ecrã, incluindo fichas e formulários) no PC e num telemóvel simulado (iPhone 13) — sem erros de página, sem
respostas de erro do servidor e sem ecrãs mais largos do que o telemóvel. Percurso integral automático: **aprovado**.

O teste manual abaixo continua necessário: confirma a utilização real, no seu computador e no seu telemóvel.

## 1. Antes de começar

- [x] F5-03: verificação da VPS feita (concluída a 01/12/2026), sem «ATENÇÃO» por resolver ou com cada uma aceite (`VPS_VERIFICACAO.md`).
- [x] F5-04: cópias automáticas instaladas (concluída a 02/12/2026), cópia no OneDrive e **ensaio de reposição** registado
      (`COPIAS_SEGURANCA.md`).
- [ ] F5-05: regras de conservação e anonimização validadas pelo jurista (ou decisão de adiar, registada).
      Até lá, a anonimização fica desligada e os prazos de conservação vazios (nada é apagado).
- [ ] Utilizadores do piloto criados, com os perfis certos. Os Administradores têm a verificação em dois passos.

## 2. Percurso completo (no PC e no telemóvel)

Use nomes com «(ensaio)» em todos os registos do piloto (ex.: «Maria Teste (ensaio)»), para os reconhecer e
retirar antes de importar os dados reais.

Marque **A** (aprovado), **R** (reprovado) ou **P** (pendente). Se reprovar, escreva o n.º do incidente.

| # | Passo | PC | Telemóvel | Incidente |
|---|---|---|---|---|
| 1 | Criar uma **Entidade** (proprietário) com telefone e email | A | A | 1, 2 (corrigidos) |
| 2 | Criar o **Imóvel** e ligar o proprietário | A | A | |
| 3 | Oportunidade → **Contactar** com guião → reunião marcada → tarefa «Confirmar reunião» | A | A | 3 (corrigido) |
| 4 | **Reunião de angariação** com checklist e resultado | A | A | |
| 5 | Criar o **CMI** a partir do imóvel e ligá-lo à reunião | A | A | 4, 5 (corrigidos) |
| 6 | **Plano de Marketing** do CMI | A | A | 6 (corrigido) |
| 7 | Criar uma **Procura** (comprador) e ver as **Correspondências** | A | A | 7 a 12 (corrigidos) |
| 8 | **Visita** ao imóvel | A | A | 13 (corrigido) |
| 9 | **Proposta** a partir da visita, contrapropostas, aceitar | A | A | 14 (corrigido); D-87 |
| 10 | **Transação** a partir da proposta, estados até à escritura | A | A | 15 a 19 (corrigidos); D-88, D-89 |
| 11 | **Comissão** calculada e repartida | A | A | 20 (corrigido); D-90 |
| 12 | **Fatura externa** do consultor e **recebimento** | A | A | 21, 22 (corrigidos); D-91, D-92 |
| 13 | **Pós-Venda**: tarefas criadas depois da escritura | A | A | |
| 14 | **Dashboard** e **Estatísticas** (incluindo as da angariação) com os números do percurso | A | A | Incidente 23 (conceito de transação, D-93) |
| 15 | **Tarefas** e **Agenda** (dia, semana, mês) | | | |
| 16 | **Notificações**: sino, email e telemóvel | | | |
| 17 | **Relatórios**: Excel, CSV, PDF e ficha do imóvel em PDF | | | |
| 18 | **Configurações**: mudar uma lista, um parâmetro e a disposição de um ecrã | | | |
| 19 | **Importação**: um ficheiro pequeno de ensaio (cap. 22) | | | |
| 20 | **Permissões**: um Consultor não vê os registos de outra equipa | | | |
| 21 | **RGPD**: descarregar os dados de uma entidade de ensaio | | | |

## 3. Critérios de aceitação AT-01 a AT-16

O estado de cada critério está em `MATRIZ_ACEITACAO.md`. Para aprovar:
- todos os critérios **críticos** aprovados;
- cada pendente com justificação e **aceite expressamente** por si.

## 4. Registo de incidentes

| N.º | Data | Passo | O que aconteceu | Gravidade (crítica / alta / média / baixa) | Responsável | Correção | Estado |
|---|---|---|---|---|---|---|---|
| 1 | 11/12/2026 | 1 | «Possíveis duplicados» avisava por nome semelhante pessoas com primeiro nome diferente (Maria × Duarte Ferreira) | baixa | Claude | D-78: o aviso por nome exige também primeiro nome parecido | Corrigido |
| 2 | 11/12/2026 | 1 | «País fiscal» era texto livre (contra D-34) | baixa | Claude | D-78: lista suspensa da lista configurável «Países fiscais» | Corrigido |
| 3 | 13/12/2026 | 3 | Os guiões tratavam sempre por «senhor» (forma de tratamento escondida em Dados pessoais e sem género) | média | Claude | D-79: forma de tratamento no bloco Identificação e no Contactar, com género; textos ajustados ao feminino; sem tratamento só o nome | Corrigido |
| 4 | 15/12/2026 | 5 | A taxa de IVA do CMI vinha vazia | baixa | Claude | D-80: preenchida com o parâmetro «Taxa de IVA por omissão nos CMI» (23%) | Corrigido |
| 5 | 15/12/2026 | 5 | Na reunião, o CMI criado não aparecia para ligar (oportunidade sem imóvel ligado) | média | Claude | D-80: aparecem também os CMI dos imóveis do proprietário; mensagem explica | Corrigido |
| 6 | 15/12/2026 | 6 | Na lista de Tarefas só havia o filtro «Tipo»: faltavam filtros (estado, responsável, prazo…) | baixa | Claude | D-81: filtros por Estado, Prioridade, Categoria, Responsável e Prazo, e «Limpar filtros» | Corrigido |
| 7 | 15/12/2026 | 7 | Nos critérios da Procura, o campo «Concelhos» não encontrava nenhum concelho (a lista oficial nunca tinha sido carregada); faltava pesquisa por código postal | alta | Claude | D-82: CAOP 2025 instalada automaticamente; códigos postais dos CTT importáveis em Configurações, com pesquisa no campo Código postal | Corrigido |
| 8 | 15/12/2026 | 7 | Pesquisa por código postal «não funcionava» em Entidades e Imóveis (a localização sem freguesia não ficava gravada); faltavam código postal e localização nas Oportunidades e o cruzamento com compradores; «imóveis compatíveis» das Procuras sem resultados (imóveis sem operação eram excluídos sem aviso) | alta | Claude | D-83: freguesia opcional (basta distrito e concelho) em todos os módulos; Oportunidades com código postal, localização e «Compradores compatíveis»; imóveis sem operação aparecem «por confirmar»; lista do código postal visível acima da barra Guardar | Corrigido |
| 9 | 15/12/2026 | 7 | Na VPS, o Código postal dava «Sem resultados» (ex.: 4000-101): a lista dos CTT ainda não tinha sido carregada nessa instalação | média | Claude / proprietário | Mensagem clara quando a lista não está carregada (diz onde carregar); carregar o todos_cp.zip em Configurações → Códigos postais (manual A.7) | Corrigido (verificado pelo proprietário em Imóveis, 16/12/2026) |
| 10 | 16/12/2026 | 7 | Melhoria pedida: ao escolher o código postal, preencher também a rua (evita erros de escrita) | baixa | Claude | D-84: lista com uma linha por rua dos CTT; ao escolher preenche a rua | Corrigido |
| 11 | 16/12/2026 | 7 | Ao mudar o código postal, a localidade já preenchida não mudava | média | Claude | D-84: a localidade passa a ser sempre a do código postal escolhido (Entidades, Imóveis, Agências e Oportunidades) | Corrigido |
| 12 | 16/12/2026 | 7 | Ao mudar de 4100-003 para 3100-009 (Imóvel), a localidade ficou «Maia» e a rua do código antigo ficou | média | Claude | A localidade já era corrigida na versão 73fb2aa (a VPS ainda mostrava a versão anterior ou guardada pelo navegador); a rua antiga passa a ser apagada ao mudar de código; versão instalada visível no menu lateral; filtro inválido em Agentes dava erro 500, agora 400 | Corrigido |
| 13 | 17/12/2026 | 8 | Às 8:55 era possível marcar como «Realizada» uma visita de hoje às 11:00 (a regra só via a data, não a hora) | média | Claude | D-86: numa visita de hoje, «Realizada» só depois da hora de entrada (hora de Lisboa); sem hora de entrada conta só a data. Versão 2026.12.17-1 | Corrigido |
| 14 | 17/12/2026 | 9 | Depois de gerar a proposta, a ficha da visita continuava a mostrar «Gerar Proposta» (ao carregar, dizia que já existia a PRP-000002) | baixa | Claude | A ficha da visita mostra «Abrir proposta PRP-…» quando a proposta já existe. Versão 2026.12.17-2 | Corrigido |
| 15 | 17/12/2026 | 10 | Em «Mudar estado → Escritura marcada» era aceite uma data anterior a hoje (ex.: 15/12/2026, antes do próprio CPCV de 17/12/2026) | média | Claude | A data marcada não pode ser anterior a hoje nem ao CPCV; a escritura feita não pode ser anterior ao CPCV. Versão 2026.12.17-4 | Corrigido |
| 16 | 17/12/2026 | 10 | As datas efetivas do CPCV e da escritura podiam ser anteriores à data da proposta aceite (ex.: TRA-000001) | média | Claude | Recusadas na mudança de estado e ao editar a transação (a data da proposta aceite é a da sua última proposta ou contraproposta). Versão 2026.12.17-4 | Corrigido |
| 17 | 18/12/2026 | 10 | Ao corrigir a contraproposta (apagar a data prevista do CPCV), a transação não refletia a alteração | média | Claude | D-88: o CRM mostra as diferenças e propõe «Atualizar a transação» (na proposta, ao gravar, e na transação, com aviso). Versão 2026.12.18-1 | Corrigido |
| 18 | 18/12/2026 | 10 | «CPCV assinado» com data anterior à proposta aceite era aceite (o CRM não guardava a data de aceitação) | alta | Claude | D-88: Data de aceitação na proposta; CPCV e escritura (previstas e efetivas) nunca antes dela; revisão das datas de visitas, propostas e transações. Versão 2026.12.18-1 | Corrigido |
| 19 | 19/12/2026 | 10 | Pedidos do proprietário: data da proposta/contraproposta, botão «Aceitar», aviso de visita depois de proposta aceite, «Visitou o imóvel de contacto» automático, «Mantém interesse», eliminar transação com motivo | média | Claude | D-89. Versão 2026.12.19-1 | Corrigido |
| 20 | 20/12/2026 | 11 | Repartição da comissão confusa: «Repartição» em duas linhas; tabela com nomes pouco claros (lado, total nosso) e resumo dos consultores repetido; em partilha não sabemos a divisão da outra agência | baixa | Claude | D-90: linha única; tabela Componente · Valor Componente · Valor Agência · Consultor · Valor Consultor e Totais; em partilha só o valor da agência. Cálculos confirmados corretos pelo proprietário. Versão 2026.12.20-1 | Corrigido |
| 21 | 20/12/2026 | 12 | Pedido do proprietário: no registo de documentos, preencher a base sem IVA, registar a taxa de retenção e calcular a retenção sobre a base | baixa | Claude | D-91. Versão 2026.12.20-3 | Corrigido |
| 22 | 21/12/2026 | 12 | A retenção na fonte aparecia diferente do IVA; pedidos os campos de Segurança Social (taxa e retenção sobre a base) | baixa | Claude | D-92. Versão 2026.12.21-1 | Corrigido |
| 23 | 21/12/2026 | 14 | Conceito de transação: a venda de um imóvel tem a transação de angariação e a de venda (pleno = 2, partilha = 1); o CRM contava uma por negócio | média | Claude | D-93: ficha e lista mostram Pleno/Partilha; métricas por transação (valor total, comissão da componente, consultor da componente). Versão 2026.12.21-3 | Corrigido |

Gravidade **crítica**: perda ou exposição de dados, cálculo financeiro errado, impossibilidade de trabalhar. Tem de
estar resolvida antes da aprovação.

## 5. Riscos residuais aceites

| Risco | Porque se aceita | Quem aceitou | Data |
|---|---|---|---|
| | | | |

## 6. Autorização formal

- [ ] Percurso completo aprovado no PC e no telemóvel.
- [ ] Sem incidentes críticos por resolver.
- [ ] Riscos residuais aceites (secção 5).
- [ ] Autorizo a importação dos **dados reais** e o uso do CRM em produção.

Nome: ______________________ Data: ____/____/______ Assinatura: ______________________

Depois da autorização: passar `CRM_AMBIENTE` a `producao`, importar os dados reais (cap. 22) com uma cópia de
segurança antes, e registar a data aqui e em `DECISOES.md`.
