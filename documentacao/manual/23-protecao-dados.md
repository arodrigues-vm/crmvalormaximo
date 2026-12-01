# 23. Proteção de dados (RGPD)

O CRM ajuda a cumprir o RGPD em três coisas:
- dar a uma pessoa a **cópia dos seus dados**;
- **anonimizar** uma pessoa, quando é possível;
- definir **prazos de conservação**.

**O CRM nunca apaga dados sozinho.** Os prazos legais não vêm preenchidos: têm de ser indicados por quem tem
competência (jurista, contabilista). Cumprir o RGPD depende também dos procedimentos da empresa, não só do CRM.

## 23.1 Uma pessoa pede uma cópia dos seus dados

1. Abra a ficha da entidade.
2. Abra o bloco **Direitos da pessoa (RGPD)** e carregue em **Descarregar os dados pessoais**.
3. Recebe um ficheiro com tudo o que o CRM guarda sobre a pessoa:
   - a ficha;
   - o histórico do consentimento de marketing;
   - as relações;
   - imóveis, oportunidades, procuras, visitas, propostas, transações e CMI;
   - os contactos registados e os emails recebidos.
4. Entregue-o à pessoa por um meio seguro.

O pedido fica registado na auditoria. Só aparece a quem pode exportar entidades.

![Direitos da pessoa](imagens/108-rgpd-entidade.png)

## 23.2 Anonimizar uma pessoa

Anonimizar apaga os dados pessoais e mantém os registos de negócio sem nome. Por exemplo, a oportunidade continua a
existir, mas ligada a «Anonimizado ENT-…».

- Está **desligada** até os procedimentos serem validados juridicamente. Liga-se em **Configurações → Parâmetros →
  «Proteção de dados: permitir anonimizar entidades»**.
- Só o **Administrador** anonimiza.
- **Não é possível** quando há obrigação de conservar: a pessoa participa em **transações**, **propostas** ou **CMI**.
  O CRM mostra o motivo.

Passos:
1. Na ficha, bloco **Direitos da pessoa (RGPD)**, carregue em **Anonimizar esta entidade…**.
2. Leia o aviso. **Não se pode desfazer.**
3. Escreva a referência da entidade (ex.: ENT-000014) e carregue em **Anonimizar**.

O que acontece:
- **apagam-se:**
  - nome, contactos, morada, NIF, documento de identificação e observações;
  - telefones e relações com outras entidades;
  - o histórico de alterações desta entidade e os resumos dos contactos registados;
- **fica:** a marcação «opõe-se a marketing», para nunca mais ser contactada;
- a anonimização em si fica registada na auditoria, sem os dados pessoais.

## 23.3 Prazos de conservação

Em **Configurações → Proteção de dados**, há uma regra para cada tipo de dados:
- contactos sem negócio;
- contactos só de marketing;
- CMI terminados;
- transações;
- registos de auditoria;
- dados brutos das importações.

Para cada uma:
1. Abra a regra.
2. Escreva o **Prazo (meses)**, a **Base legal** e **quem validou** (ex.: «Dr.ª X, jurista, parecer de …»).
3. Carregue em **Guardar e ativar**. Sem os três dados, a regra não se ativa.

O quadro **O que passou o prazo** mostra, para as regras ativas, quantos registos já passaram o prazo, com exemplos.
**Não apaga nada**: decida caso a caso. Por exemplo:
- anonimizar uma entidade (23.2);
- apagar os dados do ficheiro de um lote de importação (cap. 22).

![Prazos de conservação](imagens/109-rgpd-configuracoes.png)

## 23.4 O que ainda depende da empresa

- Validar, com o jurista, as bases legais e os prazos de cada tipo de dados.
- Rever os contratos com os fornecedores que tratam dados:
  - Amen (alojamento);
  - Brevo (emails);
  - Microsoft (OneDrive, cópias);
  - Google ou Apple (notificações no telemóvel).
- Ter um procedimento para responder aos pedidos das pessoas no prazo legal.
