# 16. Dashboard e Estatísticas

Neste capítulo: o **Dashboard**, que é a página inicial com os seus quadros e contadores, e as **Estatísticas**,
que mostram os números de vendas e comissões de qualquer período.

Regra de ouro: **cada pessoa só vê números dos registos a que tem acesso.** Um consultor vê os seus negócios. Um
responsável de equipa vê os da equipa. O Administrador vê tudo.

## 16.1 O Dashboard

O Dashboard é a primeira página que aparece depois de entrar. Também lá chega pelo menu **Dashboard**.

![Dashboard](imagens/64-dashboard.png)

Cada caixa é um **quadro**:

| Quadro | O que mostra |
|--------|--------------|
| **O meu dia** | Os acontecimentos de hoje (compromissos, visitas, tarefas, aniversários) e as tarefas atrasadas. |
| **Contadores** | Números dos módulos que escolher (imóveis, CMI em vigor, oportunidades abertas…). |
| **Tarefas** | As suas tarefas atrasadas, para hoje, para os próximos 7 dias e as próximas da lista. |
| **Agenda** | O que tem marcado nos próximos 7 dias. |
| **CMI a expirar** | Contratos de mediação perto do fim (pelos avisos definidos em Parâmetros). |
| **Próximas visitas** | As visitas marcadas a partir de hoje. |
| **Leads por contactar** | Oportunidades de angariação abertas sem contacto registado nos últimos 7 dias. |
| **Resumo Financeiro** | Vendas e comissões (ver 16.3). |
| **Marketing** | Planos de marketing ativos, tarefas atrasadas, recálculos pendentes e inscrições de entidades. |
| **Alertas** | O que precisa de si: tarefas atrasadas, CMI a expirar ou expirados, leads, e pedidos à espera da sua decisão. |

**Os números são clicáveis.** Ao carregar num número, abre a lista do módulo, já filtrada quando é possível. Por
exemplo, «CMI a expirar» abre a lista de Angariações só com os contratos a expirar.

Os dias de «Leads por contactar» (7, por omissão) mudam-se em **Configurações → Parâmetros**.

## 16.2 Personalizar o seu Dashboard

Cada pessoa organiza o seu Dashboard como quiser. Isso não muda o Dashboard dos outros.

1. Carregue em **Personalizar**, no canto superior direito do Dashboard.
2. Em **Quadros**:
   - tire o visto para **esconder** um quadro, ou ponha-o para o **mostrar**;
   - escreva outro **nome** na caixa ao lado, se quiser (deixe vazia para usar o nome original);
   - mude a **ordem** com as setas **↑** e **↓**, ou arraste a linha com o rato.
3. Em **Contadores**, escolha que números aparecem no quadro «Contadores» e por que ordem.
4. Carregue em **Guardar**.

![Personalizar o Dashboard](imagens/65-dashboard-personalizar.png)

Para voltar ao Dashboard de origem, carregue em **Personalizar → Repor o inicial**. O CRM pede confirmação antes.

Só aparecem os quadros dos módulos a que tem acesso. Se não puder ver, por exemplo, as Oportunidades, o quadro
«Leads por contactar» não aparece.

## 16.3 Como se calculam os números financeiros

Estas regras foram aprovadas pelo proprietário (decisões D-03 e D-56):

- **Volume Total** — soma dos valores das **vendas concluídas**, contadas pela **data da escritura**. Uma venda
  conta no mês em que se fez a escritura, não no mês em que foi criada.
- **N.º Transações** — quantas vendas concluídas tiveram escritura no período.
- **Ticket Médio** — Volume Total a dividir pelo N.º de Transações. Sem vendas no período, aparece «—».
- **Volume Este Mês** — vendas com escritura no mês atual.
- **Comissões apuradas (sem IVA)** — soma das comissões já apuradas dessas vendas.
- **Comissão Média (sem IVA)** — soma das comissões apuradas a dividir pelo número de vendas com comissão
  apurada. As comissões confirmadas a **0 €** contam. As comissões **«por apurar»** (desconhecidas) **não contam**.
  Por baixo do valor aparece o número de vendas usadas na conta e quantas têm 0 € confirmado.
- **Pagas aos consultores (sem IVA)** — o que a agência pagou aos consultores, contado **pela data de cada
  pagamento**, com os pagamentos parciais incluídos e os estornos já descontados.

**No Dashboard e nas Estatísticas, as comissões aparecem sempre sem IVA.** Para ver o IVA e os totais, abra a
comissão ou o documento em **Faturação e Comissões**.

Quem não pode consultar a Faturação vê as vendas, mas não vê os valores de comissões.

## 16.4 Estatísticas

1. No menu, carregue em **Estatísticas**.
2. Escolha o **período**: indique as datas **De** e **a**, ou use os botões **Este mês**, **Este ano** e
   **Últimos 12 meses**.
3. Se quiser, filtre por **equipa** ou por **responsável**. Só aparecem as equipas e as pessoas que pode
   consultar.

![Estatísticas](imagens/66-estatisticas.png)

A página tem quatro partes:

- **Resumo financeiro** — os números da secção 16.3, para o período escolhido.
- **Gráficos** — o volume de vendas e as comissões apuradas, mês a mês. Passe o rato por cima de uma barra para
  ver o valor.
- **Mês a mês** — a mesma informação numa tabela, com o número de vendas de cada mês.
- **Situação atual por estado** — quantos registos há em cada estado (imóveis, angariações, oportunidades,
  procuras, visitas, propostas e transações). Esta parte mostra a situação de hoje e não depende das datas
  escolhidas. Carregue no nome do módulo para abrir a lista.
