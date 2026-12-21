"""F5-06 — Percurso integral do piloto, de ponta a ponta e só pela API (como o ecrã), com dados fictícios:

Entidade → Imóvel → Oportunidade → Contactar → Reunião → CMI → Plano de Marketing → Procura → Correspondências →
Visita → Proposta → Transação (CPCV, escritura) → Pós-Venda → Comissão → Fatura do consultor → Recebimento →
Estatísticas.

Cada passo usa as mesmas regras do ecrã (permissões, validações, confirmações expressas). Se algum passo do
percurso deixar de funcionar, este teste falha.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil

pytestmark = pytest.mark.django_db
HOJE = timezone.localdate()


def v(lista, nome=None, categoria=None):
    qs = ValorLista.objects.filter(lista__chave=lista)
    return (qs.get(nome=nome) if nome else qs.filter(categoria=categoria).first()).pk


def ok(r, codigo=(200, 201)):
    assert r.status_code in ((codigo,) if isinstance(codigo, int) else codigo), (r.status_code, r.content[:800])
    return r.json()


def test_percurso_integral(api, criar_utilizador, equipa_norte):
    from apps.agentes.models import Agencia, Agente

    admin = criar_utilizador(Perfil.ADMINISTRADOR)
    ana = criar_utilizador(Perfil.CONSULTOR, equipa_norte, nome="Ana Consultora", comissao_modo="percentagem",
                           comissao_pct_angariacao=Decimal(50), comissao_pct_venda=Decimal(50))  # fmt: skip
    nossa = Agencia.objects.create(nome="Agência Ensaio", tipo_id=v("tipos_agencia", "Própria"), responsavel=admin)
    agente = Agente.objects.create(nome="Ana Consultora", agencia=nossa, utilizador=ana, responsavel=ana)
    api.force_authenticate(ana)

    # 1. Entidades (proprietária e comprador)
    dona = ok(api.post(reverse("entidade-list"), {"nome": "Rita", "apelido": "Proprietária Ficticia",
              "email": "rita.piloto@exemplo.pt", "telefones": [{"numero": "912000001", "principal": True}]},
              format="json"))  # fmt: skip
    comprador = ok(api.post(reverse("entidade-list"), {"nome": "Bruno", "apelido": "Comprador Ficticio",
                   "email": "bruno.piloto@exemplo.pt"}, format="json"))  # fmt: skip

    # 2. Imóvel com a proprietária
    imovel = ok(api.post(reverse("imovel-list"), {
        "operacao": v("operacoes", "Venda"), "tipologia": v("tipologias", "T3"), "preco": "250000",
        "localidade": "Vila Ensaio", "estado_comercializacao": v("estados_comercializacao", "Disponível"),
        "proprietarios": [{"entidade": dona["id"], "quota": "100"}],
    }, format="json"))  # fmt: skip

    # 3. Oportunidade de angariação → Contactar (reunião marcada) → Reunião de angariação
    op = ok(api.post(reverse("oportunidade-list"), {"entidade": dona["id"], "imovel": imovel["id"],
            "estado": v("estados_oportunidade", "Contacto")}, format="json"))  # fmt: skip
    ok(api.post(reverse("contacto-angariacao-list"), {
        "oportunidade": op["id"], "canal": v("tipos_interacao", "Chamada telefónica"),
        "resultado": v("resultados_contacto", categoria="reuniao_marcada"),
        "reuniao_em": (timezone.now() + timedelta(days=2)).isoformat(),
    }, format="json"))  # fmt: skip
    reuniao = ok(api.post(reverse("reuniao-angariacao-list"), {"oportunidade": op["id"],
                 "data": (timezone.now() + timedelta(days=2)).isoformat()}, format="json"))  # fmt: skip
    assert reuniao["tarefa_confirmacao"]  # lembrete «Confirmar reunião» (Fase F)

    # 4. CMI a partir do imóvel, ligado à reunião
    cmi = ok(api.post(reverse("angariacao-list"), {
        "imovel": imovel["id"], "regime": v("regimes_cmi", "Exclusivo"), "operacao": v("operacoes", "Venda"),
        "data_inicio": str(HOJE - timedelta(days=10)), "prazo_meses": 6,
        "modalidade_remuneracao": "percentagem", "valor_remuneracao": "5", "taxa_iva": "23",
    }, format="json"))  # fmt: skip
    ok(api.patch(reverse("reuniao-angariacao-detail", args=[reuniao["id"]]), {
        "data": (timezone.now() - timedelta(hours=1)).isoformat(),  # a reunião já aconteceu
        "resultado": v("resultados_reuniao", categoria="acordo_exclusivo"), "angariacao": cmi["id"],
        "versao": reuniao["versao"]}, format="json"))  # fmt: skip

    # 5. Plano de Marketing do CMI (prévia e criação expressa)
    ok(api.get(reverse("plano-marketing-previa"), {"angariacao": cmi["id"]}))
    ok(api.post(reverse("plano-marketing-list"), {"angariacao": cmi["id"]}, format="json"))

    # 6. Procura do comprador → o imóvel aparece nas correspondências
    procura = ok(api.post(reverse("procura-list"), {"entidade": comprador["id"], "orcamento_max": "260000",
                 "tipologias": [v("tipologias", "T3")]}, format="json"))  # fmt: skip
    corr = ok(api.get(reverse("procura-correspondencias", args=[procura["id"]])))
    assert imovel["id"] in [c["imovel"]["id"] for c in corr["resultados"]]

    # 7. Visita realizada
    visita = ok(api.post(reverse("visita-list"), {
        "entidade": comprador["id"], "imovel": imovel["id"], "data": str(HOJE), "hora_entrada": "00:00",
        "agente_comprador": agente.pk, "agente_imovel": agente.pk, "estado": v("estados_visita", "Realizada"),
    }, format="json"))  # fmt: skip

    # 8. Proposta a partir da visita (prévia sem gravar), contraproposta e aceitação
    previa = ok(api.get(reverse("proposta-previa"), {"visita": visita["id"]}))
    proposta = ok(api.post(reverse("proposta-list"), {
        "visita": visita["id"], "imovel": imovel["id"], "entidade": comprador["id"],
        "agente_comprador": agente.pk, "agente_imovel": agente.pk, "participantes": previa["participantes"],
        "ronda_inicial": {"autor": "comprador", "valor": "235000", "sinal_valor": "10",
                          "sinal_unidade": "percentagem", "data_cpcv": str(HOJE),
                          "data_escritura": str(HOJE + timedelta(days=60))},
    }, format="json"))  # fmt: skip
    ok(api.post(reverse("proposta-rondas", args=[proposta["id"]]), {"autor": "proprietario", "valor": "240000"},
                format="json"))  # fmt: skip
    p = ok(api.get(reverse("proposta-detail", args=[proposta["id"]])))
    ok(api.patch(reverse("proposta-detail", args=[proposta["id"]]), {"estado": v("estados_proposta", "Aceite"),
                 "versao": p["versao"]}, format="json"))  # fmt: skip

    # 9. Transação (geração expressa com CMI) → CPCV → Concluída (escritura) com efeitos confirmados
    ok(api.get(reverse("transacao-previa"), {"proposta": proposta["id"]}))
    t = ok(api.post(reverse("transacao-list"), {"proposta": proposta["id"], "angariacao": cmi["id"],
           "valor": "240000"}, format="json"))  # fmt: skip
    mudar = reverse("transacao-mudar-estado", args=[t["id"]])
    ok(api.post(mudar, {"estado": v("estados_transacao", "CPCV assinado"), "data_cpcv": str(HOJE)}, format="json"))
    efeitos = ok(api.get(reverse("transacao-efeitos", args=[t["id"]]),
                         {"estado": v("estados_transacao", "Concluída")}))  # fmt: skip
    ok(api.post(mudar, {"estado": v("estados_transacao", "Concluída"), "data_escritura": str(HOJE),
                        "efeitos": [e["chave"] for e in efeitos]}, format="json"))  # fmt: skip

    # 10. Pós-Venda: tarefas criadas a partir da escritura (modelos D-50)
    tarefas = ok(api.get(reverse("tarefa-list"), {"vista": "todas"}))
    tarefas = tarefas["results"] if isinstance(tarefas, dict) else tarefas
    assert any(x.get("transacao") == t["id"] for x in tarefas), "sem tarefas de pós-venda"

    # 11. Comissão (apurada pelo Administrador), prestações, fatura do consultor e recebimento
    api.force_authenticate(admin)
    com = ok(api.post(reverse("comissao-list"), {"transacao": t["id"]}, format="json"))
    assert Decimal(com["valor_calculado"]) == Decimal("12000.00")  # 240 000 € × 5 %
    prest = ok(api.get(reverse("comissao-proposta-prestacoes", args=[com["id"]])))
    ok(api.put(reverse("comissao-prestacoes", args=[com["id"]]), {"prestacoes": prest}, format="json"))
    doc = ok(api.post(reverse("documento-consultor-list"), {
        "comissao": com["id"], "consultor": ana.pk, "tipo": v("tipos_documento_consultor", "Fatura"), "serie": "A",
        "numero": "1", "data_emissao": str(HOJE), "base": "1000.00", "taxa_iva": "23",
    }, format="json"))  # fmt: skip
    ok(api.post(reverse("documento-consultor-pagamento", args=[doc["id"]]), {"data_efetiva": str(HOJE),
       "valor": "1230.00", "meio": v("meios_pagamento", "Transferência bancária")}, format="json"))  # fmt: skip

    # 12. Estatísticas e Dashboard refletem a venda
    est = ok(api.get(reverse("estatisticas"), {"inicio": str(HOJE - timedelta(days=1)), "fim": str(HOJE)}))
    # D-93: negócio pleno (imóvel e comprador da nossa Equipa) = transação de angariação + transação de venda.
    assert est["metricas"]["n_transacoes"] == 2
    assert ok(api.get("/api/angariacao/estatisticas/"))["total"]["acordos_exclusivo"] == 1
