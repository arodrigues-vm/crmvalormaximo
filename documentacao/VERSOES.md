# Versões do CRM

Cada atualização instalada na VPS tem uma versão **ano.mês.dia-número** (ex.: 2026.12.16-1 = 1.ª atualização de
16/12/2026). A versão em uso aparece no **fundo do menu lateral** do CRM; quando o servidor já tem uma versão mais
recente do que a aberta no ecrã, aparece um aviso com o botão **Atualizar agora**.

A versão mais recente fica no topo.

| Versão | Data | O que mudou | Altera a base de dados? |
|--------|------|-------------|-------------------------|
| 2026.12.21-3 | 21/12/2026 | D-93: **um negócio, duas transações** — a ficha mostra *Pleno* (angariação + venda = 2 transações) ou *Partilha* (1); Dashboard e Estatísticas contam transações (volume pelo valor total de cada uma, comissão da sua componente, cada uma do consultor da sua componente). | Não |
| 2026.12.21-2 | 21/12/2026 | Estatísticas da angariação: «Dias até à venda» conta até à **data de aceitação** da proposta (D-88); antes contava até à última proposta/contraproposta. | Não |
| 2026.12.21-1 | 21/12/2026 | D-92: documento do consultor — IVA, retenção na fonte e Segurança Social com o mesmo aspeto (taxa e valor calculado no campo); novos campos **Taxa de Segurança Social** e **Retenção Segurança Social** (sobre a base sem IVA), descontados ao valor a pagar; total do documento no formulário. | **Sim**: dois campos novos (Segurança Social); os documentos existentes ficam com 0 |
| 2026.12.20-3 | 20/12/2026 | D-91: documento do consultor — a **base sem IVA** vem preenchida (pode alterar); novo campo **Taxa de retenção na fonte (%)**; a retenção calcula-se sobre a base sem IVA. | **Sim**: novo campo «taxa de retenção na fonte» (os documentos existentes ficam sem taxa e mantêm a retenção registada) |
| 2026.12.20-2 | 20/12/2026 | Comissões: o botão **Editar repartição** passa para o separador **Repartição**, por baixo da tabela. | Não |
| 2026.12.20-1 | 20/12/2026 | D-90: comissões — «Repartição» numa só linha; nova tabela **Componente · Valor Componente · Valor Agência · Consultor · Valor Consultor** com **Totais**; em partilha só o valor da agência; «lado» passa a «componente» nos ecrãs (comissões, ficha da Equipa, parâmetros). Os cálculos não mudam. | Só nomes: atualiza nomes de campos e do parâmetro da repartição; nenhum dado de negócio muda |
| 2026.12.19-1 | 19/12/2026 | D-89: **Data da proposta / contraproposta** (para registar propostas antigas); botão **Aceitar** nas propostas; aviso ao marcar visita depois de uma proposta aceite do imóvel; visita realizada preenche **Visitou o imóvel de contacto**; campo **Mantém interesse no imóvel** (atualiza o interesse); **eliminar transação** com motivo. | **Sim**: novo campo «mantém interesse no imóvel» (sem alterar dados existentes) |
| 2026.12.18-1 | 18/12/2026 | D-88: proposta com **Data de aceitação** (aviso se a validade já passou); datas previstas e validade não podem ser anteriores à proposta/contraproposta; CPCV e escritura da transação nunca antes da data de aceitação; ao corrigir a proposta, o CRM propõe **Atualizar a transação** (só o que ficar marcado); CPCV não obrigatório (indicado no manual). | **Sim**: novo campo «data de aceitação», preenchido automaticamente nas propostas já aceites |
| 2026.12.17-4 | 17/12/2026 | Transações: a data marcada para a escritura não pode ser anterior a hoje nem à data do CPCV; a data da escritura feita também não pode ser anterior à do CPCV. As datas efetivas do CPCV e da escritura nunca podem ser anteriores à data da proposta aceite (também ao editar). | Não |
| 2026.12.17-3 | 17/12/2026 | Propostas: deixa de aparecer o termo «ronda»; a negociação mostra «Proposta» (1.ª oferta e ofertas do comprador) e «Contraproposta» (respostas do proprietário). Também no relatório ao proprietário. | Não (só muda nomes internos) |
| 2026.12.17-2 | 17/12/2026 | Visitas: depois de gerar a proposta, a ficha da visita mostra o botão «Abrir proposta PRP-…» em vez de «Gerar Proposta». | Não |
| 2026.12.17-1 | 17/12/2026 | Visitas: uma visita de hoje só pode ficar «Realizada» depois da hora de entrada (antes só contava a data). | Não |
| 2026.12.16-1 | 16/12/2026 | D-85: versão visível no fundo do menu lateral e aviso «Há uma versão nova do CRM» com o botão «Atualizar agora». Código postal: ao mudar de código, a localidade passa a ser a do novo código e a rua do código antigo é apagada (se o novo não trouxer rua). Agentes/Agências: filtro inválido deixa de dar erro do servidor. | Não |

Atualizações anteriores a esta numeração: ver `DECISOES.md` (até D-84) e `PILOTO_ACEITACAO.md` (incidentes 1–12).
