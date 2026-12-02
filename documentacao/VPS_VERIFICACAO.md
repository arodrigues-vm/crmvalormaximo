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
- travar tentativas repetidas no SSH: recomendado `ufw limit` (sem programas novos nem memória) em vez do fail2ban;
- atualizações automáticas de segurança;
- HSTS (`DJANGO_HSTS_SECONDS`) depois de confirmar que o HTTPS está estável.

**Nenhuma é aplicada sem antes lhe explicar o que é e sem a sua confirmação.** Não mexem nos outros sites
(alexandre, certificados, ferramentas).

## Registo das verificações

| Data | Resultado | Ações |
|------|-----------|-------|
| 01/12/2026 18:17 | 7 avisos: swap 521 MB (memória disponível 650 MB), reinício e 55 atualizações pendentes, SSH root com chave, sem fail2ban, sem cópias recentes/automáticas | Apagada a versão antiga do CRM (Codex) a pedido do proprietário (+681 MB); limpos 6,5 GB de restos de compilação do Docker; instaladas as cópias automáticas (1.ª cópia 22:24); atualizações instaladas e VPS reiniciada |
| 01/12/2026 22:31 | 2 avisos (SSH root com chave, sem fail2ban). Memória disponível 915 MB, swap 0 MB, disco 8,9 GB de 72 GB, HTTPS e certificado OK, cópias agendadas | Decisão sobre 4 GB: **não necessário por agora** (confirmar com o ensaio de carga). SSH root e fail2ban: por decidir pelo proprietário |
| 02/12/2026 15:39 | **0 avisos.** Memória disponível 952 MB; disco 9,1 GB de 72 GB; 3 cópias cifradas (local + OneDrive) | Entrada SSH como root desligada (`/etc/ssh/sshd_config.d/00-sem-root.conf`); SSH com `ufw limit` em vez de fail2ban (decisão do proprietário, por recomendação) |
| 02/12/2026 15:58 | Ensaio de carga na VPS (20 000 entidades, Responsável): memória máxima 1 083 MB de 1 855 MB; listas 0,3–0,8 s, compatíveis 1,4 s | **Memória: 2 GB chegam.** Otimizadas as partilhas (subconsulta) e os compatíveis (pré-filtro); repetir o ensaio depois da atualização |
| 02/12/2026 19:38 | Ensaio de carga repetido após as otimizações: listas 0,13–0,26 s, ficha 0,08 s, compatíveis 0,97 s; memória máx. 1 076 MB | Confirmado: **2 GB chegam**; F5-03 concluída |
