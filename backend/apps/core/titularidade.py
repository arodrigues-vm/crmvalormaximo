"""Partilha e transferência de registos (F1-06, AT-02, D-65), igual em todos os módulos.

- Quem tem a permissão «Transferir» (ou «Partilhar») sobre o registo, e só para pessoas dentro do seu âmbito,
  faz logo a operação; quem pode editar o registo mas não tem essa permissão faz um **pedido**, que quem pode
  autorizar aprova ou recusa.
- Fica sempre registado: quem pediu, quem autorizou, origem e destino, momento e motivo (também na auditoria).
- A transferência muda só este registo: nunca passa automaticamente outros registos relacionados.
"""

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.configuracao.personalizados import ECRAS, _partilhas, modelo_do_ecra, titulo_registo
from apps.contas.models import Ambito, Operacao, Utilizador
from apps.contas.permissoes import ambito_efetivo, filtrar, pode_no_registo
from apps.core.auditoria import registar
from apps.core.models import MovimentoTitularidade

T = MovimentoTitularidade.Tipo
E = MovimentoTitularidade.Estado

# Ecrãs onde não faz sentido mudar de responsável ou partilhar: bibliotecas que todos consultam e registos
# financeiros ou de envio, cujo responsável é o próprio consultor da comissão/documento/envio.
SEM_TITULARIDADE = {"glossario", "guioes", "objecoes", "comissoes", "documentos_consultor", "comunicacao"}
OPERACAO = {T.TRANSFERENCIA: Operacao.TRANSFERIR, T.PARTILHA: Operacao.PARTILHAR, T.FIM_PARTILHA: Operacao.PARTILHAR}
CAMINHOS = {
    "entidades": "/entidades", "imoveis": "/imoveis", "angariacoes": "/angariacoes",
    "oportunidades": "/oportunidades", "procuras": "/procuras", "visitas": "/visitas",
    "interesses": "/visitas/interesses", "propostas": "/propostas", "transacoes": "/transacoes",
    "marketing_imoveis": "/marketing-imoveis", "marketing_entidades": "/marketing-entidades",
    "reunioes_angariacao": "/angariacao/reunioes", "agenda": "/agenda/compromissos", "tarefas": "/tarefas",
    "agentes": "/agentes", "agencias": "/agencias",
}  # fmt: skip


def _ecra_valido(ecra):
    if ecra not in ECRAS or ecra in SEM_TITULARIDADE:
        raise NotFound("Este tipo de registo não tem partilha nem transferência.")
    return modelo_do_ecra(ecra), ECRAS[ecra][1]


def _obter(u, ecra, pk, bloquear=False):
    modelo, modulo = _ecra_valido(ecra)
    qs = modelo.objects.filter(pk=pk, eliminado_em__isnull=True)
    if not filtrar(u, modulo, Operacao.CONSULTAR, qs, campo_partilhas=_partilhas(modelo)).exists():
        raise NotFound("Registo não encontrado ou sem acesso.")
    return (qs.select_for_update() if bloquear else qs).get(), modelo, modulo


def _pode(u, modulo, op, obj):
    return pode_no_registo(u, modulo, op, obj, campo_partilhas=_partilhas(type(obj)))


def destinos(u, modulo, op):
    """Pessoas para quem o utilizador pode transferir/partilhar (âmbito da operação)."""
    amb = ambito_efetivo(u, modulo, op)
    qs = Utilizador.objects.filter(is_active=True).select_related("equipa").order_by("nome")
    if amb == Ambito.TODOS:
        return qs
    if amb == Ambito.EQUIPA and u.equipa_id:
        return qs.filter(equipa_id=u.equipa_id)
    return qs.none()


def _pode_executar(u, modulo, mov, obj):
    op = OPERACAO[mov.tipo]
    return _pode(u, modulo, op, obj) and destinos(u, modulo, op).filter(pk=mov.para_id).exists()


def _validar_pedido(mov, obj):
    if mov.tipo == T.TRANSFERENCIA:
        if mov.para_id == obj.responsavel_id:
            raise ValidationError({"para": "Esta pessoa já é a responsável."})
    else:
        if _partilhas(type(obj)) is None:
            raise ValidationError({"tipo": "Este tipo de registo não pode ser partilhado."})
        partilhado = obj.partilhada_com.filter(pk=mov.para_id).exists()
        if mov.tipo == T.PARTILHA and (partilhado or mov.para_id == obj.responsavel_id):
            raise ValidationError({"para": "Esta pessoa já tem acesso a este registo."})
        if mov.tipo == T.FIM_PARTILHA and not partilhado:
            raise ValidationError({"para": "Este registo não está partilhado com esta pessoa."})


