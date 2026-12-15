"""D-83: o concelho é o que conta na localização das moradas; a freguesia é opcional. Dados FICTÍCIOS."""

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.configuracao.models import ValorLista
from apps.contas.models import Perfil
from apps.entidades.models import Entidade
from apps.imoveis.models import Imovel
from apps.localizacao.models import Concelho, Distrito, Freguesia
from apps.oportunidades.models import Oportunidade
from apps.procuras.models import Procura

pytestmark = pytest.mark.django_db


def v(lista, nome):
    return ValorLista.objects.get(lista__chave=lista, nome=nome)


@pytest.fixture
def u(criar_utilizador):
    return criar_utilizador(Perfil.CONSULTOR)


@pytest.fixture
def geo():
    d = Distrito.objects.create(codigo="98", nome="Distrito Morada Ensaio")
    c1 = Concelho.objects.create(codigo="9801", nome="Concelho Morada A", distrito=d)
    c2 = Concelho.objects.create(codigo="9802", nome="Concelho Morada B", distrito=d)
    return {
        "d": d,
        "c1": c1,
        "c2": c2,
        "f1": Freguesia.objects.create(codigo="980101", nome="Freguesia Morada A1", concelho=c1),
        "f2": Freguesia.objects.create(codigo="980201", nome="Freguesia Morada B1", concelho=c2),
    }


def entidade_api(api, u, **extra):
    api.force_authenticate(u)
    corpo = {"tipo_pessoa": "singular", "nome": "Rui", "apelido": "Morada Ensaio"}
    corpo.update(extra)
    return api.post(reverse("entidade-list"), corpo, format="json")


def imovel_api(api, u, **extra):
    api.force_authenticate(u)
    corpo = {
        "tipo": v("tipos_imovel", "Apartamento").pk, "tipologia": v("tipologias", "T2").pk,
        "operacao": v("operacoes", "Venda").pk, "preco": "250000.00", "localidade": "Ensaio",
    }  # fmt: skip
    corpo.update(extra)
    return api.post(reverse("imovel-list"), corpo, format="json")


class TestFreguesiaOpcional:
    def test_entidade_so_com_concelho(self, api, u, geo):
        r = entidade_api(api, u, concelho=geo["c1"].pk)
        assert r.status_code == 201, r.content
        loc = r.json()["localizacao"]
        assert loc["concelho_id"] == geo["c1"].pk and loc["distrito_id"] == geo["d"].pk
        assert loc["freguesia"] is None and loc["freguesia_id"] is None
        assert Entidade.objects.get(pk=r.json()["id"]).concelho_id == geo["c1"].pk

    def test_so_freguesia_preenche_o_concelho(self, api, u, geo):
        r = imovel_api(api, u, freguesia=geo["f2"].pk)
        assert r.status_code == 201, r.content
        i = Imovel.objects.get(pk=r.json()["id"])
        assert i.concelho_id == geo["c2"].pk and i.freguesia_id == geo["f2"].pk

    def test_freguesia_de_outro_concelho_recusada(self, api, u, geo):
        r = imovel_api(api, u, concelho=geo["c1"].pk, freguesia=geo["f2"].pk)
        assert r.status_code == 400 and "freguesia" in r.json()

    def test_editar_tirar_a_freguesia_mantem_o_concelho(self, api, u, geo):
        r = imovel_api(api, u, concelho=geo["c1"].pk, freguesia=geo["f1"].pk)
        d = r.json()
        r = api.patch(
            reverse("imovel-detail", args=[d["id"]]),
            {"concelho": geo["c1"].pk, "freguesia": None, "versao": d["versao"]},
            format="json",
        )
        assert r.status_code == 200, r.content
        assert r.json()["localizacao"]["concelho"] == "Concelho Morada A"
        assert r.json()["localizacao"]["freguesia"] is None

    def test_agencia_so_com_concelho(self, api, criar_utilizador, geo):
        resp = criar_utilizador(Perfil.RESPONSAVEL)
        api.force_authenticate(resp)
        r = api.post(
            reverse("agencia-list"),
            {"nome": "Agência Morada Ensaio", "tipo": v("tipos_agencia", "Externa").pk, "concelho": geo["c2"].pk},
            format="json",
        )
        assert r.status_code == 201, r.content
        assert r.json()["localizacao"]["concelho_id"] == geo["c2"].pk


def procura(u, **kw):
    m2m = {k: kw.pop(k) for k in list(kw) if k in ("tipos", "concelhos", "freguesias")}
    base = {
        "responsavel": u,
        "entidade": Entidade.objects.create(nome="Comprador Morada Ensaio", responsavel=u),
        "pretende": "comprar",
        "estado": v("estados_procura", "Ativa"),
        "orcamento_max": Decimal("300000"),
    }
    base.update(kw)
    p = Procura.objects.create(**base)
    for k, val in m2m.items():
        getattr(p, k).set(val)
    return p


def imovel(u, **kw):
    base = {
        "responsavel": u, "operacao": v("operacoes", "Venda"), "status": v("status_imovel", "Ativo"),
        "tipo": v("tipos_imovel", "Apartamento"), "preco": Decimal("250000"), "localidade": "Ensaio",
    }  # fmt: skip
    base.update(kw)
    return Imovel.objects.create(**base)


def correspondencias(api, u, p):
    api.force_authenticate(u)
    r = api.get(reverse("procura-correspondencias", args=[p.pk]))
    assert r.status_code == 200, r.content
    return {x["imovel"]["id"]: x for x in r.json()["resultados"]}


def criterio(res, nome):
    return next(c for c in res["criterios"] if c["criterio"] == nome)


