"""F5-02 (Cap. 29, AT-01/AT-15): varrimento de todas as rotas da API.

- Sem sessão, nenhuma rota (fora da lista pública aprovada) devolve dados ou aceita alterações.
- Os erros não mostram detalhes internos (sem «Traceback»).
- As defesas de produção (cookies seguros, HSTS, cabeçalhos) estão ligadas quando DEBUG é falso.
"""

import re

import pytest
from django.urls import URLResolver, get_resolver
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

# Rotas públicas aprovadas (entrar, recuperar a palavra-passe, saúde, avisos do Brevo e relatório com código).
PUBLICAS = {
    "api/saude/", "api/auth/csrf/", "api/auth/entrar/", "api/auth/mfa/verificar/", "api/auth/recuperar/",
    "api/auth/recuperar/confirmar/", "api/comunicacao/brevo/avisos/",
    # D-72: relatório para os proprietários por ligação com código aleatório (código inválido → 404).
    "api/publico/relatorio/1/", "api/publico/relatorio/1/fotografia/",
}  # fmt: skip


def _rotas(padroes, prefixo=""):
    for p in padroes:
        if isinstance(p, URLResolver):
            yield from _rotas(p.url_patterns, prefixo + str(p.pattern))
        else:
            yield prefixo + str(p.pattern)


def rotas_api() -> list[str]:
    saida = set()
    for r in _rotas(get_resolver().url_patterns):
        if "format" in r:
            continue
        r = r.lstrip("^").rstrip("$")
        r = re.sub(r"\(\?P<[^>]+>[^)]+\)", "1", r)  # parâmetros de expressão regular (routers do DRF)
        r = re.sub(r"<[^>]+>", "1", r)  # parâmetros de caminho
        r = r.replace("\\.", ".").replace("/?", "/")
        if r.startswith("api/"):
            saida.add(r)
    return sorted(saida)


def test_ha_rotas_para_verificar():
    rotas = rotas_api()
    assert len(rotas) > 200 and PUBLICAS <= set(rotas)


@pytest.mark.parametrize("metodo", ["get", "post", "patch", "delete"])
def test_sem_sessao_nenhuma_rota_responde_com_dados(metodo):
    c = APIClient()
    falhas = []
    for rota in rotas_api():
        if rota in PUBLICAS:
            continue
        r = getattr(c, metodo)("/" + rota, {}, format="json") if metodo != "get" else c.get("/" + rota)
        if r.status_code not in (401, 403, 404, 405):
            falhas.append(f"{metodo.upper()} /{rota} → {r.status_code}")
        if b"Traceback" in r.content:
            falhas.append(f"{metodo.upper()} /{rota} mostra detalhes internos")
    assert not falhas, "\n".join(falhas)


def test_defesas_de_producao():
    import config.settings as cfg

    assert cfg.SESSION_COOKIE_HTTPONLY and cfg.SESSION_COOKIE_SAMESITE == "Lax"
    assert cfg.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] == ["rest_framework.permissions.IsAuthenticated"]
    assert cfg.DATABASES["default"]["ATOMIC_REQUESTS"] is True
    src = open(cfg.__file__, encoding="utf-8").read()
    for defesa in ("SESSION_COOKIE_SECURE = True", "CSRF_COOKIE_SECURE = True", "SECURE_CONTENT_TYPE_NOSNIFF = True",
                   'X_FRAME_OPTIONS = "DENY"', "SECURE_HSTS_SECONDS"):  # fmt: skip
        assert defesa in src, defesa