def _executar(request, mov, obj, modulo, aprovador):
    """Aplica o movimento (dentro de uma transação, com o registo bloqueado)."""
    if mov.tipo == T.TRANSFERENCIA:
        if mov.de_id != obj.responsavel_id:
            raise ValidationError({"detail": "O responsável deste registo mudou entretanto. Faça um novo pedido."})
        obj.responsavel_id = mov.para_id
        if _partilhas(type(obj)):
            obj.partilhada_com.remove(mov.para_id)
            if mov.manter_partilha and mov.de_id:
                obj.partilhada_com.add(mov.de_id)
    elif mov.tipo == T.PARTILHA:
        obj.partilhada_com.add(mov.para_id)
    else:
        obj.partilhada_com.remove(mov.para_id)
    obj.atualizado_por = aprovador
    obj.save()  # nova versão e entrada no histórico do registo
    mov.estado, mov.decidido_por, mov.decidido_em = E.EXECUTADO, aprovador, timezone.now()
    mov.save()
    nome = type(obj)._meta.model_name
    acao = {T.TRANSFERENCIA: "transferido", T.PARTILHA: "partilhado", T.FIM_PARTILHA: "partilha_terminada"}
    registar(f"{nome}.{acao[mov.tipo]}", modulo=modulo, objeto=obj, request=request,
             dados={"movimento": mov.pk, "de": mov.de_id, "para": mov.para_id, "requerente": mov.requerente_id,
                    "autorizado_por": aprovador.pk, "motivo": mov.motivo})  # fmt: skip
    _avisar_destino(mov, obj)


def _caminho(ecra, obj):
    return f"{CAMINHOS[ecra]}/{obj.pk}" if ecra in CAMINHOS else ""


def _ecra_do(mov):
    modelo = mov.tipo_conteudo.model_class()
    return next(e for e in ECRAS if modelo_do_ecra(e) is modelo and e not in SEM_TITULARIDADE)


def _avisar_destino(mov, obj):
    from apps.notificacoes.servicos import notificar

    if mov.tipo == T.FIM_PARTILHA:
        return
    texto = "Passou a ser o responsável por" if mov.tipo == T.TRANSFERENCIA else "Foi partilhado consigo"
    notificar(mov.para, "registo_recebido", f"titularidade-{mov.pk}", f"{texto}: {titulo_registo(obj)}",
              mov.motivo, _caminho(_ecra_do(mov), obj))  # fmt: skip


def _avisar_aprovadores(mov, obj, modulo, ecra):
    from apps.notificacoes.servicos import notificar

    for u in Utilizador.objects.filter(is_active=True).exclude(pk=mov.requerente_id):
        if _pode_executar(u, modulo, mov, obj):
            notificar(u, "aprovacao_pendente", f"titularidade-{mov.pk}",
                      f"{mov.get_tipo_display()} por autorizar: {titulo_registo(obj)}", mov.motivo,
                      _caminho(ecra, obj))  # fmt: skip


def _avisar_requerente(mov, obj, ecra):
    from apps.notificacoes.servicos import notificar

    if mov.decidido_por_id == mov.requerente_id:
        return
    estado = "autorizado" if mov.estado == E.EXECUTADO else "recusado"
    notificar(mov.requerente, "registo_recebido", f"titularidade-decisao-{mov.pk}",
              f"Pedido {estado}: {mov.get_tipo_display().lower()} de {titulo_registo(obj)}", mov.motivo_decisao,
              _caminho(ecra, obj))  # fmt: skip


def _pessoa(u):
    return {"id": u.pk, "nome": u.nome, "equipa": u.equipa.nome if u.equipa_id else None} if u else None


def _movimento(mov, u, modulo, obj):
    return {
        "id": mov.pk,
        "tipo": mov.tipo,
        "tipo_nome": mov.get_tipo_display(),
        "estado": mov.estado,
        "estado_nome": mov.get_estado_display(),
        "de": _pessoa(mov.de),
        "para": _pessoa(mov.para),
        "manter_partilha": mov.manter_partilha,
        "motivo": mov.motivo,
        "requerente": _pessoa(mov.requerente),
        "pedido_em": mov.pedido_em,
        "decidido_por": _pessoa(mov.decidido_por),
        "decidido_em": mov.decidido_em,
        "motivo_decisao": mov.motivo_decisao,
        "pode_decidir": mov.estado == E.PENDENTE and _pode_executar(u, modulo, mov, obj),
        "pode_cancelar": mov.estado == E.PENDENTE and mov.requerente_id == u.pk,
    }


