#!/usr/bin/env bash
# F5-03 — Ensaio de carga na VPS, numa base de dados SEPARADA (crm_carga), apagada no fim.
# Não toca nos dados do CRM nem nos outros sites. Só com dados fictícios. Recusa correr em produção.
#
# Uso (na VPS, na pasta /opt/crm):   sudo bash infra/ensaio-carga-vps.sh [N.º de entidades, por omissão 20000]
# Resultado: /opt/crm-verificacoes/carga-AAAA-MM-DD-HHMM.md (tempos de resposta + memória durante o ensaio)

set -euo pipefail
N="${1:-20000}"
cd /opt/crm
DC="docker compose -f docker-compose.prod.yml --env-file .env.producao"
AMB=$(grep -h '^CRM_AMBIENTE=' .env.producao | cut -d= -f2)
if [[ "$AMB" == "producao" ]]; then echo "Recusado: o CRM está em produção."; exit 1; fi
set -a; . ./.env.producao; set +a
URL="postgres://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/crm_carga"
mkdir -p /opt/crm-verificacoes && chmod 700 /opt/crm-verificacoes
REL="/opt/crm-verificacoes/carga-$(date +%F-%H%M).md"
MEM="/opt/crm-verificacoes/carga-memoria-$(date +%F-%H%M).txt"

limpar() {
  echo "A apagar a base de dados do ensaio…"
  $DC exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --if-exists crm_carga' || true
  [[ -n "${PID_MEM:-}" ]] && kill "$PID_MEM" 2>/dev/null || true
}
trap limpar EXIT

echo "1/4 Base de dados separada crm_carga"
$DC exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --if-exists crm_carga && createdb -U "$POSTGRES_USER" crm_carga'
echo "2/4 Estrutura (migrações) na base do ensaio"
$DC run --rm -T -e DATABASE_URL="$URL" backend python manage.py migrate -v0
echo "3/4 Gerar $N entidades fictícias (e imóveis, oportunidades, procuras, tarefas)"
$DC run --rm -T -e DATABASE_URL="$URL" backend python manage.py ensaio_carga --gerar "$N"
echo "4/4 Medir (a memória do servidor é registada de 5 em 5 segundos)"
( while true; do date +%T; free -m | awk '/^Mem:/{print "  memória usada: "$3" MB de "$2" MB"}';
  docker stats --no-stream --format '  {{.Name}}: {{.MemUsage}} {{.CPUPerc}}'; sleep 5; done ) > "$MEM" &
PID_MEM=$!
$DC run --rm -T -e DATABASE_URL="$URL" backend python manage.py ensaio_carga --medir > "$REL"
kill "$PID_MEM" 2>/dev/null || true
{ echo; echo "## Memória do servidor durante a medição (máximo)"; echo;
  echo "- $(grep 'memória usada' "$MEM" | sort -t: -k2 -n | tail -1)"; } >> "$REL"
cat "$REL"
echo
echo "Relatório: $REL · memória detalhada: $MEM"
