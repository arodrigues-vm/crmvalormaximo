# 10. Transações

A ficha de **Transação** reúne os dados confirmados de um negócio: imóvel, comprador, CMI, participantes, valor
acordado, sinal e as datas do CPCV e da escritura (ou do contrato, no arrendamento). Abra **Transações** no menu.

**Um negócio, duas transações.** Na imobiliária, a venda de um imóvel tem duas transações: a de **angariação**
(do lado do proprietário) e a de **venda** (do lado do comprador).

- **Pleno**: as duas são nossas (também quando são de consultores ou equipas diferentes da agência) → contam
  **2 transações**.
- **Partilha**: só uma é nossa (a outra é de outra agência) → conta **1 transação**.

A ficha mostra no campo **Negócio** se é *Pleno* ou *Partilha* e quais as transações nossas. A transação de
angariação é nossa quando o **responsável pelo imóvel** é da nossa Equipa; a de venda, quando o **responsável pelo
comprador** é da nossa Equipa. A ficha continua a ser uma só por negócio (as datas e os documentos são comuns).

## 10.1 Gerar uma transação a partir de uma proposta aceite

Uma transação nasce sempre de uma **proposta aceite** (capítulo 9). Não se cria do nada.

1. Abra a proposta aceite.
2. Carregue em **Gerar Transação** (no topo da ficha).
3. O ecrã vem preenchido com os dados da proposta: imóvel, comprador, valor da última proposta ou contraproposta, sinal, datas
   previstas e participantes. **Ainda não foi gravado nada.**
4. Em **CMI**, escolha o contrato de mediação deste negócio. Se o imóvel tiver vários CMI, escolha o certo; se o
   negócio não tiver CMI, escolha **Sem CMI**. Esta escolha é obrigatória e servirá para calcular a comissão.
5. Confirme a **operação** (venda ou arrendamento), o **valor acordado**, o **sinal** e as **datas previstas**.
6. Confirme os **participantes** (compradores, proprietários, representantes), com os papéis e as quotas.
7. Carregue em **Guardar**. A transação fica *Em preparação*.

Uma proposta só gera **uma** transação: se já existir, o CRM mostra a ligação para a abrir. Na proposta passa a
aparecer o botão **Abrir transação**.

**Proposta corrigida depois:** a transação guarda os dados da proposta tal como estavam ao gerá-la. Se a
proposta for corrigida depois, a transação **não muda sozinha**: o CRM propõe a atualização na proposta (ao
gravar) e, enquanto houver diferenças, a transação mostra o aviso «A proposta PRP-… foi corrigida…» com o botão
**Ver e atualizar**. Escolha os dados a copiar e carregue em **Atualizar a transação**. Numa transação concluída
ou cancelada já não se propõe.

Uma proposta sobre um imóvel **não registado** (de outra agência ou da rede) também pode gerar uma transação,
sem CMI. Nesse caso, indique a operação.

Se o comprador da proposta for de um agente da Rede ou Externo (só com nome, sem ficha em Entidades), a
transação também o mostra assim, com o agente em **Responsável pelo comprador**.

![Transação concluída](imagens/49-transacao-consulta.png)

## 10.2 Participantes

Os participantes ficam guardados na própria transação. Se mais tarde mudarem os proprietários do imóvel ou os
participantes da proposta, a transação **não muda**. Para corrigir os participantes da transação, use **Editar**.

## 10.3 Estados

| Venda | Arrendamento |
|-------|--------------|
| Em preparação | Em preparação |
| CPCV assinado | — |
| Escritura marcada | — |
| Concluída (escritura feita) | Concluída (contrato assinado) |
| Cancelada | Cancelada |

O **CPCV não é obrigatório**: uma venda pode passar de *Em preparação* diretamente a *Escritura marcada* ou a
*Concluída*.

Para mudar o estado:

1. Na ficha da transação, carregue em **Mudar estado**.
2. Escolha o **novo estado**. O CRM pede o que for preciso:
   - *CPCV assinado*: a data em que o CPCV foi assinado;
   - *Escritura marcada*: a data marcada para a escritura;
   - *Concluída*: a data da escritura (ou do contrato, no arrendamento);
   - *Cancelada*: o motivo do cancelamento.
3. Ao **concluir**, o CRM propõe alterações a outros registos, já marcadas:
   - o **imóvel** passa a *Vendido* (ou *Arrendado*);
   - o **CMI** passa a *Concluído*.

   Desmarque as que não quiser. **Só se aplicam as que ficarem marcadas.** Nada mais é alterado (outras
   propostas, visitas, procuras e tarefas ficam como estão).
4. Carregue em **Confirmar**.

As datas efetivas não podem ser no futuro. A data **marcada** para a escritura não pode ser anterior a hoje nem à
data do CPCV, e a data da escritura feita também não pode ser anterior à do CPCV. As datas do CPCV e da escritura (previstas ou
efetivas) nunca podem ser anteriores à **data de aceitação** da proposta (capítulo 9.4). Os nomes dos estados mudam-se em **Configurações → Listas de valores
→ Estados de transação**.

## 10.4 Reabrir

Uma transação concluída ou cancelada pode ser **reaberta**: em **Mudar estado** escolha, por exemplo,
*Em preparação* e indique o **motivo**. Se ao concluir foram feitas alterações ao imóvel ou ao CMI, o CRM propõe
**desfazê-las** (o imóvel volta ao estado anterior e o CMI volta a *Em curso*). Também aqui só se desfaz o que
ficar marcado.

As alterações feitas a outros registos ficam listadas no separador **Alterações feitas a outros registos**, e
tudo fica no histórico e na auditoria.

## 10.5 Documentos, contactos e eliminar

- Em **Documentos e ligações** registe as ligações para o CPCV, a escritura e outros documentos (OneDrive).
- Em **Contactos registados** fica o diário de contactos sobre o negócio.
- Se o negócio não avançou, prefira o estado *Cancelada*. Para **eliminar** uma transação (por exemplo, criada
  por engano):
  1. Carregue em **Eliminar** e escreva o **motivo** (obrigatório).
  2. Se a transação tem uma **comissão** ativa, o CRM não deixa: elimine primeiro a comissão (capítulo 11).
  3. Se a transação estava **concluída**, o CRM mostra o que pode desfazer (o estado do imóvel, o CMI). Deixe
     marcado só o que quer desfazer.
  4. Carregue em **Enviar para a lixeira**. O Administrador pode restaurá-la; o motivo fica na auditoria.

## 10.6 Quem pode fazer o quê

As permissões seguem a matriz do módulo **Transações** (Configurações / administração): o Consultor vê e edita
as transações de que é responsável; o Responsável de equipa as da sua equipa; o Administrador todas. As
alterações propostas ao imóvel e ao CMI só aparecem a quem também pode editar esses registos.
