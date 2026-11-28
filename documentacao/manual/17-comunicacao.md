# 17. Comunicação (emails e WhatsApp)

Neste capítulo: abrir uma conversa de **WhatsApp** com uma mensagem pronta (17.7), enviar um **email a uma entidade**, enviar uma **campanha** às entidades de um plano de Marketing
de Entidades, os **limites de envio** e, para o Administrador, os **remetentes** e a ligação ao Brevo.

> **Modo de ensaio.** Enquanto o CRM não estiver ligado à conta Brevo da empresa, aparece o aviso «Modo de
> ensaio». Pode experimentar tudo, mas **nenhum email é enviado de verdade**.

## 17.1 Regras importantes

- **Preparar não é enviar.** Um email «Preparado» ainda não saiu. Só sai quando carrega em **Enviar** e confirma.
- **Os estados de cada destinatário são diferentes:**
  - *Preparado*: ainda não foi enviado;
  - *Submetido*: o CRM pediu o envio, mas o Brevo ainda não respondeu;
  - *Aceite pelo fornecedor*: o Brevo aceitou o email;
  - *Entregue*: o Brevo confirmou a entrega;
  - *Falhou*: o Brevo recusou ou o email foi devolvido (o erro fica registado);
  - *Excluído*: esta pessoa não recebe (o motivo aparece ao lado).
- **Abrir não é entregar.** O CRM pode registar que o email foi aberto, mas isso é só informativo.
- **Não há envios repetidos.** Um envio só se envia uma vez. Na mesma campanha, cada endereço recebe só um email.
- **Campanhas e RGPD.** As campanhas seguem a regra do plano de Marketing de Entidades:
  - quem se **opôs a marketing** fica sempre de fora;
  - num plano com fundamento «Consentimento», só recebe quem deu consentimento.
- **Email a uma entidade.** É comunicação do negócio, não é marketing. Se a entidade se opôs a marketing, o CRM
  avisa: use esse email só para assuntos do negócio.

## 17.2 Enviar um email a uma entidade

1. Abra a ficha da entidade e, no bloco **Emails**, carregue em **Escrever email**. Também pode ir ao menu
   **Comunicação** e carregar em **Novo email**.
2. Escolha o **Remetente**, ou seja, o endereço de onde sai o email. Só aparecem os remetentes que pode usar.
3. Escreva o **Assunto** e a **Mensagem**. Se escrever `{nome}`, o CRM troca-o pelo nome da pessoa.
4. Carregue em **Preparar**. O email ainda **não** é enviado.
5. Na ficha do envio, confira quem vai receber e carregue em **Enviar…**.
6. Confirme. O CRM mostra quantos emails vai enviar e quanto ainda tem disponível nos limites.

![Novo email ou campanha](imagens/67-email-novo.png)

## 17.3 Enviar uma campanha

1. No menu **Comunicação**, carregue em **Nova campanha**.
2. Escolha o **Plano de Marketing de Entidades**. Recebem as entidades que estão ativas nesse plano e que pode
   consultar.
3. Escolha o remetente e escreva o assunto e a mensagem. No fim de cada campanha o CRM acrescenta o texto
   definido em Parâmetros (por exemplo, como deixar de receber).
4. Carregue em **Preparar**. O CRM mostra:
   - quantas entidades **vão receber**;
   - quantas ficam **excluídas** e porquê: sem email, oposição a marketing, falta de consentimento ou email
     repetido.
5. Se, entretanto, mudou consentimentos ou entidades do plano, carregue em **Recalcular destinatários**.
6. Carregue em **Enviar…** e confirme o número. Se o número tiver mudado (por exemplo, alguém se opôs entretanto),
   o CRM avisa e pede nova confirmação.

![Campanha preparada, com os destinatários](imagens/68-email-preparado.png)

![Confirmar o envio](imagens/69-email-confirmar.png)

Depois de enviado, a ficha mostra o estado de cada destinatário. Se alguns falharam por um problema temporário,
carregue em **Tentar outra vez os falhados**.

Para desistir de um envio que ainda não saiu, carregue em **Cancelar envio** e indique o motivo.

## 17.4 Limites de envio

Há três tipos de limite, por dia e por mês:

| Limite | O que é | Pode ser ultrapassado? |
|--------|---------|------------------------|
| **Os seus envios** | Máximo para cada pessoa (inicialmente 50 por dia e 1000 por mês) | Só com autorização |
| **Empresa** | Máximo de todos juntos (inicialmente 300 por dia e 9000 por mês) | Só com autorização |
| **Brevo** | O limite real do plano contratado no Brevo | **Nunca** |

O quadro dos limites aparece na página **Comunicação** e na confirmação de cada envio. Quando o uso chega a 80 %,
aparece um aviso nos **Alertas** do Dashboard.

**Se um envio ultrapassar um limite interno:**

