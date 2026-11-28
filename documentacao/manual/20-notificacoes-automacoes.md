# 20. Notificações e automações

Neste capítulo: o **sino**, as notificações por **email** e no **telemóvel ou computador**, as **suas
preferências** e, para o Administrador, as **automações** («quando acontece isto, faz aquilo»).

## 20.1 O sino

O sino, no canto superior direito, mostra as notificações que ainda não leu. O número vermelho indica quantas são.

![O sino](imagens/77-sino.png)

1. Carregue no sino.
2. Carregue numa notificação para abrir o registo. Fica marcada como lida.
3. O **✕** marca uma notificação como lida sem abrir o registo. **Marcar todas como lidas** limpa a lista.

**Que notificações existem:**

| Notificação | Quando chega |
|-------------|--------------|
| Nova oportunidade atribuída | Alguém cria uma oportunidade de angariação e a põe em seu nome. |
| Tarefa para hoje | Uma tarefa sua tem prazo hoje. |
| Tarefa atrasada | Uma tarefa sua passou o prazo. |
| Compromisso a começar | Antes de um compromisso seu (por omissão, 24 horas antes). |
| Visita a começar | Antes de uma visita sua com hora marcada (por omissão, 60 minutos antes). |
| Aniversário de cliente | No dia de anos de uma entidade de que é responsável. |
| CMI a expirar | Quando um CMI seu chega a um dos avisos de fim (120, 60 e 30 dias). |
| Pedido à espera da sua decisão | Quando há um pedido que pode autorizar (por exemplo, um envio de emails acima do limite). |
| Avisos das automações | Quando uma automação o avisa (ver 20.4). |

Cada acontecimento só dá **uma** notificação. Por exemplo, a mesma tarefa atrasada não volta a notificar.
Só recebe notificações sobre registos que pode ver.

## 20.2 As suas preferências

1. Carregue no seu nome (canto superior direito) para abrir **A minha conta**, ou, no sino, carregue em
   **Preferências**.
2. Na tabela **Notificações**, escolha por onde recebe cada uma: **Sino**, **Email** ou **Telemóvel / computador**.
3. As alterações ficam guardadas logo.

![Preferências de notificação](imagens/78-preferencias-notificacoes.png)

As notificações que o Administrador tornou **obrigatórias** aparecem bloqueadas.

## 20.3 Receber no telemóvel ou no computador

Recebe as notificações mesmo com o CRM fechado, como as de uma aplicação.

1. No aparelho onde quer receber, abra o CRM e entre.
2. Em **A minha conta → Notificações**, carregue em **Receber notificações neste aparelho**.
3. O navegador pergunta se autoriza as notificações. Carregue em **Permitir**.
4. Carregue em **Enviar notificação de teste** para confirmar. Deve aparecer uma notificação no aparelho.

- Repita os passos em cada aparelho (telemóvel, computador do escritório…).
- **iPhone:** primeiro instale o CRM no ecrã principal (no Safari, **Partilhar → Adicionar ao ecrã principal**).
  Depois abra-o pelo ícone e siga os passos.
- Para deixar de receber num aparelho, carregue em **Remover** junto ao nome desse aparelho.
- Ao tocar numa notificação, o CRM abre no registo certo.

**Sobre os estados de envio:** o CRM regista cada envio por email ou para o telemóvel:
- **emitida** quer dizer que o serviço de email ou de notificações a aceitou;
- **entregue** só aparece quando há confirmação (nos emails, pelo Brevo).

As notificações por email usam o **remetente central** e contam para o limite do Brevo. Enquanto o CRM estiver em
modo de ensaio, os emails não saem de verdade.

## 20.4 Para o Administrador: Configurações → Notificações

![Configurações → Notificações](imagens/79-config-notificacoes.png)

Para cada notificação, escolha:
- **Ligada**: se existe para alguém;
- **Sino**, **Email** e **Telemóvel**: por onde chega a quem não mudou as suas preferências;
- **Obrigatória**: as pessoas não a podem desligar nem mudar.

Carregue em **Guardar**. Por baixo aparece o resumo dos envios de hoje.

Em **Configurações → Parâmetros** pode mudar:
- o máximo de notificações por pessoa e por dia, em cada canal (inicialmente 30, para evitar excessos);
- quanto tempo antes chegam os avisos de compromissos e visitas.

## 20.5 Para o Administrador: Automações

Uma automação faz uma coisa sozinha quando algo acontece:
- **criar uma tarefa** ligada ao registo;
- **avisar** alguém (aparece no sino e segue pelos canais que essa pessoa escolheu).

![Automações](imagens/80-automacoes.png)

O CRM traz quatro automações de exemplo, **todas desligadas**:
- Ligar a uma lead nova (cria tarefa);
- CMI a 30 dias do fim (avisa);
- Aniversário de cliente (avisa);
- Tarefa atrasada há 3 dias (avisa).

**Ligar ou desligar:** use a caixa da coluna **Estado**.

**Criar ou alterar:**

1. Carregue em **Nova automação**, ou no nome de uma automação que já existe.
2. **Quando:** escolha o acontecimento. Há dois grupos:
   - registos novos: oportunidade, procura, entidade, visita ou proposta criada;
   - datas: CMI perto do fim, escritura prevista, aniversário, tarefa atrasada.
3. Nas datas, indique os **dias** (por exemplo, 30 dias antes do fim do CMI).
4. Se quiser, carregue em **Acrescentar condição**, por exemplo «Só se Origem do contacto = Site».
5. **Fazer:** **Criar tarefa** (com o prazo em dias) ou **Avisar**.
6. Escolha a pessoa: **O responsável do registo** ou uma pessoa concreta.
7. Escreva o **título**. Pode usar `{nome}` e `{referencia}` para o CRM preencher.
8. Carregue em **Guardar**.

![Alterar uma automação](imagens/81-automacao-editar.png)

**Regras de segurança:**
- Só reage ao que acontecer **depois de a ligar**. Ligar uma automação não mexe em registos antigos.
- O mesmo acontecimento **nunca** dispara duas vezes.
- Se a pessoa a avisar não puder ver o registo, a automação **não avisa** e regista o motivo. As automações não
  passam por cima das permissões.
- As automações não alteram campos nem estados dos registos.
- Correm de 5 em 5 minutos.
- Em **Execuções** vê o que cada automação fez: feitas, ignoradas (com o motivo) e falhas.
- As automações não se apagam: desligam-se e fica o histórico.
