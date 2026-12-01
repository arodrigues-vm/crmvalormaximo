#!/usr/bin/env bash
# F5-04 — Prepara as cópias automáticas (corre-se uma vez, com aprovação do proprietário).
#
#   sudo bash infra/instalar-copias.sh                       # cópia local cifrada, todos os dias às 03:17
#   sudo bash infra/instalar-copias.sh --externo rclone:onedrive:crm-copias   # junta a cópia fora da VPS
#
# O que faz: instala restic e rclone; cria a CHAVE das cópias (/opt/crm-copias/chave-restic); cria o repositório
# cifrado; agenda a cópia diária (systemd). Não mexe no CRM, no nginx nem nos outros sites.
# IMPORTANTE: guarde uma cópia da chave FORA da VPS (ex.: gestor de palavras-passe). Sem ela, as cópias não abrem.

set -euo pipefail
PASTA=/opt/crm-copias
EXTERNO=""
if [[ "${1:-}" == "--externo" ]]; then EXTERNO="${2:?Indique o destino, ex.: rclone:onedrive:crm-copias}"; fi

echo "1/4 Programas (restic, rclone)"
apt-get install -y -qq restic curl unzip >/dev/null
# O rclone do Ubuntu é antigo (v1.60) e não entende a autorização do OneDrive feita com o rclone atual no Windows:
# instala-se a versão oficial (rclone.org), igual à do computador.
if ! rclone version 2>/dev/null | head -1 | grep -qE 'v1\.(6[8-9]|[7-9][0-9])'; then
  apt-get remove -y -qq rclone >/dev/null 2>&1 || true
  curl -fsSL https://rclone.org/install.sh | bash >/dev/null 2>&1 || true
fi
echo "    $(rclone version | head -1)"
mkdir -p "$PASTA" && chmod 700 "$PASTA"
export RESTIC_PASSWORD_FILE="$PASTA/chave-restic"

echo "2/4 Chave das cópias"
if [[ ! -f "$RESTIC_PASSWORD_FILE" ]]; then
  openssl rand -base64 33 > "$RESTIC_PASSWORD_FILE"
  chmod 600 "$RESTIC_PASSWORD_FILE"
  echo "    Chave criada. GUARDE-A FORA DA VPS (mostre-a com: sudo cat $RESTIC_PASSWORD_FILE)"
else
  echo "    Chave já existia (não foi alterada)."
fi

echo "3/4 Repositórios cifrados"
restic -r "$PASTA/restic" cat config >/dev/null 2>&1 || restic -r "$PASTA/restic" init -q
if [[ -n "$EXTERNO" ]]; then
  restic -r "$EXTERNO" cat config >/dev/null 2>&1 || restic -r "$EXTERNO" init -q
  echo "$EXTERNO" > "$PASTA/destino-externo"; chmod 600 "$PASTA/destino-externo"
  echo "    Cópia externa: $EXTERNO"
fi

echo "4/4 Agendamento diário (03:17)"
cat > /etc/systemd/system/crm-copia.service <<'UNIT'
[Unit]
Description=CRM Valor Maximo - copia de seguranca diaria
After=docker.service
[Service]
Type=oneshot
ExecStart=/bin/bash /opt/crm/infra/copia-seguranca.sh
UNIT
cat > /etc/systemd/system/crm-copia.timer <<'UNIT'
[Unit]
Description=CRM Valor Maximo - copia diaria as 03:17
[Timer]
OnCalendar=*-*-* 03:17:00
Persistent=true
RandomizedDelaySec=300
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now crm-copia.timer >/dev/null
echo "Pronto. Próxima cópia: $(systemctl list-timers crm-copia.timer --no-legend | awk '{print $1, $2, $3}')"
echo "Para fazer já uma cópia de ensaio:  sudo bash /opt/crm/infra/copia-seguranca.sh"
