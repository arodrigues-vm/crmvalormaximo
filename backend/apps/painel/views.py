"""Dashboard configurável e Estatísticas (F4-06, Cap. 21, D-56)."""

from datetime import date

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.configuracao.models import ValorLista
from apps.contas.models import Operacao, Perfil
from apps.contas.permissoes import pode
from apps.core.auditoria import registar

from .cores import FUNDOS, FUNDOS_FORTES, LISTA_CORES
from .metricas import evolucao, filtro_pessoas, metricas
from .models import PainelPerfil, PainelUtilizador
from .servicos import (
    CONTADORES,
    CONTADORES_OMISSAO,
    WIDGETS,
    contadores_disponiveis,
    contagens,
    widget_disponivel,
)

MAX_TITULO = 60
# Tamanho de cada quadro numa grelha de 12 colunas (no telemóvel ocupam sempre a largura toda).
LARGURAS = {"1/4": "¼ da largura", "1/3": "⅓ da largura", "1/2": "Metade", "2/3": "⅔ da largura",
            "3/4": "¾ da largura", "1": "Largura toda"}  # fmt: skip
ALTURAS = {"auto": "Automática", "pequena": "Pequena", "media": "Média", "grande": "Grande"}
LARGURA_OMISSAO = {"o_meu_dia": "1", "resumo_financeiro": "1"}
# Cores de fundo (D-62, D-75): chaves estáveis em `cores.py`; nomes, ordem e ativas na lista configurável (D-76).
MODULO_CONFIG = "configuracoes"


def _exigir(u, modulo):
    if not pode(u, modulo, Operacao.CONSULTAR):
        raise PermissionDenied("Sem acesso a este painel.")


def _quadro(w: dict) -> dict:
    k = w["chave"]
    largura = w.get("largura") if w.get("largura") in LARGURAS else LARGURA_OMISSAO.get(k, "1/3")
    altura = w.get("altura") if w.get("altura") in ALTURAS else "auto"
    fundo = w.get("fundo") if w.get("fundo") in FUNDOS else "normal"
    fundo_campos = w.get("fundo_campos") if w.get("fundo_campos") in FUNDOS else "normal"
    fundos = {c: f for c, f in (w.get("fundos") or {}).items() if c in CONTADORES and f in FUNDOS and f != "normal"}
    return {"chave": k, "ativo": bool(w.get("ativo", True)), "titulo": w.get("titulo") or "", "largura": largura,
            "altura": altura, "fundo": fundo, "fundo_campos": fundo_campos, "fundos": fundos}  # fmt: skip


def _combinar(guardados, disponivel) -> list[dict]:
    """Quadros guardados (pela ordem), só os disponíveis; os que faltarem entram no fim, ligados."""
    vistos, widgets = set(), []
    for w in guardados or []:
        k = w.get("chave")
        if k in WIDGETS and k not in vistos and disponivel(k):
            vistos.add(k)
            widgets.append(_quadro(w))
    for k in WIDGETS:
        if k not in vistos and disponivel(k):
            widgets.append(_quadro({"chave": k}))
    return [{**w, "nome": WIDGETS[w["chave"]][0], "descricao": WIDGETS[w["chave"]][1]} for w in widgets]


def _cores_ativas() -> list[tuple[str, str]]:
    """(chave, nome) das cores que se podem escolher, pela ordem da lista configurável."""
    valores = ValorLista.objects.filter(lista__chave=LISTA_CORES, ativo=True, categoria__in=FUNDOS).order_by(
        "ordem", "id"
    )
    vistos, saida = set(), []
    for v in valores:
        if v.categoria not in vistos and v.categoria != "normal":
            vistos.add(v.categoria)
            saida.append((v.categoria, v.nome))
    return saida


def _opcoes(guardadas=()) -> dict:
    """Opções dos menus. As cores já guardadas mantêm-se na lista, mesmo que entretanto desativadas (D-34)."""
    ativas = _cores_ativas()
    chaves = {k for k, _ in ativas}
    nomes = dict(ValorLista.objects.filter(lista__chave=LISTA_CORES).values_list("categoria", "nome"))
    extra = [(k, nomes.get(k, FUNDOS[k])) for k in dict.fromkeys(guardadas) if k in FUNDOS and k != "normal"
             and k not in chaves]  # fmt: skip
    return {
        "larguras": [{"valor": k, "nome": n} for k, n in LARGURAS.items()],
        "alturas": [{"valor": k, "nome": n} for k, n in ALTURAS.items()],
        "fundos": [{"valor": "normal", "nome": FUNDOS["normal"], "forte": False}]
        + [{"valor": k, "nome": n, "forte": k in FUNDOS_FORTES} for k, n in ativas + extra],
    }


def _cores_usadas(widgets) -> list[str]:
    usadas = []
    for w in widgets or []:
        usadas += [w.get("fundo"), w.get("fundo_campos"), *(w.get("fundos") or {}).values()]
    return [c for c in usadas if c]


