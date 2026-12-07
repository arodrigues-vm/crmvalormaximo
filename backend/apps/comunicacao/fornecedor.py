"""Ligação ao fornecedor de email.

Sem chave do Brevo (ou com BREVO_MODO diferente de «real») o CRM funciona em **modo de ensaio**: o simulador
responde como o Brevo mas **nunca envia nada**. A chave fica só no ficheiro de configuração do servidor
(.env.producao), nunca no código nem na base de dados.
"""

import base64
import json
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass

from django.conf import settings

API = "https://api.brevo.com/v3"
TEMPO_LIMITE = 20


@dataclass
class Resposta:
    sucesso: bool
    id_mensagem: str = ""
    erro: str = ""
    # O erro pode passar a tentar outra vez (rede, limite momentâneo do fornecedor)?
    temporario: bool = False


class ErroFornecedor(Exception):
    pass


def modo() -> str:
    return "brevo" if settings.BREVO_API_KEY and settings.BREVO_MODO == "real" else "simulacao"


def fornecedor():
    return Brevo(settings.BREVO_API_KEY) if modo() == "brevo" else Simulador()


class Simulador:
    """Responde como o Brevo sem enviar. Endereços terminados em «.invalid» falham (para ensaiar erros)."""

    modo = "simulacao"
    enviados: list = []  # só para os testes verem o que «seria» enviado

    def enviar(self, *, remetente, para_email, para_nome, assunto, texto, html, etiqueta, anexos=()) -> Resposta:
        if para_email.endswith(".invalid"):
            return Resposta(False, erro="Endereço rejeitado (simulação).")
        Simulador.enviados.append({"de": remetente.email, "para": para_email, "assunto": assunto, "texto": texto,
                                   "anexos": [n for n, _ in anexos]})  # fmt: skip
        return Resposta(True, id_mensagem=f"<sim-{uuid.uuid4().hex}@crm.local>")

    def remetentes(self) -> dict:
        raise ErroFornecedor("Modo de ensaio: sem ligação ao Brevo, os remetentes não podem ser confirmados.")

    def dominios(self) -> list:
        raise ErroFornecedor("Modo de ensaio: sem ligação ao Brevo.")

    def creditos(self) -> int | None:
        return None


class Brevo:
    modo = "brevo"

    def __init__(self, chave):
        self.chave = chave

    def _pedido(self, metodo, caminho, corpo=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(
            API + caminho, data=dados, method=metodo,
            headers={"api-key": self.chave, "accept": "application/json", "content-type": "application/json"},
        )  # fmt: skip
        with urllib.request.urlopen(req, timeout=TEMPO_LIMITE) as r:  # noqa: S310 — endereço fixo https
            texto = r.read().decode() or "{}"
            return json.loads(texto)

    def enviar(self, *, remetente, para_email, para_nome, assunto, texto, html, etiqueta, anexos=()) -> Resposta:
        corpo = {
            "sender": {"name": remetente.nome, "email": remetente.email},
            "to": [{"email": para_email, "name": para_nome}],
            "subject": assunto, "textContent": texto, "htmlContent": html, "tags": [etiqueta],
        }  # fmt: skip
        if anexos:  # [(nome, bytes)] — o Brevo recebe o conteúdo em base64
            corpo["attachment"] = [{"name": n, "content": base64.b64encode(c).decode()} for n, c in anexos]
        if remetente.responder_para:
            corpo["replyTo"] = {"email": remetente.responder_para}
        try:
            r = self._pedido("POST", "/smtp/email", corpo)
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode(errors="replace")[:500]
            return Resposta(False, erro=f"Brevo recusou ({e.code}): {detalhe}", temporario=e.code in (429, 500, 502,
                            503, 504))  # fmt: skip
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return Resposta(False, erro=f"Sem resposta do Brevo: {e}", temporario=True)
        return Resposta(True, id_mensagem=str(r.get("messageId", "")))

    def _ler(self, caminho):
        try:
            return self._pedido("GET", caminho)
        except urllib.error.HTTPError as e:
            raise ErroFornecedor(f"O Brevo respondeu com erro {e.code}.") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ErroFornecedor(f"Sem ligação ao Brevo: {e}") from e

    def remetentes(self) -> dict:
        """{email: ativo} dos remetentes registados no Brevo."""
        return {s["email"].lower(): bool(s.get("active")) for s in self._ler("/senders").get("senders", [])}

    def dominios(self) -> list:
        return [
            {"dominio": d.get("domain_name", ""), "autenticado": bool(d.get("authenticated")),
             "verificado": bool(d.get("verified"))}
            for d in self._ler("/senders/domains").get("domains", [])
        ]  # fmt: skip

    def creditos(self) -> int | None:
        """Envios que o plano do Brevo ainda permite (None = desconhecido)."""
        try:
            conta = self._ler("/account")
        except ErroFornecedor:
            return None
        valores = [p.get("credits") for p in conta.get("plan", []) if p.get("creditsType") == "sendLimit"]
        valores = [int(v) for v in valores if isinstance(v, int | float)]
        return min(valores) if valores else None
