#!/usr/bin/env bash
# F5-03 — Verificação da VPS (SÓ LEITURA: não muda nada no servidor).
#
# Uso (na VPS, na pasta /opt/crm):   sudo bash infra/verificar-vps.sh [crm.valormaximo.pt]
# Mostra o estado e grava uma cópia em /opt/crm-verificacoes/verificacao-AAAA-MM-DD-HHMM.txt
#
# Cada linha começa por:  OK  (está bem) · ATENÇÃO (convém tratar) · INFO (só informação).
# As recomendações nunca são aplicadas por este guião: cada mudança é proposta à parte e só se faz com aprovação.

set -u
DOMINIO="${1:-crm.valormaximo.pt}"
PASTA_REL=/opt/crm-verificacoes
mkdir -p "$PASTA_REL" 2>/dev/null && chmod 700 "$PASTA_REL" 2>/dev/null
REL="$PASTA_REL/verificacao-$(date +%F-%H%M).txt"
exec > >(tee "$REL") 2>&1

ok()   { echo "OK       $*"; }
aviso(){ echo "ATENÇÃO  $*"; }
info() { echo "INFO     $*"; }
titulo(){ echo; echo "== $* =="; }

echo "Verificação da VPS — $(date '+%d/%m/%Y %H:%M') — $(hostname)"

titulo "Sistema"
. /etc/os-release 2>/dev/null && info "Sistema: ${PRETTY_NAME:-?}"
[[ "${VERSION_ID:-}" == "24.04" ]] && ok "Ubuntu 24.04 LTS" || aviso "Esperava Ubuntu 24.04 LTS"
info "Processadores: $(nproc)"
MEM=$(free -m | awk '/^Mem:/{print $2}'); USADA=$(free -m | awk '/^Mem:/{print $3}'); DISP=$(free -m | awk '/^Mem:/{print $7}')
info "Memória: ${MEM} MB no total · ${USADA} MB usados · ${DISP} MB disponíveis"
SWAP=$(free -m | awk '/^Swap:/{print $2}'); SWAPU=$(free -m | awk '/^Swap:/{print $3}')
[[ "${SWAP:-0}" -gt 0 ]] && ok "Swap: ${SWAP} MB (${SWAPU} MB em uso)" || aviso "Sem swap (com 2 GB de memória convém ter)"
[[ "${SWAPU:-0}" -gt 500 ]] && aviso "Swap muito usado (${SWAPU} MB): sinal de memória curta"
info "Carga (1/5/15 min): $(cut -d' ' -f1-3 /proc/loadavg) · ligado há $(uptime -p 2>/dev/null)"
USO_DISCO=$(df -P / | awk 'NR==2{gsub("%","",$5); print $5}')
info "Disco /: $(df -h / | awk 'NR==2{print $3" usados de "$2" ("$5")"}')"
[[ "${USO_DISCO:-0}" -lt 80 ]] && ok "Espaço em disco suficiente" || aviso "Disco acima de 80%"
[[ -f /var/run/reboot-required ]] && aviso "O sistema pede reinício (atualizações)" || ok "Não há reinício pendente"
N_ATUAL=$(apt list --upgradable 2>/dev/null | grep -c upgradable)
[[ "$N_ATUAL" -eq 0 ]] && ok "Sem atualizações pendentes" || aviso "$N_ATUAL atualização(ões) por instalar"
systemctl is-active --quiet unattended-upgrades 2>/dev/null && ok "Atualizações de segurança automáticas ligadas" \
  || aviso "Atualizações de segurança automáticas desligadas (unattended-upgrades)"
timedatectl show -p NTPSynchronized --value 2>/dev/null | grep -q yes && ok "Relógio sincronizado" || aviso "Relógio não sincronizado"
info "Fuso horário: $(timedatectl show -p Timezone --value 2>/dev/null)"

titulo "Acesso e firewall"
if command -v ufw >/dev/null; then
  ufw status | grep -q "Status: active" && ok "Firewall (ufw) ligada" || aviso "Firewall (ufw) desligada"
  info "Portas abertas na firewall: $(ufw status | awk '/ALLOW|LIMIT/{print $1 ($2=="LIMIT"?" (limitada)":"")}' | grep -v '(v6)' | sort -u | tr '\n' ' ')"
else
  aviso "ufw não instalado"
fi
SSHD=$(sshd -T 2>/dev/null)
echo "$SSHD" | grep -q "^permitrootlogin no" && ok "SSH: entrada direta como root desligada" \
  || aviso "SSH: entrada como root permitida ($(echo "$SSHD" | awk '/^permitrootlogin/{print $2}'))"
echo "$SSHD" | grep -q "^passwordauthentication no" && ok "SSH: só com chave (sem palavra-passe)" \
  || aviso "SSH aceita palavra-passe: preferir só chave"
info "SSH na porta $(echo "$SSHD" | awk '/^port /{print $2}')"
if systemctl is-active --quiet fail2ban 2>/dev/null; then
  ok "fail2ban ativo (bloqueia tentativas repetidas)"
elif ufw status 2>/dev/null | grep -E '^(22/tcp|OpenSSH) ' | grep -q LIMIT \
     && ! ufw status 2>/dev/null | grep -E '^(22/tcp|OpenSSH) ' | grep -q ALLOW; then
  ok "SSH limitado na firewall (ufw limit: bloqueia tentativas repetidas)"