def _validar_cores(widgets, anteriores):
    """Só se escolhem cores ativas na lista; as que já estavam guardadas podem ficar (D-34)."""
    permitidas = {k for k, _ in _cores_ativas()} | {"normal"} | set(_cores_usadas(anteriores))
    fora = sorted(set(_cores_usadas(widgets)) - permitidas)
    if fora:
        raise ValidationError({"widgets": f"Cor indisponível: {', '.join(FUNDOS.get(c, c) for c in fora)}."})


def disposicao(u) -> dict:
    """Preferência do utilizador; sem ela, a disposição de partida do seu perfil; sem esta, a de origem."""
    pref = PainelUtilizador.objects.filter(utilizador=u).first()
    do_perfil = PainelPerfil.objects.filter(perfil=u.perfil).first()
    base = pref or do_perfil
    disponiveis = {c["chave"] for c in contadores_disponiveis(u)}
    escolhidos = base.contadores if base else CONTADORES_OMISSAO
    return {
        "personalizado": pref is not None,
        "origem": "pessoal" if pref else ("perfil" if base else "sistema"),
        "perfil_definido": do_perfil is not None,
        "widgets": _combinar(base.widgets if base else [], lambda k: widget_disponivel(u, k)),
        "contadores": [k for k in escolhidos if k in disponiveis],
        "contadores_disponiveis": contadores_disponiveis(u),
        **_opcoes(_cores_usadas(base.widgets if base else [])),
    }


class WidgetPref(serializers.Serializer):
    chave = serializers.ChoiceField(choices=list(WIDGETS))
    ativo = serializers.BooleanField()
    titulo = serializers.CharField(max_length=MAX_TITULO, allow_blank=True, required=False, default="")
    largura = serializers.ChoiceField(choices=list(LARGURAS), required=False)
    altura = serializers.ChoiceField(choices=list(ALTURAS), required=False, default="auto")
    fundo = serializers.ChoiceField(choices=list(FUNDOS), required=False, default="normal")
    fundo_campos = serializers.ChoiceField(choices=list(FUNDOS), required=False, default="normal")
    # Fundo de cada contador (só no quadro «Contadores»): {chave do contador: cor}.
    fundos = serializers.DictField(child=serializers.ChoiceField(choices=list(FUNDOS)), required=False, default=dict)

    def validate_fundos(self, v):
        if len(v) > 30 or any(c not in CONTADORES for c in v):
            raise ValidationError("Contador desconhecido.")
        return v


class DisposicaoSerializer(serializers.Serializer):
    widgets = WidgetPref(many=True)
    # Só no Dashboard por perfil: repor também os Dashboards pessoais de quem tem esse perfil.
    aplicar_a_todos = serializers.BooleanField(required=False, default=False)
    contadores = serializers.ListField(child=serializers.ChoiceField(choices=list(CONTADORES)), max_length=30)

    def validate_widgets(self, v):
        chaves = [w["chave"] for w in v]
        if len(chaves) != len(set(chaves)):
            raise ValidationError("Há quadros repetidos.")
        return v

    def validate_contadores(self, v):
        if len(v) != len(set(v)):
            raise ValidationError("Há contadores repetidos.")
        return v


def _limpos(dados) -> list[dict]:
    return [{**_quadro(w), "titulo": w.get("titulo", "").strip()} for w in dados["widgets"]]


@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def painel(request):
    """GET: a disposição do Dashboard do utilizador. PUT: guarda a sua escolha (só a dele)."""
    u = request.user
    _exigir(u, "dashboard")
    if request.method == "PUT":
        s = DisposicaoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            pref, _ = PainelUtilizador.objects.select_for_update().get_or_create(utilizador=u)
            anteriores = pref.widgets or (
                PainelPerfil.objects.filter(perfil=u.perfil).values_list("widgets", flat=True).first() or []
            )
            _validar_cores(s.validated_data["widgets"], anteriores)
            pref.widgets = _limpos(s.validated_data)
            pref.contadores = s.validated_data["contadores"]
            pref.save()
    return Response(disposicao(u))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def repor(request):
    """Volta à disposição de partida do perfil (a preferência anterior fica no histórico)."""
    _exigir(request.user, "dashboard")
    pref = PainelUtilizador.objects.filter(utilizador=request.user).first()
    if pref:
        pref.delete()
    return Response(disposicao(request.user))


def _pessoais(perfil: str):
    """Dashboards pessoais das pessoas ativas com este perfil."""
    return PainelUtilizador.objects.filter(utilizador__perfil=perfil, utilizador__is_active=True)


