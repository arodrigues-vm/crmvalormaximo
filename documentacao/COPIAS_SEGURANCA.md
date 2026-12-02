# Cópias de segurança e regresso a uma versão anterior

As **cópias automáticas diárias** (F5-04) estão descritas no fim deste documento (secção «Cópias automáticas»). O
procedimento manual abaixo continua válido, por exemplo antes de uma atualização grande. Tudo se faz na VPS, na pasta `/opt/crm`, com o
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

## Cópias automáticas (F5-04)

Todos os dias, às 03:17, a VPS faz sozinha uma cópia **cifrada** (programa `restic`) de:
- a base de dados;
- os ficheiros (fotografias, documentos);
- a configuração (`.env.producao`);
- a versão do código e a lista das migrações.

O que fica guardado:
- **Cópia local** em `/opt/crm-copias/restic`.
- **Cópia fora da VPS** (OneDrive), quando estiver configurada. Uma cópia que só existe na própria VPS não protege de
  uma avaria da VPS.
- **Versões:** 14 diárias, 8 semanais e 12 mensais. **Proposta por confirmar pelo proprietário.**
- **Verificação:** ao domingo, confere uma parte dos dados guardados.

O resultado fica na auditoria do CRM. Se a cópia **falhar**, os Administradores recebem o aviso «A cópia de segurança
falhou» (sino, email e telemóvel). Se passarem **2 dias sem cópia**, o Dashboard mostra um alerta.

### Instalar (uma vez, com aprovação)

1. Atualize o CRM na VPS (comando habitual de atualização).
2. Instale as cópias automáticas. Instala os programas `restic` e `rclone`, cria a chave e agenda a cópia diária:
   ```bash
   cd /opt/crm && sudo bash infra/instalar-copias.sh
   ```
3. **Guarde a chave fora da VPS** (num gestor de palavras-passe, por exemplo). Sem ela, as cópias **não abrem**. Para
   a ver:
   ```bash
   sudo cat /opt/crm-copias/chave-restic
   ```
4. Faça já uma cópia de ensaio. Deve terminar com «Cópia concluída»:
   ```bash
   sudo bash /opt/crm/infra/copia-seguranca.sh
   ```

### Juntar a cópia no OneDrive (fora da VPS)

Cuidados aprendidos na instalação (02/12/2026):
- Corra `rclone authorize "onedrive" --auth-no-open-browser > autorizacao.txt` e abra o endereço numa **janela
  InPrivate**, para entrar com a conta certa (o navegador pode entrar sozinho noutra conta Microsoft).
- Copie o texto de `{` a `}` **inclusive**; nunca o cole em conversas; apague o `autorizacao.txt` no fim (se estiver
  numa pasta do OneDrive, esvazie também a Reciclagem).
- Na pergunta `config_driveid`, escolha o disco **«OneDrive (personal)»** (a conta pode ter vários discos técnicos).
- Confirme com `sudo rclone lsd onedrive:` que aparecem as pastas do seu OneDrive.
- O rclone tem de ter a **mesma versão** no computador e na VPS. O `instalar-copias.sh` instala a versão oficial
atual (a do Ubuntu é antiga e dá o erro «Couldn't decode response … invalid character»).

O OneDrive tem de ser autorizado num computador com navegador. Faz-se uma vez:

1. No seu computador (Windows), descarregue o `rclone` de rclone.org/downloads e descompacte-o.
2. Na pasta do rclone, abra uma janela de comandos e escreva `rclone authorize "onedrive"`. Abre o navegador:
   entre na conta Microsoft e autorize. A janela mostra um código longo entre `--->` e `<---`: copie-o.
3. Na VPS, corra `sudo rclone config` e responda:
   - `n` (novo);
   - nome `onedrive`;
   - tipo `onedrive`;
   - Enter nas perguntas seguintes, até «Use web browser to automatically authenticate?»: aí responda `n` e cole o
     código;
   - escolha «OneDrive Personal or Business»;
   - confirme.
4. Ligue a cópia externa:
   ```bash
   cd /opt/crm && sudo bash infra/instalar-copias.sh --externo rclone:onedrive:crm-copias
   ```

### Ensaio de reposição (obrigatório antes do lançamento, AT-16)

Repõe a última cópia numa base de dados **separada** e compara com o CRM. Não toca nos dados do CRM e no fim apaga
tudo o que criou.

```bash
cd /opt/crm && sudo bash infra/restaurar-ensaio.sh
```

Para provar que se recupera **sem a VPS**, use a cópia do OneDrive:

```bash
cd /opt/crm && sudo bash infra/restaurar-ensaio.sh --externo
```

O relatório fica em `/opt/crm-verificacoes/`. Registe cada ensaio na tabela abaixo.

| Data | Origem (local / OneDrive) | Resultado | Quem |
|------|---------------------------|-----------|------|
| 01/12/2026 22:36 | Local (cópia e7c521b2 de 22:24) | **Aprovado**: 113 migrações, todas as tabelas conferidas iguais (auditoria +1 = o registo da própria cópia), 2 ficheiros, configuração completa | Proprietário (VPS) |
| 02/12/2026 12:02 | OneDrive de uma conta secundária, por engano (`rclone:onedrive:crm-copias`, cópia 7ac3fdd0 de 12:01) | **Aprovado**: 113 migrações, tabelas iguais (auditoria +1 = registo da própria cópia), 2 ficheiros, configuração completa ; depois mudado para a conta principal | Proprietário (VPS) |
| 02/12/2026 15:03 | OneDrive da conta principal («Alexandre - Pessoal», disco «OneDrive (personal)», cópia 221b60cb de 15:02) | **Aprovado**: 113 migrações, tabelas iguais (auditoria +1), 2 ficheiros, configuração completa | Proprietário (VPS) |

**Separação das chaves:** a chave das cópias fica na VPS (só o `root` a lê) e numa cópia fora dela. A conta do
OneDrive deve ter verificação em dois passos. As cópias externas só se abrem com a chave.

**Ensaiado fora da VPS** (01/12/2026, ambiente de desenvolvimento, com o Docker simulado):
- a cópia, a verificação do ficheiro da base de dados e o arquivo cifrado funcionaram;
- a reposição numa base de dados separada recuperou as 112 migrações, os mesmos números de registos e os ficheiros;
- uma falha simulada parou a cópia sem deixar restos e avisou o Administrador.