1. O CRM não envia e mostra que limite seria ultrapassado.
2. Escreva o motivo e carregue em **Pedir autorização**.
3. O Administrador vê o pedido nos **Alertas** do Dashboard e, na ficha do envio, carrega em **Autorizar** ou
   **Recusar** (a recusa leva motivo).
4. Depois de autorizado, volte à ficha e carregue em **Enviar…**.

O Administrador pode também exceder um limite interno diretamente, indicando o motivo. O motivo fica registado.

## 17.5 Para o Administrador: Configurações → Emails

![Configurações → Emails](imagens/70-config-emails.png)

- **Ligação ao Brevo:** mostra se o CRM está em modo de ensaio ou ligado ao Brevo. Mostra também os domínios e se
  estão autenticados (SPF/DKIM).
- **Remetentes:**
  - **Central** é o endereço da empresa. Escolha se todos o podem usar ou só algumas pessoas.
  - **Individual** é o endereço de um consultor. Só ele o pode usar.
  - Para deixar de usar um remetente, abra-o e tire o visto de **Ativo**. Os remetentes não se apagam.
  - **Verificar no Brevo** confirma que cada endereço está registado e ativo no Brevo. Com o Brevo ligado, só se
    envia de remetentes confirmados.
- **Limites por pessoa:** escreva um limite diferente para uma pessoa. Deixe vazio para usar o geral e escreva 0
  para impedir os envios dessa pessoa.
- Os **limites gerais**, o limite do plano Brevo, a percentagem de aviso, o número de tentativas e o texto do fim
  das campanhas mudam-se em **Configurações → Parâmetros**.

Por omissão, só o Administrador autoriza exceder limites. Isto pode ser mudado nas permissões (Comunicação →
aprovar).

## 17.6 Ligar o CRM ao Brevo (uma vez, com apoio técnico)

Faça estes passos com calma e com apoio técnico. O CRM continua em modo de ensaio até ao fim.

1. No Brevo, crie a conta da empresa. Pode começar pelo plano gratuito.
2. No Brevo, em **Senders, Domains & Dedicated IPs → Domains**, acrescente o domínio **valormaximo.pt**. O Brevo
   mostra uns registos de DNS (SPF, DKIM e DMARC): crie-os na Amen, onde está o DNS do domínio.
3. No Brevo, em **Senders**, acrescente os endereços que vão enviar (o central e os dos consultores).
4. No Brevo, em **SMTP & API → API Keys**, crie uma chave. **Nunca a envie por email nem a ponha no Git.**
5. A chave fica guardada só no servidor, no ficheiro de configuração do CRM. Esse passo será feito consigo, com
   instruções próprias, quando decidir ligar.
6. No CRM, em **Configurações → Emails**, carregue em **Verificar no Brevo**. Os remetentes devem ficar
   «Confirmado pelo Brevo».
7. Em **Configurações → Parâmetros**, acerte os limites ao plano do Brevo. Por exemplo, no plano Starter o limite
   mensal é 5000 e não há limite diário (deixe vazio).

## 17.7 WhatsApp

O CRM abre a conversa no WhatsApp, no telemóvel ou no computador, mas **não envia a mensagem**. Só fica enviada
quando carrega em enviar dentro do WhatsApp. Por isso, **abrir a conversa não conta como contacto feito**.

1. Na ficha da entidade, junto ao telefone, carregue em **WhatsApp**.
2. Se quiser, escolha uma **Mensagem-modelo**. O texto aparece já com o nome da pessoa e o seu, e pode alterá-lo.
3. Carregue em **Abrir WhatsApp**. A conversa abre noutro separador ou na aplicação.
4. Envie (ou não) a mensagem no WhatsApp.
5. Volte ao CRM, que pergunta **«Enviou a mensagem?»**:
   - **Sim, registar o contacto**: fica um contacto do tipo WhatsApp em **Contactos registados**, na ficha da
     entidade;
   - **Não enviei**: não fica nada registado.

![Escolher a mensagem-modelo](imagens/74-whatsapp-modelo.png)

![Enviou a mensagem?](imagens/75-whatsapp-enviou.png)

Na ficha da entidade, o bloco **Contactos registados** é o diário de contactos dessa pessoa. Pode também
registar à mão chamadas, reuniões e emails. Um contacto mal registado pode ser **corrigido** ou **anulado**, e
fica sempre o histórico.

**Para o Administrador:** as mensagens-modelo criam-se em **Configurações → Emails e WhatsApp → Mensagens-modelo
do WhatsApp**:

- escreva `{nome}` para o nome da pessoa, `{nome_completo}` para o nome completo e `{consultor}` para quem envia;
- para deixar de usar uma mensagem, tire o visto de **Ativa**. As mensagens não se apagam.

![Mensagens-modelo](imagens/76-config-mensagens.png)
