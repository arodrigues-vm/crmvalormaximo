# 9. Propostas

Uma **proposta** regista a negociação entre um comprador e o proprietário de um imóvel: a oferta do
comprador, as contrapropostas e as condições, até à proposta ser aceite (ou não). Referência: PRP-000001.

## 9.1 Gerar uma proposta a partir de uma visita

É a forma habitual de criar uma proposta.

1. Abra a ficha da visita (já *Realizada*) e carregue em **Gerar Proposta**.
2. O formulário abre **pré-preenchido** com o imóvel, o comprador, os agentes e os **participantes**: o
   comprador e os proprietários do imóvel, com as quotas. O valor começa com o preço do imóvel.
3. Confirme os participantes (papel e quota), indique o **valor** e as condições (ver 9.3).
4. Carregue em **Guardar**. **Só nesse momento** a proposta é criada. Se carregar em **Cancelar**, nada fica
   gravado.

Cada visita só dá origem a **uma** proposta: depois de gravada, a ficha da visita mostra o botão **Abrir
proposta PRP-…** em vez de **Gerar Proposta**.

Também pode criar uma proposta sem visita em **Propostas → + Nova proposta** — por exemplo, para um imóvel de
um agente externo (escolha *Não* em «O imóvel está registado no CRM?», descreva-o e indique a **Angariação**:
Rede ou Externo).

Tal como nas visitas (capítulo 8.2), se o comprador for de um agente da Rede ou Externo, escolha-o em **O
comprador é**, escreva só o **nome** do comprador e escolha o agente em **Responsável pelo comprador** (só
aparecem agentes do tipo certo). Numa proposta gerada a partir de uma visita, estes campos vêm da visita.

## 9.2 Participantes

Os participantes (compradores, proprietários, representantes legais, procuradores) e as quotas ficam
**guardados na proposta**. Se mais tarde os proprietários do imóvel mudarem, a proposta mantém os que
negociaram. Pode acertá-los em **Editar** enquanto a proposta estiver em negociação.

## 9.3 Valor e condições (propostas e contrapropostas)

A negociação faz-se com **propostas** e **contrapropostas**. A primeira oferta e as ofertas do comprador são
**propostas**. As respostas do proprietário são **contrapropostas**. Cada uma tem:

- **quem propõe** (comprador ou proprietário) e o **valor**;
- a **Data da proposta** (ou **Data da contraproposta**): o dia em que foi feita. Se a deixar em branco, fica a
  data de hoje. Serve para registar propostas feitas antes de as introduzir no CRM, e é esta a data que conta
  para todas as regras;
- **sinal** (em % do valor ou em euros), **modo de pagamento** e se **depende de financiamento**;
- **datas previstas do CPCV e da escritura** e **validade** da proposta;
- **condições especiais** (texto livre).

Para registar uma contraproposta do proprietário (ou uma nova proposta do comprador):

1. Na ficha da proposta, carregue em **+ Nova proposta / contraproposta**.
2. O formulário vem preenchido com a oferta anterior e com **quem propõe** trocado. Altere o que mudou —
   normalmente o valor — e carregue em **Registar**.

O separador **Negociação** mostra todas as propostas e contrapropostas, da mais recente para a mais antiga. Se se
enganou numa delas, carregue em **Editar** junto dela: os valores anteriores ficam registados na auditoria. Não se
apagam. O **valor atual** é o da última proposta ou contraproposta.

**Datas:** a data da proposta ou contraproposta não pode ser no futuro, nem anterior à visita de origem ou à
proposta/contraproposta anterior, nem posterior à seguinte ou à data de aceitação. As datas previstas do CPCV e da escritura e a data de validade não podem ser anteriores ao dia da
proposta ou contraproposta em que são indicadas. A escritura prevista não pode ser antes do CPCV previsto.

**Se já existir transação:** ao corrigir uma proposta ou contraproposta (por exemplo, apagar a data prevista do
CPCV), o CRM mostra o que ficou diferente na transação e pergunta se quer **Atualizar a transação**. Só se alteram
os dados que deixar marcados. Se escolher **Agora não**, a transação mostra um aviso até decidir (capítulo 10).

## 9.4 Estados

*Em negociação* (por omissão), *Aceite*, *Recusada*, *Retirada* (o comprador desistiu) e *Expirada* (passou o
prazo sem resposta). Mude o estado em **Editar**.

Para aceitar mais depressa, numa proposta em negociação carregue no botão **Aceitar** (ao lado de **Editar**):

1. Confirme a **Data de aceitação** (vem com a data de hoje; mude-a se a aceitação foi noutro dia).
2. Se a validade da última proposta/contraproposta já passou, aparece um aviso amarelo; pode aceitar na mesma.
3. Carregue em **Aceitar**. A proposta passa a *Aceite* e aparece o botão **Gerar Transação**.

- Ao mudar para *Aceite* aparece a **Data de aceitação**. Se a deixar em branco, fica a data de hoje. Não pode ser
  no futuro nem anterior à última proposta ou contraproposta. O CPCV e a escritura da transação nunca podem ser
  anteriores a esta data.
- Se a validade da última proposta ou contraproposta já tiver passado, o CRM avisa, mas deixa aceitar.
- Uma proposta que já deu origem a uma transação tem de continuar *Aceite*.
- Só se acrescentam propostas ou contrapropostas enquanto a proposta está **em negociação**.
- Só pode haver **uma proposta aceite** de cada vez para o mesmo imóvel registado.
- Só uma proposta *Aceite* poderá gerar a **Transação** (capítulo 10).
- Os estados são uma lista editável pelo Administrador (anexo A).

## 9.5 Lista

Abra **Propostas** no menu. Os separadores mostram as propostas **em negociação**, **aceites** e **todas**.
Pode pesquisar pelo comprador, pela referência ou localidade do imóvel e filtrar pelo estado.
