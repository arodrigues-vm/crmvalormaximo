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

   A **taxa de IVA** vem já preenchida com **23 %** (pode mudá-la; o valor por omissão muda-se em **Configurações →
   Parâmetros → Taxa de IVA por omissão nos CMI**). Indique se os valores incluem IVA. Valor vazio = ainda não indicado; 0 = sem remuneração.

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

## 5.7 Relatório de atividade para os proprietários

Serve para mostrar aos proprietários tudo o que foi feito pelo imóvel. O relatório tem duas partes:

- a **síntese** (1.ª parte): o Resumo em quadros coloridos, os gráficos e um cartão por cada lista (marketing,
  tarefas, visitas, propostas) com o total, um gráfico com os totais agrupados e só os registos mais recentes;
- os **anexos**: os registos completos de cada lista, a partir de uma página nova.

Assim, mesmo um imóvel com muitas visitas ou muitas ações tem uma síntese curta, e o detalhe fica para quem o quiser
consultar.

1. Abra a angariação.
2. Carregue em **Relatório para proprietários** (só aparece a quem pode exportar angariações). Abre-se o ecrã do
   relatório: à esquerda a configuração, à direita o relatório tal como vai ser impresso.
3. Escolha o período em **Desde** e **Até**. Por omissão vai do início do contrato até hoje. O relatório
   atualiza-se sozinho. (As datas servem para escolher os registos; não aparecem no cabeçalho do relatório.)
4. Em **Nomes dos interessados**, escolha **Nome completo** ou **Anónimos** (aparecem como «Interessado 1»,
   «Interessado 2»…, sempre o mesmo número para a mesma pessoa em todo o relatório).
5. Em **Secções**, escolha as partes que quer incluir.
6. Se quiser, mude os **quadros do Resumo** e os **cartões da Atividade em destaque** (ver abaixo).
7. Se quiser, escreva uma **mensagem para os proprietários**: aparece no início, numa caixa destacada.
8. Em **Ao imprimir ou no PDF**, escolha:
   - **Síntese e anexos**: imprime tudo;
   - **Só a síntese (1.ª página)**: imprime só a 1.ª parte. Os anexos ficam a cinzento no ecrã, com o aviso de que
     não são impressos, e continuam disponíveis na ligação de consulta.
9. **Leia o relatório no ecrã.**
10. Carregue em **Imprimir ou guardar em PDF**. Abre-se a janela de impressão do browser:
    - para papel, escolha a impressora;
    - para PDF, em «Destino» escolha **Guardar como PDF** e carregue em **Guardar**.

    Se as cores não aparecerem, ligue a opção «Gráficos de fundo» («Background graphics») nas opções da
    impressão.

O CRM lembra-se das secções, dos nomes, dos quadros, dos cartões e da extensão escolhidos da próxima vez (neste
computador).

O painel da configuração, à esquerda, **desliza sozinho**: com o rato por cima dele, a roda do rato só mexe no
painel; por cima do relatório, só mexe no relatório. Assim o painel fica sempre à vista enquanto lê o relatório.
(No telemóvel, o painel aparece por cima do relatório, como antes.)

![O painel da configuração desliza à parte do relatório](imagens/154-relatorio-painel-lateral.png)

![Ecrã do relatório](imagens/142-relatorio-proprietarios-ecra.png)

O botão **Descarregar PDF (o que segue no email)** faz, no servidor, o PDF que vai anexado quando envia por email,
com o mesmo Resumo colorido, gráficos simples, os destaques e (se escolheu «Síntese e anexos») os anexos.

### Quadros do Resumo: quais aparecem, ordem e cores

1. Abra **Quadros do Resumo: quais, ordem e cores**.
2. Em **Quadros visíveis**, marque os quadros que quer ver (dias no mercado, contactos gerados, mantêm interesse,
   visitas realizadas, propostas, melhor proposta, ações de marketing, próximas ações de marketing, preço atual).
3. Em cada quadro, escolha a **cor de fundo** na lista. Use **↑** e **↓** para mudar a ordem.
4. Para voltar ao desenho inicial, carregue em **Repor os quadros iniciais**.

As cores vêm da lista **Cores dos quadros do relatório** (Configurações → Listas): o Administrador pode mudar os
nomes, a ordem e desativar as que não quer. Todas as cores foram escolhidas para o texto se ler bem.

![Editor dos quadros do Resumo](imagens/149-relatorio-quadros-editor.png)

