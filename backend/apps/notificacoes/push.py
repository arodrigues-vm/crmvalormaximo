"""Web Push (notificações no telemóvel/computador, mesmo com o CRM fechado). Cada pessoa autoriza no aparelho."""

import json

from django.conf import settings
from django.db import transaction


class SemMeio(Exception):
    pass


def chaves() -> tuple[str, str]:
    """(privada em PEM, pública em base64url). Do .env (CRM_VAPID_PRIVADA/CRM_VAPID_PUBLICA) ou geradas uma vez e
    guardadas na base de dados."""
    from cryptography.hazmat.primitives import serialization
    from py_vapid import Vapid02, b64urlencode

    from .models import ChavesPush

    if settings.CRM_VAPID_PRIVADA and settings.CRM_VAPID_PUBLICA:
        return settings.CRM_VAPID_PRIVADA, settings.CRM_VAPID_PUBLICA
    with transaction.atomic():
        c = ChavesPush.objects.select_for_update().order_by("pk").first()
        if c is None:
            v = Vapid02()
            v.generate_keys()
            pub = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
            c = ChavesPush.objects.create(privada=v.private_pem().decode(), publica=b64urlencode(pub))
    return c.privada, c.publica


def enviar(sub, titulo, texto, caminho) -> None:
    """Pede ao serviço de push do aparelho para mostrar a notificação. Levanta exceção se falhar; uma subscrição
    que já não existe (404/410) fica desativada."""
    from py_vapid import Vapid02
    from pywebpush import WebPushException, webpush

    privada, _ = chaves()
    dados = json.dumps({"titulo": titulo, "texto": texto, "caminho": caminho})
    try:
        webpush(
            subscription_info={"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            data=dados, vapid_private_key=Vapid02.from_pem(privada.encode()),
            vapid_claims={"sub": f"mailto:{settings.CRM_VAPID_CONTACTO}"}, timeout=15, ttl=24 * 3600,
        )  # fmt: skip
    except WebPushException as e:
        codigo = getattr(e.response, "status_code", None)
        sub.ultima_falha = str(e)[:300]
        if codigo in (404, 410):
            sub.ativa = False
        sub.save(update_fields=["ultima_falha", "ativa"])
        raise
