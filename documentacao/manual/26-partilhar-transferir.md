# 26. Partilhar e transferir registos

Cada registo (entidade, imóvel, angariação, oportunidade, procura, visita, proposta, transação, tarefa,
compromisso…) tem um **responsável**: a pessoa que o acompanha. Por omissão, o Consultor e o Assistente só veem
os registos de que são responsáveis ou que foram **partilhados** com eles.

- **Transferir** muda o responsável (por exemplo, quando um consultor sai ou vai de férias).
- **Partilhar** dá acesso a mais uma pessoa, sem mudar o responsável (por exemplo, um assistente que prepara a
  documentação).

Só muda o registo onde está: **os registos relacionados ficam como estão** (transferir um imóvel não transfere
o cliente, a angariação nem as visitas — se for preciso, faça-o em cada um).

Tudo isto faz-se no bloco **Responsável e partilhas**, no fim de cada ficha, antes do Histórico. Os campos
**Responsável** e **Partilhado com** aparecem no mesmo formato das restantes fichas: o nome do campo e, por
baixo, as pessoas.

![Bloco Responsável e partilhas](imagens/161-responsavel-e-partilhas.png)

## Quem pode fazer o quê (por omissão)

| Perfil | Transferir e partilhar |
|--------|------------------------|
| Administrador | Diretamente, para qualquer pessoa |
| Responsável de Equipa | Diretamente, dentro da sua equipa |
| Consultor e Assistente | Só **pedem**; o pedido vai a quem pode autorizar |

O Administrador pode mudar estas permissões (operações «Partilhar» e «Transferir» de cada módulo).

## Pedir uma partilha ou transferência (Consultor ou Assistente)

1. Abra a ficha e, no bloco **Responsável e partilhas**, carregue em **Pedir partilha…** ou **Pedir
   transferência…**.
2. Escolha a pessoa e escreva o **motivo** (obrigatório).
3. Carregue em **Enviar pedido**.

![Pedir uma partilha](imagens/124-partilha-pedido.png)

O pedido fica **À espera de autorização** e quem o pode autorizar recebe um aviso (sino e, se configurado,
email). Enquanto espera, pode **Cancelar pedido**. Quando houver decisão, recebe também um aviso.

## Autorizar ou recusar (Administrador ou Responsável de Equipa)

1. Abra o aviso, ou a ficha: o bloco **Responsável e partilhas** abre sozinho quando há pedidos que pode decidir.
2. Leia quem pediu, o quê e porquê.
3. Carregue em **Autorizar** (pode deixar uma observação) ou em **Recusar** (o motivo da recusa é obrigatório).

![Pedido à espera de autorização](imagens/125-partilha-autorizar.png)

## Transferir ou partilhar diretamente (Administrador ou Responsável de Equipa)

1. No bloco **Responsável e partilhas**, carregue em **Transferir…** ou **Partilhar…**.
2. Escolha a pessoa (o Responsável de Equipa só vê as pessoas da sua equipa) e escreva o **motivo**.
3. Na transferência, marque **Continuar a partilhar com o responsável atual** se a pessoa anterior deve manter
   o acesso (por exemplo, nas férias).
4. Se outra pessoa lhe pediu a alteração de viva voz, escolha-a em **A pedido de** — fica registado quem pediu.
5. Carregue em **Confirmar**.

![Transferir para outra pessoa](imagens/127-transferir.png)

Para retirar o acesso a alguém, carregue em **Deixar de partilhar** ao lado do nome.

## O que fica registado

No mesmo bloco, em **Registo de transferências e partilhas**, fica cada movimento: o tipo, de quem e para quem,
**quem pediu**, **quem autorizou**, as datas e o **motivo**. Este registo não se altera nem se apaga e também
fica na auditoria.

![Registo de partilhas](imagens/126-partilha-registo.png)

Mudar o campo **Responsável** ao editar a ficha (quem tem permissão) também fica neste registo, com o motivo
«Alterado ao editar a ficha».

No telemóvel o bloco aparece igual, em coluna.

![No telemóvel](imagens/128-partilha-telemovel.png)

## Pedidos e transferências (lista central)

No menu **Organização → Pedidos e transferências** encontra, num só sítio:

- **Pedidos por decidir** — os pedidos de transferência ou de partilha que pode autorizar ou recusar, e os que fez
  e ainda não foram decididos. Carregue em **Autorizar** ou **Recusar** (o CRM pede confirmação, como na ficha).

### Transferir todos os registos de uma pessoa (Administrador ou Responsável de Equipa)

Útil quando alguém sai da empresa ou fica muito tempo ausente.

1. Em **De**, escolha a pessoa que deixa os registos.
2. Em **Para**, escolha quem fica com eles (só aparecem pessoas do seu âmbito).
3. Em **Tipos de registo a transferir**, veja quantos registos há de cada tipo e retire os que não quer passar.
4. Escreva o **Motivo** (obrigatório).
5. Se quiser que a pessoa anterior continue a ver os registos, marque **Manter a pessoa anterior com acesso**.
6. Carregue em **Transferir N registos**. Aparece o resumo por tipo; confirme em **Confirmar e transferir**.

![Pedidos e transferências](imagens/156-pedidos-transferencias.png)

![Confirmar a transferência](imagens/157-transferir-confirmar.png)

Só passam os registos de que a pessoa é responsável e que pode transferir. Cada registo fica com o seu
**Registo de transferências e partilhas** (com o motivo) e a operação fica na auditoria. Quem recebe os registos
tem um único aviso no sino. Se, entretanto, o número de registos mudar, o CRM pede para rever antes de transferir.

## Onde não existe

Não há partilha nem transferência no Glossário, nos guiões e objeções do Apoio à Angariação (todos consultam),
nas comissões, nos documentos de faturação dos consultores e nos envios de email (o responsável é o próprio
consultor).