class TestCorrespondenciasPorConcelho:
    def test_imovel_so_com_concelho_cumpre_procura_por_concelho(self, api, u, geo):
        i = imovel(u, concelho=geo["c1"])
        fora = imovel(u, concelho=geo["c2"])
        p = procura(u, concelhos=[geo["c1"]], imp_localizacao="obrigatorio")
        res = correspondencias(api, u, p)
        assert i.pk in res and fora.pk not in res
        assert criterio(res[i.pk], "localizacao")["estado"] == "cumpre"

    def test_procura_pede_freguesia_e_imovel_so_tem_o_concelho(self, api, u, geo):
        """Sem freguesia no imóvel não se sabe: fica «por confirmar», não é excluído."""
        i = imovel(u, concelho=geo["c1"])
        outro = imovel(u, concelho=geo["c2"])
        p = procura(u, freguesias=[geo["f1"]], imp_localizacao="obrigatorio")
        res = correspondencias(api, u, p)
        assert criterio(res[i.pk], "localizacao")["estado"] == "desconhecido"
        assert outro.pk not in res

    def test_imovel_sem_operacao_aparece_por_confirmar(self, api, u, geo):
        i = imovel(u, operacao=None, concelho=geo["c1"])
        p = procura(u, concelhos=[geo["c1"]])
        res = correspondencias(api, u, p)
        assert criterio(res[i.pk], "operacao")["estado"] == "desconhecido"
        assert res[i.pk]["obrigatorios_por_confirmar"] == 1

    def test_imovel_antigo_so_com_freguesia_continua_a_cruzar(self, api, u, geo):
        i = imovel(u, freguesia=geo["f1"])  # concelho vazio (registo anterior à D-83)
        p = procura(u, concelhos=[geo["c1"]], imp_localizacao="obrigatorio")
        assert criterio(correspondencias(api, u, p)[i.pk], "localizacao")["estado"] == "cumpre"


class TestOportunidade:
    def criar(self, api, u, dono, **extra):
        api.force_authenticate(u)
        corpo = {
            "entidade": dono.pk, "operacao": v("operacoes", "Venda").pk,
            "tipo_imovel": v("tipos_imovel", "Apartamento").pk, "localidade": "Ensaio",
            "preco_pretendido": "280000",
        }  # fmt: skip
        corpo.update(extra)
        return api.post(reverse("oportunidade-list"), corpo, format="json")

    def test_localizacao_e_codigo_postal(self, api, u, geo):
        dono = Entidade.objects.create(nome="Dono Morada Ensaio", responsavel=u)
        r = self.criar(api, u, dono, codigo_postal="9800-001", concelho=geo["c1"].pk)
        assert r.status_code == 201, r.content
        assert r.json()["codigo_postal"] == "9800-001"
        assert r.json()["localizacao"]["concelho"] == "Concelho Morada A"
        assert self.criar(api, u, dono, codigo_postal="98001").status_code == 400
        r = self.criar(api, u, dono, concelho=geo["c1"].pk, freguesia=geo["f2"].pk)
        assert r.status_code == 400 and "freguesia" in r.json()

    def test_compradores_compativeis(self, api, u, geo):
        dono = Entidade.objects.create(nome="Dono Morada Ensaio", responsavel=u)
        op = self.criar(api, u, dono, concelho=geo["c1"].pk).json()
        bom = procura(u, concelhos=[geo["c1"]], imp_localizacao="obrigatorio")
        longe = procura(u, concelhos=[geo["c2"]], imp_localizacao="obrigatorio")
        caro = procura(u, concelhos=[geo["c1"]], orcamento_max=Decimal("100000"))
        arrenda = procura(u, concelhos=[geo["c1"]], pretende="arrendar")
        do_proprio = procura(u, entidade=dono, concelhos=[geo["c1"]])
        r = api.get(reverse("oportunidade-compradores-compativeis", args=[op["id"]]))
        assert r.status_code == 200, r.content
        encontrados = {x["procura"]["id"] for x in r.json()}
        assert bom.pk in encontrados
        assert not encontrados & {longe.pk, caro.pk, arrenda.pk, do_proprio.pk}
        loc = next(c for c in r.json()[0]["criterios"] if c["criterio"] == "localizacao")
        assert loc["estado"] == "desconhecido" and "provisório" in loc["detalhe"]

    def test_compradores_sem_permissao_de_procuras(self, api, u, criar_utilizador, geo):
        dono = Entidade.objects.create(nome="Dono Morada Ensaio", responsavel=u)
        op = self.criar(api, u, dono, concelho=geo["c1"].pk).json()
        procura(u, concelhos=[geo["c1"]])
        outro = criar_utilizador(Perfil.CONSULTOR)
        api.force_authenticate(outro)
        r = api.get(reverse("oportunidade-compradores-compativeis", args=[op["id"]]))
        assert r.status_code == 404  # a oportunidade não é dele

    def test_converter_copia_a_localizacao(self, api, u, geo):
        dono = Entidade.objects.create(nome="Dono Morada Ensaio", responsavel=u)
        op = self.criar(api, u, dono, codigo_postal="9800-001", concelho=geo["c1"].pk, freguesia=geo["f1"].pk)
        r = api.post(reverse("oportunidade-converter", args=[op.json()["id"]]), {"confirmar": True}, format="json")
        assert r.status_code == 200, r.content
        i = Imovel.objects.get(pk=r.json()["imovel"])
        assert (i.codigo_postal, i.concelho_id, i.freguesia_id) == ("9800-001", geo["c1"].pk, geo["f1"].pk)
        assert Oportunidade.objects.get(pk=op.json()["id"]).imovel_id == i.pk