def _aplicar_a_todos(request, perfil: str):
    """Apaga os Dashboards pessoais do perfil (ficam no histórico), para todos passarem a ver o de partida."""
    pessoais = _pessoais(perfil)
    n = pessoais.count()
    for pref in pessoais:
        pref.delete()
    registar("painel_perfil.aplicado_a_todos", modulo=MODULO_CONFIG, request=request,
             dados={"perfil": perfil, "pessoais_repostos": n})  # fmt: skip


def _perfil_json(perfil: str) -> dict:
    d = PainelPerfil.objects.filter(perfil=perfil).first()
    return {
        "perfil": perfil,
        "nome_perfil": Perfil(perfil).label,
        "personalizado": d is not None,
        "pessoais": _pessoais(perfil).count(),
        "widgets": _combinar(d.widgets if d else [], lambda k: True),
        "contadores": d.contadores if d else CONTADORES_OMISSAO,
        "contadores_disponiveis": [{"chave": k, "nome": c["nome"]} for k, c in CONTADORES.items()],
        **_opcoes(_cores_usadas(d.widgets if d else [])),
    }


@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def painel_perfil(request, perfil):
    """Disposição de partida do Dashboard de um perfil (só o Administrador; auditada e com histórico). Cada
    utilizador vê depois só os quadros e contadores a que tem acesso."""
    if not pode(request.user, MODULO_CONFIG, Operacao.ADMINISTRAR):
        raise PermissionDenied("Só o Administrador pode definir o Dashboard de partida.")
    if perfil not in Perfil.values:
        raise NotFound("Perfil desconhecido.")
    d = PainelPerfil.objects.filter(perfil=perfil).first()
    if request.method == "DELETE":
        if d:
            registar("painel_perfil.reposto", modulo=MODULO_CONFIG, objeto=d, request=request,
                     dados={"perfil": perfil, "antes": {"widgets": d.widgets, "contadores": d.contadores}})  # fmt: skip
            d.delete()
        if request.query_params.get("aplicar_a_todos") in ("1", "true"):
            _aplicar_a_todos(request, perfil)
    elif request.method == "PUT":
        s = DisposicaoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            d, _ = PainelPerfil.objects.select_for_update().get_or_create(perfil=perfil)
            _validar_cores(s.validated_data["widgets"], d.widgets)
            antes = {"widgets": d.widgets, "contadores": d.contadores}
            d.widgets = _limpos(s.validated_data)
            d.contadores = s.validated_data["contadores"]
            d.atualizado_por = request.user
            d.save()
            registar("painel_perfil.alterado", modulo=MODULO_CONFIG, objeto=d, request=request,
                     dados={"perfil": perfil, "antes": antes,
                            "depois": {"widgets": d.widgets, "contadores": d.contadores}})  # fmt: skip
            if s.validated_data.get("aplicar_a_todos"):
                _aplicar_a_todos(request, perfil)
    return Response(_perfil_json(perfil))


def _data(v, campo) -> date | None:
    if not v:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ValidationError({campo: "Data inválida."}) from None


def _periodo(p, hoje) -> tuple[date, date]:
    inicio = _data(p.get("inicio"), "inicio") or hoje.replace(month=1, day=1)
    fim = _data(p.get("fim"), "fim") or hoje
    if fim < inicio:
        raise ValidationError({"fim": "O fim do período não pode ser antes do início."})
    return inicio, fim


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def widget(request, chave):
    u = request.user
    if not widget_disponivel(u, chave):
        raise PermissionDenied("Sem acesso a este quadro.")
    hoje = timezone.localdate()
    extra = {}
    if chave == "resumo_financeiro":
        extra["inicio"], extra["fim"] = _periodo(request.query_params, hoje)
    if chave == "contadores":
        extra["escolhidos"] = disposicao(u)["contadores"]
    return Response(WIDGETS[chave][3](u, hoje, **extra))


def _filtro_id(p, campo, opcoes) -> int | None:
    v = p.get(campo)
    if not v:
        return None
    try:
        v = int(v)
    except ValueError:
        raise ValidationError({campo: "Valor inválido."}) from None
    if v not in {x["id"] for x in opcoes}:
        raise ValidationError({campo: "Fora do que pode consultar."})
    return v


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def estatisticas(request):
    """Métricas do período (com filtros), evolução mês a mês e contagens por estado (situação atual)."""
    u = request.user
    _exigir(u, "estatisticas")
    p = request.query_params
    hoje = timezone.localdate()
    inicio, fim = _periodo(p, hoje)
    opcoes = filtro_pessoas(u, "estatisticas")
    equipa = _filtro_id(p, "equipa", opcoes["equipas"])
    responsavel = _filtro_id(p, "responsavel", opcoes["pessoas"])
    return Response(
        {
            "metricas": metricas(u, "estatisticas", inicio, fim, equipa, responsavel, hoje=hoje),
            "evolucao": evolucao(u, "estatisticas", inicio, fim, equipa, responsavel),
            "contagens": contagens(u, "estatisticas", equipa, responsavel),
            "filtros": opcoes,
        }
    )
