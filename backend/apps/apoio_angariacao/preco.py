"""Ferramentas de preço (Fase D, especificação 5.6). Só indicações: nunca alteram o preço.

- Alvo de ajuste de preço: visitas *Realizadas* e propostas do imóvel desde o início do CMI. Com propostas não se
  sugere ajuste (o mercado está a responder). Antes dos dias mínimos, «ainda é cedo». Sem visitas, poucas ou muitas
  (limiar configurável) → faixa de percentagem configurável (valores iniciais das gravações).
- Tempo até ao valor pedido: meses = ln(pedido / mercado) / ln(1 + taxa) × 12, com `Decimal`. Pedido ≤ mercado → 0.
  A taxa vem do parâmetro ou do consultor (nunca há valor inventado).
"""

from decimal import Decimal, InvalidOperation

from django.utils import timezone

from apps.configuracao.models import parametro
from apps.configuracao.views import faixa_pct


def _pct(v: Decimal) -> str:
    return f"{v.normalize():f}".replace(".", ",")


def alvo_ajuste(cmi, hoje=None) -> dict:
    from apps.propostas.models import Proposta
    from apps.visitas.models import Visita

    hoje = hoje or timezone.localdate()
    if cmi.data_inicio is None:
        return {"faixa": "sem_inicio", "texto": "O CMI não tem data de início: não é possível calcular."}
    visitas = Visita.objects.ativos().filter(imovel_id=cmi.imovel_id, estado__categoria="realizada",
                                            data__gte=cmi.data_inicio).count()  # fmt: skip
    propostas = Proposta.objects.ativos().filter(imovel_id=cmi.imovel_id, criado_em__date__gte=cmi.data_inicio).count()
    dias = (hoje - cmi.data_inicio).days
    base = {"visitas": visitas, "propostas": propostas, "dias": dias, "pct_min": None, "pct_max": None}
    if propostas:
        return {**base, "faixa": "com_propostas",
                "texto": "Já há propostas: analise-as antes de pensar em ajustar o preço."}  # fmt: skip
    if dias < int(parametro("preco_alvo_dias_minimos")):
        return {**base, "faixa": "cedo", "texto": "Ainda é cedo para avaliar a resposta do mercado."}
    muitas = int(parametro("preco_alvo_visitas_muitas"))
    if visitas == 0:
        faixa, chave, nome = "nenhuma", "preco_alvo_pct_nenhuma", "Sem visitas"
    elif visitas >= muitas:
        faixa, chave, nome = "muitas", "preco_alvo_pct_muitas", "Com muitas visitas e nenhuma proposta"
    else:
        faixa, chave, nome = "poucas", "preco_alvo_pct_poucas", "Com poucas visitas e nenhuma proposta"
    a, b = faixa_pct(parametro(chave))
    pct = f"{_pct(a)} %" if a == b else f"{_pct(a)} a {_pct(b)} %"
    preco = cmi.imovel.preco
    valores = None
    if preco is not None:
        valores = [str((preco * (1 - x / 100)).quantize(Decimal("1"))) for x in (b, a)]
    return {**base, "faixa": faixa, "pct_min": str(a), "pct_max": str(b), "preco_alvo": valores,
            "preco": None if preco is None else str(preco),
            "texto": f"{nome}, as formações sugerem um ajuste de cerca de {pct}. É só uma indicação."}  # fmt: skip


def taxa_de(texto) -> Decimal | None:
    if texto is None or str(texto).strip() == "":
        return None
    try:
        return Decimal(str(texto).replace(",", ".").replace("%", "").strip())
    except InvalidOperation:
        return None


def tempo_ate_pedido(mercado: Decimal | None, pedido: Decimal | None, taxa_pct: Decimal | None) -> dict:
    if mercado is None or mercado <= 0:
        return {"meses": None, "texto": "Falta o valor de mercado (valor ACM do CMI)."}
    if pedido is None:
        return {"meses": None, "texto": "Falta o preço pedido (preço do imóvel)."}
    if pedido <= mercado:
        return {"meses": "0", "texto": "O preço pedido não está acima do valor de mercado."}
    if taxa_pct is None or taxa_pct <= 0 or taxa_pct > 100:
        return {"meses": None, "texto": "Indique a valorização anual do mercado (%) e a fonte."}
    meses = ((pedido / mercado).ln() / (1 + taxa_pct / 100).ln() * 12).quantize(Decimal("0.1"))
    anos = (meses / 12).quantize(Decimal("0.1"))
    return {"meses": str(meses),
            "texto": f"Com uma valorização de {_pct(taxa_pct)} % ao ano, o mercado chegaria ao preço pedido em cerca "
                     f"de {_pct(meses)} meses ({_pct(anos)} anos)."}  # fmt: skip
