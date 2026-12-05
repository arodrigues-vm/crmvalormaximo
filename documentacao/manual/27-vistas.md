# 27. Vistas Lista e Quadro

As listas de **Entidades, Imóveis, Angariações, Oportunidades de Angariação, Procuras, Visitas, Seguimento
Compradores, Propostas, Transações e Tarefas** podem ver-se de duas maneiras. Os botões **Lista** e **Quadro**
ficam no início da barra, ao lado da pesquisa.

- **Lista** — a tabela de sempre.
- **Quadro** — uma coluna por estado ou status (por exemplo «Contacto», «Pré-angariação», «ACM apresentado»…),
  com os registos em cartões. Serve para ver de relance em que ponto está cada um e para o mudar.

A pesquisa, os filtros e os separadores (por exemplo «Em curso») valem nas duas vistas: o quadro mostra os mesmos
registos que a lista. Cada pessoa só vê os registos a que tem acesso.

## Mudar um registo de coluna

1. Carregue em **Quadro**.
2. Para mudar um registo de coluna:
   - **no computador**, arraste o cartão para a coluna pretendida; ou
   - em qualquer aparelho, escolha a coluna em **Mover para…**, no fundo do cartão.
3. O registo fica gravado logo, como se o tivesse editado na ficha: fica no Histórico e na auditoria.

![Quadro das oportunidades](imagens/130-vista-quadro.png)

Se a mudança não for permitida, aparece uma mensagem a vermelho por cima do quadro e o cartão volta ao lugar.
Exemplos:

- uma visita com data no futuro não pode passar a «Realizada»;
- outra pessoa alterou o registo entretanto (recarregue a página e tente de novo);
- não tem permissão para editar esse registo (o cartão não tem «Mover para…» e não se arrasta).

## Entidades: agrupar por Status, Situação ou Classificação

No quadro das **Entidades** escolha em **Agrupar por** o que dá as colunas:

- **Status** (Ativo, Inativo…);
- **Situação** (Novo, Seguimento, Não contactar…);
- **Classificação** (Ouro, Prata, Bronze, Lata…).

Mover um cartão muda esse campo na entidade.

![Quadro das entidades agrupado por Situação](imagens/137-quadro-entidades-agrupar.png)

## Angariações: quadro pelo Status

Nas **Angariações** as colunas são o **Status** (Em preparação, Em divulgação, Suspensa, Com proposta…), que se
escolhe à mão. O **estado do contrato** (Por assinar, Ativa, Expirada…) continua a ser calculado pelas datas e
aparece no cartão; não se muda no quadro.

![Quadro das angariações pelo Status](imagens/138-quadro-angariacoes-status.png)

## Transações: mover pede confirmação

Nas **Transações**, mudar de estado pede datas e pode alterar outros registos (o imóvel, a angariação…). Por
isso, ao mover um cartão abre-se a janela **Mudar estado**, já com o novo estado escolhido:

1. Confirme o novo estado e preencha a data pedida (CPCV, escritura…) ou o motivo.
2. Veja as **alterações propostas a outros registos** e desmarque as que não quer.
3. Carregue em **Confirmar**. Se carregar em **Cancelar**, nada muda.

![Mover uma transação abre «Mudar estado»](imagens/131-quadro-transacoes-mudar-estado.png)

## No telemóvel

No telemóvel o quadro desliza para o lado com o dedo. Use **Mover para…** para mudar de coluna.

![Quadro no telemóvel](imagens/132-quadro-telemovel.png)

## Mudar as colunas (Administrador)

As colunas do quadro são os valores de uma lista configurável. Para mudar o nome, a ordem, acrescentar ou
esconder uma coluna:

1. Abra **Configurações → Listas de valores**.
2. Escolha a lista (por exemplo «Estados da oportunidade», «Situação da entidade» ou «Status da angariação»).
3. Acrescente um valor, mude o nome ou a ordem, ou **desative** o valor.

Os registos sem valor, ou com um valor desativado, aparecem numa coluna à parte, **«Sem valor ou valor
desativado»**, para não se perderem de vista.

## Limite

O quadro mostra no máximo 300 registos de cada vez. Se houver mais, aparece um aviso: use a pesquisa, os
filtros ou os separadores para reduzir.
