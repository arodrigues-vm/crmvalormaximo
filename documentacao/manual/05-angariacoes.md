# 5. Angariações (CMI)

Uma **angariação** regista um **Contrato de Mediação Imobiliária (CMI)** para um imóvel: as partes, o regime,
a vigência, as renovações e a remuneração. Cada uma tem uma referência única (CMI-000001, …).

## 5.1 Lista de angariações

Abra **Angariações** no menu. Use os separadores para filtrar:

| Separador | Mostra |
|-----------|--------|
| Por assinar | Contratos registados mas ainda sem data de início e prazo |
| Em vigor | Contratos assinados dentro do período de vigência |
| A expirar | Contratos que terminam dentro do maior limiar de aviso (por omissão, 120 dias) |
| Expirados | Contratos cujo período terminou sem renovação |
| Concluídos / Cancelados | Contratos encerrados |

![Lista de angariações](imagens/35-cmi-lista.png)

Cada linha mostra a miniatura da fotografia principal do imóvel. Pode pesquisar pela referência, n.º de contrato, imóvel, localidade ou nome de uma das partes, e ordenar pela
data de fim mais próxima.

## 5.2 Criar uma angariação

As angariações criam-se **sempre a partir do imóvel**: abra a ficha do imóvel e, na secção **Angariações
(CMI)**, carregue em **+ Nova angariação para este imóvel**. Se o imóvel ainda não existir, crie-o primeiro
(diretamente em Imóveis ou com **Criar imóvel** numa oportunidade de angariação).

![Nova angariação](imagens/30-cmi-novo.png)

1. **Contrato:** escolha o **imóvel** escrevendo algumas palavras (por exemplo **10 T3 Maia**: aparecem todos
   os imóveis que tenham essas palavras na referência, tipo, tipologia, morada, localidade, zona ou
   proprietário), o n.º do contrato, o tipo (operação — se não escolher, usa a do imóvel) e o regime
   (Exclusivo, Não exclusivo…).
2. **Datas:** quando o contrato estiver assinado, preencha a **data de início** e o **prazo em meses**. A
   **Data fim de contrato** aparece logo calculada: **início + prazo − 1 dia** (ex.: 01/01 + 6 meses → 30/06).
   Com as renovações, a data fim de contrato passa a ser a do último ciclo. Enquanto o contrato não estiver
   assinado, deixe a data de início e o prazo vazios: o CMI fica *Por assinar*.
3. **Partes:** os **proprietários** são sempre os do imóvel (com as quotas) e não se alteram aqui: para os
   mudar, edite os proprietários na ficha do imóvel e as partes dos contratos em curso atualizam-se sozinhas.
   Neste separador só acrescenta **outras partes** (Representante legal, Procurador…). Quando o contrato é
   concluído ou cancelado, as partes ficam guardadas como estavam.
4. **Remuneração e pagamento:** escolha a modalidade e o valor. As modalidades disponíveis dependem da operação:
   - **Venda:** percentagem sobre o valor do negócio ou valor fixo;
   - **Arrendamento:** número de rendas, valor fixo ou percentagem sobre uma base contratual (que tem de
     identificar).

   Indique a taxa de IVA e se os valores incluem IVA. Valor vazio = ainda não indicado; 0 = sem remuneração.

   **Momento do pagamento** (lista configurável): *100% no CPCV*, *50% no CPCV e 50% na escritura* ou *100%
   na escritura*. Em **Sinal mínimo do comprador** indique o sinal de que depende esse pagamento, em **% do
   preço** ou em **euros** (ex.: comissão paga no CPCV desde que o sinal seja de 15%). Use **Outras condições
   de pagamento** para o que não couber nestes campos.
5. **Acompanhamento:** **Status** (Em preparação, Em divulgação, Suspensa, Com proposta — escolhe-se à mão e
   muda-se a qualquer momento, também depois de assinado; o estado do contrato continua calculado pelas datas),
   prioridade, comercialização prevista (Imediato, Normal, Difícil, Muito difícil),
   **valor ACM** (análise comparativa de mercado), **valor vendido** e observações da angariação.
6. Carregue em **Guardar**.

### Tempo restante e comissão prevista

Na lista e na ficha, cada contrato ativo mostra quantos dias faltam para a **data fim de contrato**, com uma
cor:

| Cor | Dias que faltam |
|-----|-----------------|
| Vermelho | 30 ou menos |
| Laranja | 31 a 60 |
| Amarelo | 61 a 120 |
| Verde | mais de 120 |

Os limites (30, 60 e 120) são um parâmetro que o Administrador pode alterar.

Na secção *Remuneração e pagamento* aparece a **comissão prevista**: preço do imóvel × percentagem (ou o valor
vendido, quando estiver preenchido), ou o valor fixo, nunca abaixo da remuneração mínima. É uma estimativa
sem IVA; o valor oficial será o da faturação.

> As partes do contrato ficam guardadas no próprio CMI: se mais tarde os proprietários do imóvel mudarem, o
> contrato mantém as partes que o assinaram.