def _estado(u, ecra, obj, modulo):
    modelo = type(obj)
    ct = ContentType.objects.get_for_model(modelo)
    movs = MovimentoTitularidade.objects.filter(tipo_conteudo=ct, objeto_id=obj.pk).select_related(
        "de__equipa", "para__equipa", "requerente__equipa", "decidido_por__equipa"
    )
    pode_editar = _pode(u, modulo, Operacao.EDITAR, obj)
    pode_transferir = _pode(u, modulo, Operacao.TRANSFERIR, obj)
    tem_partilha = _partilhas(modelo) is not None
    pode_partilhar = tem_partilha and _pode(u, modulo, Operacao.PARTILHAR, obj)
    todos = Utilizador.objects.filter(is_active=True).select_related("equipa").order_by("nome")
    return {
        "ecra": ecra,
        "responsavel": _pessoa(obj.responsavel),
        "partilhada_com": [_pessoa(p) for p in obj.partilhada_com.select_related("equipa").order_by("nome")]
        if tem_partilha
        else [],
        "partilha_disponivel": tem_partilha,
        "pode_transferir": pode_transferir,
        "pode_partilhar": pode_partilhar,
        # Pedir: quem edita o registo mas não pode fazer a operação diretamente.
        "pode_pedir": pode_editar,
        "destinos_transferir": [_pessoa(p) for p in (destinos(u, modulo, Operacao.TRANSFERIR) if pode_transferir
                                                      else todos if pode_editar else [])],
        "destinos_partilhar": [_pessoa(p) for p in (destinos(u, modulo, Operacao.PARTILHAR) if pode_partilhar
                                                     else todos if pode_editar and tem_partilha else [])],
        "movimentos": [_movimento(m, u, modulo, obj) for m in movs],
    }  # fmt: skip


class PedidoSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=T.choices)
    para = serializers.PrimaryKeyRelatedField(queryset=Utilizador.objects.filter(is_active=True))
    motivo = serializers.CharField(max_length=1000, trim_whitespace=True)
    manter_partilha = serializers.BooleanField(default=False)
    # Quem pediu, quando quem autoriza regista um pedido feito de viva voz (por omissão, o próprio).
    a_pedido_de = serializers.PrimaryKeyRelatedField(
        queryset=Utilizador.objects.filter(is_active=True), required=False, allow_null=True
    )

    def validate_motivo(self, v):
        if len(v) < 3:
            raise serializers.ValidationError("Indique o motivo.")
        return v


@api_view(["GET", "POST"])
def titularidade(request, ecra, pk):
    """GET: responsável, partilhas, pedidos e o que o utilizador pode fazer. POST: transferir, partilhar ou
    terminar uma partilha (ou pedir, quando não tem a permissão)."""
    u = request.user
    if request.method == "GET":
        obj, _modelo, modulo = _obter(u, ecra, pk)
        return Response(_estado(u, ecra, obj, modulo))
    s = PedidoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    with transaction.atomic():
        obj, modelo, modulo = _obter(u, ecra, pk, bloquear=True)
        mov = MovimentoTitularidade(
            tipo_conteudo=ContentType.objects.get_for_model(modelo), objeto_id=obj.pk, tipo=d["tipo"],
            de=obj.responsavel if d["tipo"] == T.TRANSFERENCIA else None, para=d["para"],
            manter_partilha=d["manter_partilha"] and d["tipo"] == T.TRANSFERENCIA, motivo=d["motivo"],
            requerente=d.get("a_pedido_de") or u,
        )  # fmt: skip
        _validar_pedido(mov, obj)
        if _pode(u, modulo, OPERACAO[mov.tipo], obj):
            if not _pode_executar(u, modulo, mov, obj):
                raise ValidationError({"para": "Esta pessoa está fora do seu âmbito (equipa)."})
            mov.save()
            _executar(request, mov, obj, modulo, u)
        elif _pode(u, modulo, Operacao.EDITAR, obj):
            if d.get("a_pedido_de"):
                raise ValidationError({"a_pedido_de": "Só quem autoriza pode registar um pedido de outra pessoa."})
            pendente = MovimentoTitularidade.objects.filter(
                tipo_conteudo=mov.tipo_conteudo, objeto_id=obj.pk, tipo=mov.tipo, para=mov.para, estado=E.PENDENTE
            )
            if pendente.exists():
                raise ValidationError({"para": "Já existe um pedido igual à espera de autorização."})
            mov.save()
            dados = {"movimento": mov.pk, "tipo": mov.tipo, "para": mov.para_id, "motivo": mov.motivo}
            nome = modelo._meta.model_name
            registar(f"{nome}.titularidade_pedida", modulo=modulo, objeto=obj, request=request, dados=dados)
            _avisar_aprovadores(mov, obj, modulo, ecra)
        else:
            raise PermissionDenied("Não tem permissão para transferir ou partilhar este registo.")
    obj.refresh_from_db()
    return Response(_estado(u, ecra, obj, modulo), status=status.HTTP_201_CREATED)