else
  aviso "Tentativas repetidas no SSH não são travadas (fail2ban ou ufw limit)"
fi
info "Portas à escuta (fora de 127.0.0.1):"
ss -tlnH 2>/dev/null | awk '{print $4}' | grep -v '^127\.\|^\[::1\]' | sort -u | sed 's/^/           /'

titulo "CRM (Docker)"
cd /opt/crm 2>/dev/null || aviso "Pasta /opt/crm não encontrada"
if command -v docker >/dev/null; then
  DC="docker compose -f docker-compose.prod.yml --env-file .env.producao"
  $DC ps --format '{{.Service}}: {{.State}} ({{.Status}})' 2>/dev/null | sed 's/^/INFO     /'
  for s in db backend web operacional; do
    $DC ps --status running --services 2>/dev/null | grep -qx "$s" && ok "Serviço $s a correr" || aviso "Serviço $s não está a correr"
  done
  info "Memória por contentor:"
  docker stats --no-stream --format '           {{.Name}}: {{.MemUsage}} ({{.CPUPerc}} CPU)' 2>/dev/null
  AMB=$(grep -h '^CRM_AMBIENTE=' .env.producao 2>/dev/null | cut -d= -f2)
  info "Ambiente do CRM: ${AMB:-?}"
  [[ -f .env.producao ]] && { [[ "$(stat -c %a .env.producao)" == "600" ]] && ok ".env.producao só legível pelo dono" \
    || aviso ".env.producao com permissões $(stat -c %a .env.producao) (recomendado 600)"; }
  info "Versão do código: $(git -C /opt/crm log -1 --format='%h %cd' --date=short 2>/dev/null)"
else
  aviso "Docker não encontrado"
fi

titulo "HTTPS e site"
SAUDE=$(curl -s -m 10 "https://$DOMINIO/api/saude/")
echo "$SAUDE" | grep -q '"estado": *"ok"' && ok "https://$DOMINIO/api/saude/ responde ok" || aviso "Saúde: ${SAUDE:-sem resposta}"
FIM=$(echo | openssl s_client -servername "$DOMINIO" -connect "$DOMINIO:443" 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)
if [[ -n "$FIM" ]]; then
  DIAS=$(( ( $(date -d "$FIM" +%s) - $(date +%s) ) / 86400 ))
  [[ "$DIAS" -gt 20 ]] && ok "Certificado válido por mais $DIAS dias" || aviso "Certificado expira em $DIAS dias"
else
  aviso "Não foi possível ler o certificado de $DOMINIO"
fi
CAB=$(curl -sI -m 10 "https://$DOMINIO/")
echo "$CAB" | grep -qi "^strict-transport-security" && ok "HSTS ativo" || aviso "Sem HSTS (Strict-Transport-Security)"
echo "$CAB" | grep -qi "^x-content-type-options: nosniff" && ok "nosniff ativo" || info "Sem X-Content-Type-Options na página inicial"
CODIGO=$(curl -s -o /dev/null -w '%{http_code}' -m 10 "http://$DOMINIO/")
[[ "$CODIGO" =~ ^30[178]$ ]] && ok "HTTP redireciona para HTTPS" || aviso "HTTP respondeu $CODIGO (esperado redirecionamento)"
command -v nginx >/dev/null && { nginx -t >/dev/null 2>&1 && ok "Configuração do nginx válida" || aviso "nginx -t com erros"; }

titulo "Cópias de segurança"
if [[ -d /opt/crm-copias ]]; then
  if [[ -f /opt/crm-copias/chave-restic ]] && command -v restic >/dev/null; then
    ULT=$(RESTIC_PASSWORD_FILE=/opt/crm-copias/chave-restic restic -r /opt/crm-copias/restic snapshots --latest 1 \
          --compact 2>/dev/null | awk '/^[0-9a-f]{8} /{print $2" "$3}' | tail -1)
    NCOP=$(RESTIC_PASSWORD_FILE=/opt/crm-copias/chave-restic restic -r /opt/crm-copias/restic snapshots --json \
           2>/dev/null | grep -o '"short_id"' | wc -l)
    info "Cópias cifradas guardadas: ${NCOP:-0} · última: ${ULT:-nenhuma}"
    [[ -f /opt/crm-copias/destino-externo ]] && ok "Cópia fora da VPS: $(cat /opt/crm-copias/destino-externo)" \
      || aviso "Ainda sem cópia fora da VPS (OneDrive)"
  else
    info "Última cópia manual em /opt/crm-copias: $(ls -t /opt/crm-copias 2>/dev/null | head -1)"
  fi
  [[ -n "$(find /opt/crm-copias -maxdepth 2 -mtime -2 -type f 2>/dev/null | head -1)" ]] && ok "Há uma cópia com menos de 2 dias" \
    || aviso "Nenhuma cópia nos últimos 2 dias"
else
  aviso "Sem pasta de cópias (/opt/crm-copias)"
fi
systemctl list-timers 2>/dev/null | grep -q crm-copia && ok "Cópia automática diária agendada" || aviso "Cópia automática ainda não agendada (F5-04)"

titulo "Resumo"
echo "Relatório gravado em $REL"
echo "Linhas «ATENÇÃO» acima: $(grep -c '^ATENÇÃO' "$REL" 2>/dev/null || true)"