### Contratos exclusivos

O CRM **não deixa registar** um contrato cujo período se sobreponha ao de outro contrato **exclusivo** em
curso para o mesmo imóvel e a mesma operação. Aparece a mensagem *«Sobrepõe-se a contrato(s) exclusivo(s)…»*
com a referência do outro contrato. Contratos não exclusivos podem coexistir.

## 5.3 Consultar

![Ficha da angariação](imagens/31-cmi-consulta.png)

- **Fotografia do imóvel:** aparece ao lado dos dados do contrato; clique nela para abrir a ficha do imóvel.
- **Avisos de expiração:** quando faltam 120, 60 ou 30 dias (valores configuráveis) para o fim, aparece um aviso
  vermelho no topo da ficha e na lista.
- **Ciclos de vigência:** o contrato inicial (ciclo 1) e cada renovação (ciclo 2, 3, …).
- **Documentos e ligações:** ligue o CMI digitalizado e outros documentos guardados no OneDrive.

## 5.4 Renovar

1. Na ficha, carregue em **Registar renovação**.
2. A data de início é proposta automaticamente (dia seguinte ao fim do ciclo atual) e o prazo é o do contrato.
3. Escolha a **forma** (automática, prevista no contrato, ou formalizada por documento) e confirme.

![Registar renovação](imagens/32-cmi-renovar.png)

A renovação **não altera** a data de início original do contrato nem os ciclos anteriores: cria um novo ciclo.
Se se enganou numa renovação, carregue em **Editar** junto dela, em **Ciclos de vigência**: as mesmas regras
continuam a aplicar-se (começa depois do ciclo anterior, não se sobrepõe ao seguinte nem a contratos exclusivos)
e a data fim de contrato é recalculada.

![Ciclos de vigência](imagens/33-cmi-ciclos.png)

## 5.5 Datas depois de assinado e correção excecional

Depois de assinado, a data de início e o prazo **não se alteram na edição normal**. Se
foram registados com um erro, quem pode editar o CMI pode fazer uma **Correção excecional**:

1. Na ficha, carregue em **Correção excecional**.
2. Escolha o dado, indique o valor correto, o **motivo** e a **evidência** (por exemplo, o CMI digitalizado).
3. Carregue em **Corrigir**.

![Correção excecional](imagens/34-cmi-correcao.png)

A correção fica registada na secção **Correções excecionais** (valor anterior, novo, motivo, evidência, quem e
quando) e na auditoria.

## 5.6 Concluir, cancelar e reabrir

- **Concluir:** o negócio foi realizado ao abrigo deste contrato.
- **Cancelar / revogar:** o contrato terminou antes do fim (revogação, rescisão…).
- **Reabrir:** volta a pôr o contrato em curso.

Em todos os casos é pedido um motivo, que fica registado.

## 5.7 Relatório para os proprietários

Serve para mostrar aos proprietários tudo o que foi feito pelo imóvel, com números, cores e gráficos. O relatório
aparece no ecrã, o consultor ajusta-o e depois imprime-o ou guarda-o em PDF para enviar ou explicar aos
proprietários.

1. Abra a angariação.
2. Carregue em **Relatório para proprietários** (só aparece a quem pode exportar angariações). Abre-se o ecrã do
   relatório: à esquerda a configuração, à direita o relatório tal como vai ser impresso.
3. Escolha o período em **Desde** e **Até**. Por omissão vai do início do contrato até hoje. O relatório
   atualiza-se sozinho.
4. Em **Nomes dos interessados**, escolha **Nome completo** ou **Anónimos** (aparecem como «Interessado 1»,
   «Interessado 2»…, sempre o mesmo número para a mesma pessoa em todo o relatório).
5. Em **Secções**, escolha as partes que quer incluir. O CRM lembra-se da sua escolha da próxima vez (neste
   computador).
6. Se quiser, escreva uma **mensagem para os proprietários**: aparece no início, numa caixa destacada.
7. **Leia o relatório no ecrã.**
8. Carregue em **Imprimir ou guardar em PDF**. Abre-se a janela de impressão do browser:
   - para papel, escolha a impressora;
   - para PDF, em «Destino» escolha **Guardar como PDF** e carregue em **Guardar**.

   Se as cores não aparecerem, ligue a opção «Gráficos de fundo» («Background graphics») nas opções da
   impressão.

![Ecrã do relatório](imagens/142-relatorio-proprietarios-ecra.png)

O botão **PDF simples (sem gráficos)** continua a fazer o PDF antigo, só com texto e tabelas (útil para enviar
um ficheiro pequeno).

O relatório pode ter estas partes:

- **Resumo em números**: cartões como os do Dashboard: dias no mercado, contactos gerados (da nossa agência e de
  agências parceiras), quantos mantêm interesse, visitas realizadas e agendadas, propostas e a melhor (com a
  percentagem do preço), ações de marketing, preço atual e dias até ao fim do contrato.