class DecisaoSerializer(serializers.Serializer):
    decisao = serializers.ChoiceField(choices=["aprovar", "recusar", "cancelar"])
    motivo = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


@api_view(["POST"])
def decidir(request, ecra, pk, movimento):
    """Aprovar ou recusar um pedido (quem pode autorizar) ou cancelá-lo (quem o fez)."""
    u = request.user
    s = DecisaoSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    d = s.validated_data
    with transaction.atomic():
        obj, modelo, modulo = _obter(u, ecra, pk, bloquear=True)
        mov = (
            MovimentoTitularidade.objects.select_for_update()
            .filter(pk=movimento, tipo_conteudo=ContentType.objects.get_for_model(modelo), objeto_id=obj.pk)
            .first()
        )
        if mov is None:
            raise NotFound("Pedido não encontrado.")
        if mov.estado != E.PENDENTE:
            raise ValidationError({"detail": "Este pedido já foi decidido."})
        nome = modelo._meta.model_name
        if d["decisao"] == "cancelar":
            if mov.requerente_id != u.pk:
                raise PermissionDenied("Só quem fez o pedido o pode cancelar.")
            mov.estado, mov.decidido_por, mov.decidido_em = E.CANCELADO, u, timezone.now()
            mov.motivo_decisao = d["motivo"]
            mov.save()
            registar(f"{nome}.titularidade_cancelada", modulo=modulo, objeto=obj, request=request,
                     dados={"movimento": mov.pk})  # fmt: skip
        else:
            if not _pode_executar(u, modulo, mov, obj):
                raise PermissionDenied("Não pode autorizar este pedido.")
            if d["decisao"] == "recusar":
                if len(d["motivo"].strip()) < 3:
                    raise ValidationError({"motivo": "Indique o motivo da recusa."})
                mov.estado, mov.decidido_por, mov.decidido_em = E.RECUSADO, u, timezone.now()
                mov.motivo_decisao = d["motivo"].strip()
                mov.save()
                registar(f"{nome}.titularidade_recusada", modulo=modulo, objeto=obj, request=request,
                         dados={"movimento": mov.pk, "motivo": mov.motivo_decisao})  # fmt: skip
            else:
                _validar_pedido(mov, obj)
                mov.motivo_decisao = d["motivo"].strip()
                _executar(request, mov, obj, modulo, u)
            _avisar_requerente(mov, obj, ecra)
    obj.refresh_from_db()
    return Response(_estado(u, ecra, obj, modulo))


def registar_edicao(request, obj, modulo, responsavel_antes):
    """Quando o responsável muda ao editar a ficha (campo «Responsável»), fica também um movimento executado."""
    if responsavel_antes is None or obj.responsavel_id == responsavel_antes.pk:
        return
    mov = MovimentoTitularidade.objects.create(
        tipo_conteudo=ContentType.objects.get_for_model(type(obj)), objeto_id=obj.pk, tipo=T.TRANSFERENCIA,
        estado=E.EXECUTADO, de=responsavel_antes, para=obj.responsavel, motivo="Alterado ao editar a ficha.",
        requerente=request.user, decidido_por=request.user, decidido_em=timezone.now(),
    )  # fmt: skip
    if any(modelo_do_ecra(e) is type(obj) for e in ECRAS if e not in SEM_TITULARIDADE):
        _avisar_destino(mov, obj)


@api_view(["GET"])
def pendentes(request):
    """Pedidos à espera de uma decisão que o utilizador pode tomar (ou que ele próprio fez)."""
    u = request.user
    resultado = []
    for mov in MovimentoTitularidade.objects.filter(estado=E.PENDENTE).select_related(
        "tipo_conteudo", "de__equipa", "para__equipa", "requerente__equipa"
    ):
        try:
            ecra = _ecra_do(mov)
        except StopIteration:
            continue
        modelo, modulo = modelo_do_ecra(ecra), ECRAS[ecra][1]
        obj = modelo.objects.filter(pk=mov.objeto_id, eliminado_em__isnull=True).first()
        if obj is None:
            continue
        item = _movimento(mov, u, modulo, obj)
        if item["pode_decidir"] or item["pode_cancelar"]:
            item.update(ecra=ecra, registo_id=obj.pk, registo_titulo=titulo_registo(obj))
            resultado.append(item)
    return Response(resultado)