![O Resumo com quadros coloridos](imagens/150-relatorio-resumo.png)

### Atividade em destaque: quais cartões, ordem e cores

Funciona como os quadros do Resumo.

1. Abra **Atividade em destaque: quais, ordem e cores**.
2. Em **Cartões visíveis**, marque os cartões que quer ver (ações de marketing realizadas, próximas ações de
   marketing, outras tarefas, visitas, propostas recebidas).
3. Em cada cartão, escolha a **cor de fundo** na lista (ou «Sem cor» para fundo branco). Use **↑** e **↓** para
   mudar a ordem.
4. Para voltar ao desenho inicial, carregue em **Repor os cartões iniciais**.

Os cartões só aparecem se a secção respetiva estiver marcada em **Secções**. A escolha vale para o ecrã, a
impressão, o PDF enviado por email e a ligação de consulta. As cores vêm da mesma lista **Cores dos quadros do
relatório**.

![Cartões da Atividade em destaque com cores e ordem escolhidas](imagens/153-relatorio-destaques-cores.png)

### As partes do relatório

- **Resumo**: os quadros escolhidos.
- **Gráficos da atividade**: a atividade mês a mês (contactos, visitas e propostas), quanto do plano de marketing
  do período está feito, o caminho «do contacto à proposta» e de onde vieram os contactos. Por baixo do gráfico
  mensal, «Ver os números» mostra a tabela (não sai na impressão).
- **Atividade em destaque**: um cartão por cada lista escolhida, pela ordem e com as cores escolhidas (ações de marketing realizadas, próximas ações,
  outras tarefas, visitas, propostas) com o total, os totais agrupados (por tipo, por mês ou por estado) e os
  registos mais recentes. Por baixo diz «… e mais N nos anexos».
- **Comparação com imóveis semelhantes** (ver abaixo).
- **Anexos**: o imóvel, o contrato e o consultor, os contactos gerados, as listas completas, a opinião dos
  visitantes e as propostas recebidas (com o gráfico do último valor de cada proposta face ao preço atual).

![Atividade em destaque](imagens/151-relatorio-destaques.png)

![Só a síntese: os anexos não são impressos](imagens/152-relatorio-so-sintese.png)

O Administrador pode mudar em **Configurações → Parâmetros**:

- o **título** do relatório (inicial: «Relatório de atividade»), que aparece também no assunto do email;
- quantos **registos mais recentes** aparecem em cada cartão da síntese (inicial: 5; com 0 aparecem só os totais e
  os gráficos).

Os interessados **nunca** aparecem com telefone, email, NIF ou morada. O relatório também não mostra observações
internas, comissões nem a avaliação (ACM). Antes de usar nomes completos, confirme que tem base legal para os
partilhar com os proprietários (proteção de dados); se não tiver, escolha **Anónimos**. Cada relatório impresso
ou gerado em PDF fica registado na auditoria e no Histórico.

![Relatório impresso: primeira página (síntese)](imagens/143-relatorio-proprietarios-pagina1.png)

![Relatório impresso: início dos anexos](imagens/144-relatorio-proprietarios-pagina2.png)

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

1. No ecrã do relatório, escolha o período, as secções, os nomes, os quadros, a extensão e escreva a mensagem.
2. Em **Partilhar com os proprietários**, carregue em **Enviar por email…**.
3. Em **Para**, deixe marcados os proprietários a quem quer enviar (só aparecem os que têm email na ficha).
4. Escolha o remetente em **De**, reveja o **Assunto** e o **Texto do email**. O texto tem marcadores que o CRM
   troca: `{nome}` (primeiro nome), `{mensagem}`, `{ligacao}` (obrigatório) e `{consultor}`.
5. Carregue em **Enviar**. Cada proprietário recebe a mensagem, uma **ligação de consulta** nova e o **PDF em
   anexo** (só a síntese ou síntese e anexos, conforme escolheu em «Ao imprimir ou no PDF»).

O envio usa o módulo Comunicação: conta para os limites de emails e o estado de entrega aparece no Histórico.

![Enviar por email](imagens/146-relatorio-enviar-email.png)

### Ligação de consulta (sempre atualizada)

A ligação abre o relatório **sem entrar no CRM**, sempre com os dados do dia, com as secções, os nomes, os quadros
e a mensagem escolhidos quando foi criada. Os anexos aparecem fechados no fim: o proprietário toca em «Anexos —
registos completos» para ver o detalhe.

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
