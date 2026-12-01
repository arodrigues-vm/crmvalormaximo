#!/usr/bin/env bash
# F5-04 — Cópia de segurança diária, cifrada (restic), com versões e cópia fora da VPS (opcional, ex.: OneDrive).
# Corre sozinha todos os dias (temporizador instalado por infra/instalar-copias.sh). Também se pode correr à mão:
#     sudo bash infra/copia-seguranca.sh
# Guarda: base de dados (pg_dump), ficheiros (fotografias, documentos), configuração (.env.producao),
# versão do código e lista das migrações. Regista o resultado no CRM; se falhar, avisa os Administradores.

set -Eeuo pipefail
PASTA=/opt/crm-copias
export RESTIC_PASSWORD_FILE="$PASTA/chave-restic"
LOCAL="$PASTA/restic"
EXTERNO=$(cat "$PASTA/destino-externo" 2>/dev/null || true)      # ex.: rclone:onedrive:crm-copias
REGISTO="$PASTA/registo.log"
# Retenção proposta (POR CONFIRMAR pelo proprietário): 14 diárias, 8 semanais, 12 mensais.
RETENCAO=(--keep-daily 14 --keep-weekly 8 --keep-monthly 12)
cd /opt/crm
DC="docker compose -f docker-compose.prod.yml --env-file .env.producao"
PASSO="início"
TMP=""

log() { echo "$(date '+%F %T') $*" | tee -a "$REGISTO"; }
avisar() { $DC exec -T backend python manage.py aviso_copia "$@" >/dev/null 2>&1 || log "(não foi possível registar no CRM)"; }
falhou() {
  log "FALHOU no passo: $PASSO"
  avisar --falhou --texto "A cópia de $(date +%d/%m/%Y) falhou no passo: $PASSO. Veja $REGISTO na VPS."
  if [[ -n "$TMP" ]]; then rm -rf "$TMP"; fi
  exit 1
}
trap falhou ERR

[[ -f "$RESTIC_PASSWORD_FILE" ]] || { PASSO="chave em falta (corra infra/instalar-copias.sh)"; false; }
TMP=$(mktemp -d "$PASTA/tmp.XXXXXX"); chmod 700 "$TMP"
log "Cópia a começar"

PASSO="base de dados (pg_dump)"
$DC exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$TMP/crm.dump"
[[ -s "$TMP/crm.dump" ]]
$DC exec -T db pg_restore --list < "$TMP/crm.dump" > /dev/null   # o ficheiro abre-se (não está danificado)

PASSO="ficheiros (fotografias e documentos)"
$DC exec -T backend tar czf - -C /dados media > "$TMP/ficheiros.tar.gz"
tar tzf "$TMP/ficheiros.tar.gz" > /dev/null

PASSO="configuração e versão"
cp .env.producao "$TMP/env-producao"
git rev-parse HEAD > "$TMP/versao-codigo.txt"
$DC exec -T backend python manage.py showmigrations --plan > "$TMP/migracoes.txt"

PASSO="guardar na cópia local cifrada"
restic -r "$LOCAL" backup "$TMP" --tag crm --host crm-vps -q
restic -r "$LOCAL" forget "${RETENCAO[@]}" --prune -q

if [[ -n "$EXTERNO" ]]; then
  PASSO="guardar na cópia externa ($EXTERNO)"
  restic -r "$EXTERNO" backup "$TMP" --tag crm --host crm-vps -q
  restic -r "$EXTERNO" forget "${RETENCAO[@]}" --prune -q
fi

if [[ "$(date +%u)" == "7" ]]; then  # ao domingo, verifica uma parte dos dados guardados
  PASSO="verificação semanal"
  restic -r "$LOCAL" check --read-data-subset=10% -q
  if [[ -n "$EXTERNO" ]]; then restic -r "$EXTERNO" check --read-data-subset=5% -q; fi
fi

TAM=$(du -sh "$TMP" | cut -f1)
rm -rf "$TMP"; TMP=""
DESTINOS="local"
if [[ -n "$EXTERNO" ]]; then DESTINOS="local + externa"; fi
log "Cópia concluída ($TAM; $DESTINOS)"
avisar --concluida --texto "Cópia de $(date +%d/%m/%Y): $TAM ($DESTINOS)."
