# F5-03 — Verificação da VPS da Amen

Objetivo (Plano V1.0, cap. 30):
- confirmar que a VPS (Ubuntu 24.04, 2 processadores, 2 GB de memória, 75 GB de disco) aguenta o CRM;
- confirmar que está bem protegida;
- decidir **com números** se são precisos 4 GB de memória.

**Nada é contratado nem alterado sem a sua aprovação.**

## Passo 1 — Verificação (só leitura)

Este guião **não muda nada**. Só lê o estado da VPS e diz o que está bem (OK) e o que convém tratar (ATENÇÃO).

1. Entre na VPS e atualize o CRM com o comando habitual.
2. Corra:
   ```bash
   cd /opt/crm && sudo bash infra/verificar-vps.sh
   ```
3. Envie-me as linhas que começam por **ATENÇÃO**. O relatório completo fica em `/opt/crm-verificacoes/`.

O que é verificado:
- sistema, memória, swap, disco, atualizações pendentes e atualizações automáticas de segurança;
- firewall (ufw), entrada por SSH (como root, com palavra-passe ou só com chave), fail2ban, portas abertas;
- os serviços do CRM e a memória de cada um, o ambiente e as permissões do `.env.producao`;
- HTTPS: certificado e dias até expirar, HSTS, redirecionamento de http para https, configuração do nginx, saúde do
  CRM;
- cópias de segurança (F5-04).

## Passo 2 — Ensaio de carga (base de dados à parte)

Mede os tempos de resposta e a memória com 20 000 entidades fictícias. Funciona assim:
- usa uma base de dados **separada** (`crm_carga`), que é apagada no fim;
- não toca nos dados do CRM nem nos outros sites;
- recusa correr se o CRM estiver em produção.

```bash
cd /opt/crm && sudo bash infra/ensaio-carga-vps.sh
```

Demora uns minutos. Durante o ensaio a VPS fica mais lenta, por isso **faça-o fora do horário de trabalho**.

O relatório inclui a **memória máxima** usada durante a medição. Para comparar, os resultados no ambiente de
desenvolvimento estão em `SEGURANCA_E_CARGA.md`.

## Passo 3 — Decisão sobre a memória

Regra proposta para decidir:
- **Fica com 2 GB** se, no ensaio, a memória usada ficar abaixo de ~1,6 GB, a swap quase não for usada e os pedidos
  da lista responderem em menos de 1 segundo.
- **Passa a 4 GB** se a swap for muito usada ou os tempos subirem muito. A contratação fica sempre consigo.

## Melhorias de proteção (cada uma só com aprovação)

Conforme o resultado do Passo 1, posso propor, uma de cada vez, com o comando exato e o que faz:
- entrada por SSH só com chave e sem root;
- fail2ban (bloqueia quem tenta adivinhar palavras-passe);
- atualizações automáticas de segurança;
- HSTS (`DJANGO_HSTS_SECONDS`) depois de confirmar que o HTTPS está estável.

**Nenhuma é aplicada sem antes lhe explicar o que é e sem a sua confirmação.** Não mexem nos outros sites
(alexandre, certificados, ferramentas).
