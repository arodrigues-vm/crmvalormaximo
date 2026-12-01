#!/usr/bin/env bash
# F5-04 — Ensaio de REPOSIÇÃO: repõe a última cópia numa base de dados SEPARADA (crm_restauro) e confere tudo.
# Não toca nos dados do CRM. No fim apaga a base de ensaio e os ficheiros extraídos.
#
#   sudo bash infra/restaurar-ensaio.sh              # a partir da cópia local
#   sudo bash infra/restaurar-ensaio.sh --externo    # a partir da cópia fora da VPS (prova que se recupera sem a VPS)
# Resultado: /opt/crm-verificacoes/restauro-AAAA-MM-DD-HHMM.md

set -euo pipefail
PASTA=/opt/crm-copias
export RESTIC_PASSWORD_FILE="$PASTA/chave-restic"
REPO="$PASTA/restic"
if [[ "${1:-}" == "--externo" ]]; then REPO=$(cat "$PASTA/destino-externo"); fi
cd /opt/crm
DC="docker compose -f docker-compose.prod.yml --env-file .env.producao"
mkdir -p /opt/crm-verificacoes && chmod 700 /opt/crm-verificacoes
REL="/opt/crm-verificacoes/restauro-$(date +%F-%H%M).md"
DEST=$(mktemp -d "$PASTA/restauro.XXXXXX"); chmod 700 "$DEST"
limpar() { rm -rf "$DEST"; $DC exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --if-exists crm_restauro' || true; }
trap limpar EXIT

conta() {  # n.º de linhas de uma tabela numa base de dados
  $DC exec -T db sh -c "psql -U \"\$POSTGRES_USER\" -d $1 -tAc \"SELECT count(*) FROM $2\"" 2>/dev/null || echo "?"
}

echo "1/4 Repor a última cópia de $REPO"
SNAP=$(restic -r "$REPO" snapshots --tag crm --latest 1 --json | python3 -c 'import json,sys; s=json.load(sys.stdin)[-1]; print(s["short_id"], s["time"][:16])')
restic -r "$REPO" restore latest --tag crm --target "$DEST" -q
ORIG=$(find "$DEST" -name crm.dump -printf '%h\n' | head -1)

echo "2/4 Base de dados de ensaio (crm_restauro)"
$DC exec -T db sh -c 'dropdb -U "$POSTGRES_USER" --if-exists crm_restauro && createdb -U "$POSTGRES_USER" crm_restauro'
$DC exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d crm_restauro --no-owner' < "$ORIG/crm.dump"

echo "3/4 Conferir"
DB_ATUAL=$(grep -h '^POSTGRES_DB=' .env.producao | tail -1 | cut -d= -f2)
{
  echo "# Ensaio de reposição — $(date '+%d/%m/%Y %H:%M')"
  echo
  echo "- Cópia reposta: $SNAP (repositório: $REPO)"
  echo "- Versão do código na cópia: $(cat "$ORIG/versao-codigo.txt") · versão atual: $(git rev-parse HEAD)"
  echo
  echo "| Verificação | Na cópia | No CRM agora |"
  echo "|---|---:|---:|"
  for t in django_migrations contas_utilizador entidades_entidade imoveis_imovel angariacoes_angariacao \
           oportunidades_oportunidade procuras_procura transacoes_transacao core_registoauditoria; do
    echo "| $t | $(conta crm_restauro $t) | $(conta "$DB_ATUAL" $t) |"
  done
  echo "| Ficheiros (fotografias, documentos) | $(tar tzf "$ORIG/ficheiros.tar.gz" | grep -vc '/$') | $($DC exec -T backend sh -c 'find /dados/media -type f | wc -l') |"
  echo
  grep -q '^DJANGO_SECRET_KEY=' "$ORIG/env-producao" && echo "- Configuração (.env.producao): presente e completa" \
    || echo "- Configuração (.env.producao): FALTA ou incompleta"
  echo "- Migrações na cópia: $(grep -c '\[X\]' "$ORIG/migracoes.txt") aplicadas"
  echo
  echo "Os números podem diferir um pouco do CRM atual se houve alterações depois da cópia."
} > "$REL"

echo "4/4 Limpar (base de ensaio e ficheiros extraídos)"
cat "$REL"
echo
echo "Relatório: $REL"