- **Gráficos da atividade**: a atividade mês a mês (contactos, visitas e propostas), o caminho «do contacto à
  proposta», de onde vieram os contactos e quanto do plano de marketing do período está feito. Por baixo do
  gráfico mensal, «Ver os números» mostra a tabela (não sai na impressão).
- **O imóvel**: as características principais e o preço atual.
- **O contrato e o consultor**: as datas do contrato e o contacto do consultor.
- **Ações de marketing realizadas** e **Próximas ações de marketing**: vêm do Plano de Marketing (capítulo 14).
- **Outras tarefas**: as tarefas ligadas a esta angariação ou ao imóvel.
- **Contactos gerados**: cada interessado com a origem, a data do primeiro contacto, quantas visitas fez, se fez
  proposta e se mantém interesse (quem mantém interesse aparece a verde).
- **Visitas** e **Opinião dos visitantes**: a média de cada critério de avaliação em barras, quantos
  responderam que comprariam, e o que cada visitante mais e menos gostou.
- **Propostas recebidas**: um gráfico com o último valor de cada proposta e uma linha tracejada no preço atual, e
  a tabela com a data, quem propôs, o último valor, a última ronda e o estado.

Os interessados **nunca** aparecem com telefone, email, NIF ou morada. O relatório também não mostra observações
internas, comissões nem a avaliação (ACM). Antes de usar nomes completos, confirme que tem base legal para os
partilhar com os proprietários (proteção de dados); se não tiver, escolha **Anónimos**. Cada relatório impresso
ou gerado em PDF fica registado na auditoria.

![Relatório impresso: primeira página](imagens/143-relatorio-proprietarios-pagina1.png)

![Relatório impresso: última página](imagens/144-relatorio-proprietarios-pagina2.png)

### Comparação com imóveis semelhantes

A secção **Comparação com imóveis semelhantes** mostra o preço por m² deste imóvel ao lado do preço típico dos
imóveis parecidos que estão à venda e dos que se venderam, e quantos dias costumam demorar a vender.

- **Semelhante** = mesmo tipo de imóvel e operação, no mesmo concelho, com área até 25% maior ou menor.
- Usa só imóveis do próprio CRM. Mostra valores típicos (metade dos imóveis está acima e metade abaixo) e só
  quando há pelo menos 3 imóveis, para nunca revelar o preço de um imóvel concreto.
- Se aparecer «Dados insuficientes», ainda não há imóveis parecidos suficientes no CRM.
- O imóvel precisa de ter o tipo, a freguesia e a área preenchidos.
- O Administrador pode mudar os meses de vendas, a margem de área e o mínimo em **Configurações → Parâmetros**.

![Comparação com imóveis semelhantes](imagens/145-relatorio-comparacao.png)

### Enviar por email aos proprietários

1. No ecrã do relatório, escolha o período, as secções, os nomes e escreva a mensagem.
2. Em **Partilhar com os proprietários**, carregue em **Enviar por email…**.
3. Em **Para**, deixe marcados os proprietários a quem quer enviar (só aparecem os que têm email na ficha).
4. Escolha o remetente em **De**, reveja o **Assunto** e o **Texto do email**. O texto tem marcadores que o CRM
   troca: `{nome}` (primeiro nome), `{mensagem}`, `{ligacao}` (obrigatório) e `{consultor}`.
5. Carregue em **Enviar**. Cada proprietário recebe a mensagem, uma **ligação de consulta** nova e o **PDF
   simples em anexo**.

O envio usa o módulo Comunicação: conta para os limites de emails e o estado de entrega aparece no Histórico.

![Enviar por email](imagens/146-relatorio-enviar-email.png)

### Ligação de consulta (sempre atualizada)

A ligação abre o relatório **sem entrar no CRM**, sempre com os dados do dia, com as secções, os nomes e a
mensagem escolhidos quando foi criada.

1. Em **Partilhar com os proprietários**, carregue em **Criar ligação de consulta…** e depois em **Criar ligação**.
2. Carregue em **Copiar ligação** e envie-a aos proprietários (por exemplo, por WhatsApp).

- Funciona **até ao fim do contrato** (também deixa de funcionar se o contrato for concluído ou cancelado).
- Pode **desligá-la** a qualquer momento (e voltar a ligá-la). Quem tiver a ligação vê o relatório: envie-a só aos
  proprietários.
- Vê quantas vezes foi aberta e quando.

![Partilhar e histórico](imagens/147-relatorio-partilhar.png)

![O relatório aberto pela ligação, no telemóvel](imagens/148-relatorio-ligacao-telemovel.png)

### Histórico

Em **Histórico** fica cada relatório impresso, descarregado em PDF, enviado por email ou partilhado por ligação:
quem o fez, quando, o período e, nos emails, o estado de entrega a cada proprietário. O histórico não se altera.

## 5.8 Limiares de aviso (Administrador)

Em **Configurações → Parâmetros** pode alterar os dias de aviso (por omissão **120, 60, 30**).

![Parâmetros](imagens/36-parametros.png)
