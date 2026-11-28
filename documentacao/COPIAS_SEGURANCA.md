# Cópias de segurança e regresso a uma versão anterior

Procedimento manual, até existir o backup automático (F5-04). Tudo se faz na VPS, na pasta `/opt/crm`, com o
utilizador `arodrigues` (usa `sudo`). As cópias ficam em `/opt/crm-copias`, fora do repositório: **nunca vão para o
Git**, porque têm dados e segredos.

Abreviatura usada abaixo (copie-a primeiro, em cada sessão no servidor):

```bash
cd /opt/crm && DC="sudo docker compose -f docker-compose.prod.yml --env-file .env.producao"
```

## Cópias registadas

| Data | Código (ramo no GitHub) | Ficheiros na VPS | Motivo |
|------|--------------------------|------------------|--------|
| 28/11/2026 | `copia-antes-angariacao-2026-11-28` (commit 183d7ce) | `/opt/crm-copias/`: `crm-2026-11-28.dump` (924K), `ficheiros-2026-11-28.tar.gz` (178K), `env-producao-2026-11-28` — confirmados | Antes do módulo «Apoio à Angariação» (D-60). Fase 4 completa. |

## 1. Fazer uma cópia (dados)

```bash
sudo mkdir -p /opt/crm-copias && sudo chmod 700 /opt/crm-copias
```

```bash
$DC exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' | sudo tee /opt/crm-copias/crm-AAAA-MM-DD.dump > /dev/null
```

```bash
$DC exec -T backend tar czf - -C /dados media | sudo tee /opt/crm-copias/ficheiros-AAAA-MM-DD.tar.gz > /dev/null
```

```bash
sudo cp .env.producao /opt/crm-copias/env-producao-AAAA-MM-DD && sudo sh -c 'chmod 600 /opt/crm-copias/*'
```

```bash
sudo ls -lh /opt/crm-copias
```

Os três ficheiros devem aparecer com tamanho maior do que zero. Guarde também uma cópia fora da VPS (por exemplo,
descarregada para um computador seguro), porque uma cópia que só existe no próprio servidor não protege de uma
avaria do servidor.

## 2. Voltar à versão anterior (código + dados)

Código e dados voltam **juntos**: uma versão antiga do código com dados criados por uma versão mais nova pode não
funcionar.

1. Parar o CRM (o nginx e os outros sites não são tocados):
   ```bash
   $DC stop backend operacional web
   ```
2. Pôr o código da cópia:
   ```bash
   git fetch origin copia-antes-angariacao-2026-11-28 && git checkout FETCH_HEAD
   ```
3. Repor a base de dados:
   ```bash
   $DC exec -T db sh -c 'dropdb -U "$POSTGRES_USER" "$POSTGRES_DB" && createdb -U "$POSTGRES_USER" "$POSTGRES_DB"'
   ```
   ```bash
   $DC exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' < /opt/crm-copias/crm-AAAA-MM-DD.dump
   ```
4. Reinstalar (arranca o CRM com o código da cópia):
   ```bash
   sudo bash infra/instalar-vps.sh --nginx --dominio crm.valormaximo.pt
   ```
5. Repor as fotografias e anexos:
   ```bash
   $DC exec -T backend sh -c 'rm -rf /dados/media && tar xzf - -C /dados' < /opt/crm-copias/ficheiros-AAAA-MM-DD.tar.gz
   ```

Para mais tarde voltar à versão atual: `git checkout desenvolvimento && git pull` e reinstalar.
