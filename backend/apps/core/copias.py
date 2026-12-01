"""F5-04: registo das cópias de segurança automáticas (feitas fora do CRM, pelo guião `infra/copia-seguranca.sh`).

Cada cópia fica na auditoria («copia.concluida» / «copia.falhou»). Se uma falhar, os Administradores recebem um aviso
(sino, email e telemóvel, conforme as preferências). O Dashboard alerta quando passam 2 dias sem cópia — só depois
de a primeira cópia automática ter sido registada (antes disso não há nada configurado para vigiar).
"""

from django.utils import timezone


def registar_copia(sucesso: bool, texto: str = "") -> int:
    """Regista o resultado na auditoria e, se falhou, avisa os Administradores ativos. Devolve n.º de avisos."""
    from apps.contas.models import Perfil, Utilizador
    from apps.core.auditoria import registar
    from apps.notificacoes.servicos import notificar

    registar("copia.concluida" if sucesso else "copia.falhou", modulo="configuracoes", descricao=texto[:500])
    if sucesso:
        return 0
    agora = timezone.localtime()
    n = 0
    for u in Utilizador.objects.filter(perfil=Perfil.ADMINISTRADOR, is_active=True):
        if notificar(u, "copia_seguranca", f"copia-{agora:%Y%m%d%H%M}", "A cópia de segurança falhou",
                     texto[:500] or "Veja o registo da cópia na VPS (/opt/crm-copias/registo.log).",
                     "/configuracoes"):  # fmt: skip
            n += 1
    return n


def dias_sem_copia(hoje=None) -> int | None:
    """Dias desde a última cópia concluída; None se nunca houve cópia automática registada."""
    from apps.core.models import RegistoAuditoria

    ultima = RegistoAuditoria.objects.filter(acao="copia.concluida").order_by("-momento").first()
    if ultima is None:
        return None
    hoje = hoje or timezone.localdate()
    return (hoje - timezone.localtime(ultima.momento).date()).days
