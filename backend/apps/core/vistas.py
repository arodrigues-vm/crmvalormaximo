"""Base reutilizável para módulos de registos de negócio (lista, ficha, edição com
controlo de versão, lixeira, histórico, auditoria e permissões por registo)."""

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from apps.configuracao.calculos import calcular_todos
from apps.configuracao.campos import CampoValorLista, opcoes_lista
from apps.configuracao.personalizados import alteracoes as alteracoes_personalizados
from apps.configuracao.personalizados import nomear_alteracoes
from apps.configuracao.personalizados import representar as representar_personalizados
from apps.contas.models import Ambito, Operacao
from apps.contas.permissoes import OPERACAO_POR_ACAO, PermissaoModulo, ambito_efetivo, filtrar, pode_no_registo
from apps.core.auditoria import registar

CAMPOS_IGNORADOS_HISTORICO = {"versao", "atualizado_em", "atualizado_por"}


class InteracaoSerializer(serializers.Serializer):
    tipo = CampoValorLista("tipos_interacao")
    momento = serializers.DateTimeField()
    resumo = serializers.CharField(max_length=4000)


class LigacaoSerializer(serializers.Serializer):
    tipo = CampoValorLista("tipos_ligacao")
    tipo_documento = CampoValorLista("tipos_documento_transacao", allow_null=True, required=False)
    titulo = serializers.CharField(max_length=150)
    url = serializers.URLField(max_length=1000)

    def validate_url(self, valor):
        if not valor.lower().startswith(("https://", "http://")):
            raise serializers.ValidationError("O endereço tem de começar por https://")
        return valor


class PersonalizadosMixin:
    """Campos personalizados (D-44) em qualquer conjunto de vistas de registos."""

    # Ecrã dos campos personalizados e da disposição (D-43/D-44); por omissão, igual ao módulo.
    ecra: str | None = None

    @property
    def ecra_atual(self):
        return self.ecra or self.modulo

    def get_serializer(self, *args, **kwargs):
        classe = self.get_serializer_class()
        if self.action != "list":
            classe = com_personalizados(classe, self.ecra_atual)
        kwargs.setdefault("context", self.get_serializer_context())
        return classe(*args, **kwargs)

    def filter_queryset(self, queryset):
        """Filtros pelos campos acrescentados (D-67), nas listas, no quadro e nas exportações."""
        from apps.configuracao.personalizados import filtrar_personalizados

        qs = super().filter_queryset(queryset)
        if self.action in ("list", "exportar"):
            qs = filtrar_personalizados(self.ecra_atual, qs, self.request.query_params)
        return qs

    def list(self, request, *args, **kwargs):
        """Acrescenta a cada linha os campos marcados «mostrar na lista» (D-67), em `campos_lista`."""
        from apps.configuracao.personalizados import textos_lista

        resposta = super().list(request, *args, **kwargs)
        linhas = resposta.data.get("results") if isinstance(resposta.data, dict) else resposta.data
        if not isinstance(linhas, list) or not linhas or not isinstance(linhas[0], dict) or "id" not in linhas[0]:
            return resposta
        modelo = self.get_queryset().model
        objs = list(modelo.objects.filter(pk__in=[x["id"] for x in linhas]))
        textos = textos_lista(self.ecra_atual, objs, request.user)
        if textos:
            for x in linhas:
                x["campos_lista"] = textos.get(x["id"], {})
        return resposta

    def _personalizados(self, obj=None, criacao=False):
        from apps.configuracao.personalizados import validar_valores

        dados = self.request.data.get("campos_personalizados") if hasattr(self.request.data, "get") else None
        return validar_valores(
            self.ecra_atual, dados, obj.campos_personalizados if obj else {}, self.request.user, criacao
        )


class InteracoesMixin:
    """Diário de contactos de um registo (chamadas, reuniões, WhatsApp…): consultar, registar, corrigir, anular."""

    def _interacoes(self, obj):
        from apps.core.models import Interacao

        ct = ContentType.objects.get_for_model(obj)
        return [
            {
                "id": x.id,
                "tipo": x.tipo_id,
                "tipo_nome": x.tipo.nome,
                "momento": x.momento,
                "resumo": x.resumo,
                "criado_por": x.criado_por.nome,
                "anulada": x.anulada_em is not None,
                "editada_em": x.editada_em,
                "editada_por": x.editada_por.nome if x.editada_por_id else None,
            }
            for x in Interacao.objects.filter(tipo_conteudo=ct, objeto_id=obj.pk).select_related(
                "tipo", "criado_por", "editada_por"
            )
        ]

    @extend_schema(request=InteracaoSerializer)
    @action(detail=True, methods=["get", "post"])
    def interacoes(self, request, pk=None):
        from apps.core.models import Interacao

        obj = self.get_object()
        if request.method == "GET":
            return Response(self._interacoes(obj))
        if not pode_no_registo(request.user, self.modulo, Operacao.EDITAR, obj, campo_partilhas="partilhada_com"):
            raise PermissionDenied(f"Não tem permissão para alterar este {self.nome_registo}.")
        s = InteracaoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        i = Interacao.objects.create(
            tipo_conteudo=ContentType.objects.get_for_model(obj),
            objeto_id=obj.pk,
            criado_por=request.user,
            **s.validated_data,
        )
        registar(
            f"{self.nome_registo}.interacao_registada",
            modulo=self.modulo,
            objeto=obj,
            request=request,
            dados={"interacao": i.pk, "tipo": i.tipo.nome},
        )
        return Response(self._interacoes(obj), status=status.HTTP_201_CREATED)

    @extend_schema(request=InteracaoSerializer)
    @action(detail=True, methods=["patch"], url_path=r"interacoes/(?P<interacao_id>\d+)")
    def editar_interacao(self, request, pk=None, interacao_id=None):
        """Corrige um contacto registado; o texto anterior fica na auditoria (D-42)."""
        from django.utils import timezone

        from apps.core.models import Interacao

        obj = self.get_object()
        i = Interacao.objects.filter(
            pk=interacao_id, tipo_conteudo=ContentType.objects.get_for_model(obj), objeto_id=obj.pk
        ).first()
        if i is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        s = InteracaoSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        antes = {"tipo": i.tipo.nome, "momento": str(i.momento), "resumo": i.resumo}
        for k, v in s.validated_data.items():
            setattr(i, k, v)
        i.editada_em, i.editada_por = timezone.now(), request.user
        i.save()
        depois = {"tipo": i.tipo.nome, "momento": str(i.momento), "resumo": i.resumo}
        registar(f"{self.nome_registo}.interacao_alterada", modulo=self.modulo, objeto=obj, request=request,
                 dados={"interacao": i.pk, "antes": antes, "depois": depois})  # fmt: skip
        return Response(self._interacoes(obj))

    @action(detail=True, methods=["post"], url_path=r"interacoes/(?P<interacao_id>\d+)/anular")
    def anular_interacao(self, request, pk=None, interacao_id=None):
        from django.utils import timezone

        from apps.core.models import Interacao

        obj = self.get_object()
        i = Interacao.objects.filter(
            pk=interacao_id, tipo_conteudo=ContentType.objects.get_for_model(obj), objeto_id=obj.pk
        ).first()
        if i is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if i.anulada_em is None:
            i.anulada_em, i.anulada_por = timezone.now(), request.user
            i.save(update_fields=["anulada_em", "anulada_por"])
            registar(f"{self.nome_registo}.interacao_anulada", modulo=self.modulo, objeto=obj, request=request,
                     dados={"interacao": i.pk})  # fmt: skip
        return Response(self._interacoes(obj))


class ExportarMixin:
    """Ação «exportar» das listas, com os filtros atuais (F4-08, D-58): ?formato=xlsx|csv|pdf&colunas=a,b.
    As permissões de exportação voltam a ser verificadas no pedido e cada exportação fica na auditoria."""

    def queryset_exportacao(self):
        return self.filter_queryset(self.filtros(self.get_queryset()))

    @extend_schema(exclude=True)
    @action(detail=False, methods=["get"])
    def exportar(self, request):
        from apps.relatorios.catalogo import RELATORIOS
        from apps.relatorios.servicos import ficheiro, validar_formato

        if self.ecra_atual not in RELATORIOS:
            return Response(status=status.HTTP_404_NOT_FOUND)
        formato = validar_formato(request.query_params.get("formato", ""))
        colunas = [c for c in (request.query_params.get("colunas") or "").split(",") if c]
        return ficheiro(request.user, self.ecra_atual, {"colunas": colunas}, formato, None, request,
                        qs=self.queryset_exportacao(), origem="lista")  # fmt: skip


QUADRO_MAX = 300


class QuadroMixin:
    """Vista Quadro (D-66/D-68): os mesmos registos, filtros e permissões da lista, agrupados pelos valores de uma
    lista configurável. Mudar de coluna faz-se pela gravação normal do registo (PATCH com a versão) — mesmas
    validações, permissões e auditoria da edição — ou, quando `quadro_acao` está definida, pela ação própria do
    módulo (ex.: «Mudar estado» das transações), que o ecrã abre com confirmação.

    `quadros` = {campo: (chave da lista, nome)}; com mais de um, escolhe-se com `?agrupar=<campo>`."""

    quadros: dict | None = None
    quadro_editavel = True
    quadro_acao: str | None = None

    def _quadros(self):
        if self.quadros:
            return self.quadros
        return {self.campo_quadro: (self.lista_quadro, "Estado")} if self.campo_quadro else {}

    @action(detail=False, methods=["get"])
    def quadro(self, request):
        quadros = self._quadros()
        if not quadros:
            raise NotFound("Este módulo não tem quadro.")
        campo = request.query_params.get("agrupar") or next(iter(quadros))
        if campo not in quadros:
            raise serializers.ValidationError({"agrupar": "Agrupamento inválido."})
        lista, _ = quadros[campo]
        self.action = "list"  # mesmos filtros e serializador da lista
        qs = self.filter_queryset(self.get_queryset())
        modelo = qs.model
        total = qs.count()
        objs = list(qs[:QUADRO_MAX])
        editaveis = set()
        if self.quadro_editavel:
            base = modelo.objects.filter(pk__in=[o.pk for o in objs])
            editaveis = set(
                filtrar(request.user, self.modulo, Operacao.EDITAR, base, campo_partilhas="partilhada_com").values_list(
                    "pk", flat=True
                )
            )
        dados = self.get_serializer(objs, many=True).data
        for d, o in zip(dados, objs, strict=True):
            d["quadro_coluna"] = getattr(o, f"{campo}_id")
            d["versao"] = o.versao
            d["quadro_editavel"] = o.pk in editaveis
        return Response(
            {
                "total": total,
                "limite": QUADRO_MAX,
                "campo": campo,
                "agrupamentos": [{"valor": k, "nome": v[1]} for k, v in quadros.items()],
                "editavel": self.quadro_editavel,
                "acao": self.quadro_acao,
                "colunas": opcoes_lista(lista),
                "registos": dados,
            }
        )


class RegistoViewSet(
    QuadroMixin,
    InteracoesMixin,
    ExportarMixin,
    PersonalizadosMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    modulo: str
    modelo = None
    nome_registo = "registo"  # usado nas mensagens ("Este imóvel foi alterado…")
    campos_auditados: list[str] = []
    permission_classes = [PermissaoModulo]
    operacoes_extra = {
        "restaurar": Operacao.RESTAURAR,
        "lixeira": Operacao.RESTAURAR,
        "historico": Operacao.CONSULTAR,
        "opcoes": Operacao.CONSULTAR,
        "ligacoes": Operacao.CONSULTAR,
        "remover_ligacao": Operacao.EDITAR,
        "interacoes": Operacao.CONSULTAR,
        "anular_interacao": Operacao.EDITAR,
        "editar_interacao": Operacao.EDITAR,
        "exportar": Operacao.EXPORTAR,
        "quadro": Operacao.CONSULTAR,
    }

    # Quadro (Kanban, F2-04, D-66): campo de lista que dá as colunas; None = o módulo não tem quadro.
    campo_quadro: str | None = None
    lista_quadro: str | None = None
    # False quando o estado só muda por uma ação própria com regras e efeitos (ex.: Transações).
    quadro_editavel = True

    # Subclasses: base_queryset() e filtros(qs)
    def base_queryset(self):
        return self.modelo.objects.all()

    def filtros(self, qs):
        return qs

    def operacao_atual(self):
        return self.operacoes_extra.get(self.action) or OPERACAO_POR_ACAO.get(self.action, Operacao.CONSULTAR)

    def get_queryset(self):
        qs = self.base_queryset()
        qs = qs.na_lixeira() if self.action in ("lixeira", "restaurar") else qs.ativos()
        qs = filtrar(self.request.user, self.modulo, self.operacao_atual(), qs, campo_partilhas="partilhada_com")
        return self.filtros(qs) if self.action == "list" else qs

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["acoes"] = AcoesPorRegisto(self.request.user, self.modulo, self.modelo)
        return ctx

    def recarregar(self, obj):
        return self.base_queryset().get(pk=obj.pk)

    def _fotografia(self, obj):
        return {c: None if getattr(obj, c) is None else str(getattr(obj, c)) for c in self.campos_auditados}

    def validar_responsavel(self, novo, atual=None):
        """Atribuir a outro utilizador é uma transferência: exige permissão e âmbito."""
        u = self.request.user
        if novo is None or novo == (atual or u):
            return
        ambito = ambito_efetivo(u, self.modulo, Operacao.TRANSFERIR)
        permitido = ambito == Ambito.TODOS or (
            ambito == Ambito.EQUIPA and u.equipa_id and novo.equipa_id == u.equipa_id
        )
        if not permitido:
            raise PermissionDenied(f"Não tem permissão para atribuir este {self.nome_registo} a outro utilizador.")

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        self.validar_responsavel(s.validated_data.get("responsavel"))
        personalizados = self._personalizados(criacao=True)
        obj = s.save(
            responsavel=s.validated_data.get("responsavel") or request.user,
            criado_por=request.user,
            atualizado_por=request.user,
            campos_personalizados=personalizados,
        )
        registar(f"{self.nome_registo}.criado", modulo=self.modulo, objeto=obj, request=request)
        return Response(self.get_serializer(self.recarregar(obj)).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        parcial = kwargs.pop("partial", False)
        with transaction.atomic():
            obj = self.get_object()
            obj = type(obj).objects.select_for_update().get(pk=obj.pk)
            versao = request.data.get("versao")
            if versao is None:
                raise serializers.ValidationError({"versao": "Campo obrigatório."})
            if int(versao) != obj.versao:
                return Response(
                    {
                        "detail": f"Este {self.nome_registo} foi alterado por outra pessoa entretanto. "
                        "Recarregue a ficha antes de gravar.",
                        "codigo": "conflito_versao",
                    },
                    status=status.HTTP_409_CONFLICT,
                )
            s = self.get_serializer(obj, data=request.data, partial=parcial)
            s.is_valid(raise_exception=True)
            responsavel_antes = obj.responsavel
            self.validar_responsavel(s.validated_data.get("responsavel"), atual=responsavel_antes)
            personalizados = self._personalizados(obj)
            antes = self._fotografia(obj)
            cp_antes = dict(obj.campos_personalizados or {})
            obj = s.save(atualizado_por=request.user, campos_personalizados=personalizados)
            depois = self._fotografia(obj)
            alteracoes = {c: [antes[c], depois[c]] for c in self.campos_auditados if antes[c] != depois[c]}
            if cp_antes != personalizados:
                alteracoes["campos_personalizados"] = [cp_antes, personalizados]
            registar(f"{self.nome_registo}.alterado", modulo=self.modulo, objeto=obj, request=request, dados=alteracoes)
            if obj.responsavel != responsavel_antes:
                from apps.core.titularidade import registar_edicao

                registar_edicao(request, obj, self.modulo, responsavel_antes)
                registar(
                    f"{self.nome_registo}.transferido",
                    modulo=self.modulo,
                    objeto=obj,
                    request=request,
                    dados={"de": responsavel_antes.pk, "para": obj.responsavel.pk},
                )
        return Response(self.get_serializer(self.recarregar(obj)).data)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.enviar_para_lixeira(request.user)
        registar(f"{self.nome_registo}.lixeira", modulo=self.modulo, objeto=obj, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["get"])
    def lixeira(self, request):
        return super().list(request)

    @action(detail=True, methods=["post"])
    def restaurar(self, request, pk=None):
        obj = self.get_object()
        obj.restaurar(request.user)
        registar(f"{self.nome_registo}.restaurado", modulo=self.modulo, objeto=obj, request=request)
        return Response(self.get_serializer(self.recarregar(obj)).data)

    @action(detail=True, methods=["get"])
    def historico(self, request, pk=None):
        obj = self.get_object()
        resultado = []
        for h in obj.historico.select_related("history_user").order_by("-history_date")[:100]:
            alteracoes = []
            if h.prev_record:
                alteracoes = []
                for c in h.diff_against(h.prev_record).changes:
                    if c.field in CAMPOS_IGNORADOS_HISTORICO:
                        continue
                    alteracoes.append(
                        {
                            "campo": c.field,
                            "antes": valor_legivel(self.modelo, c.field, c.old),
                            "depois": valor_legivel(self.modelo, c.field, c.new),
                        }
                    )
                # Campos personalizados (não editáveis no modelo, por isso comparados aqui).
                alteracoes += alteracoes_personalizados(
                    self.ecra_atual, h.prev_record.campos_personalizados, h.campos_personalizados
                )
            resultado.append(
                {
                    "momento": h.history_date,
                    "tipo": {"+": "criação", "~": "alteração", "-": "eliminação"}[h.history_type],
                    "utilizador": h.history_user.nome if h.history_user else None,
                    "alteracoes": alteracoes,
                }
            )
        return Response(nomear_alteracoes(self.ecra_atual, resultado))

    # Ligações externas (pastas do OneDrive, etc.) -------------------------------------

    def _ligacoes(self, obj):
        from apps.core.models import LigacaoExterna

        ct = ContentType.objects.get_for_model(obj)
        return [
            {
                "id": x.id,
                "tipo": x.tipo_id,
                "tipo_nome": x.tipo.nome,
                "tipo_documento": x.tipo_documento_id,
                "tipo_documento_nome": x.tipo_documento.nome if x.tipo_documento_id else None,
                "titulo": x.titulo,
                "url": x.url,
            }
            for x in LigacaoExterna.objects.filter(tipo_conteudo=ct, objeto_id=obj.pk).select_related(
                "tipo", "tipo_documento"
            )
        ]

    @extend_schema(request=LigacaoSerializer)
    @action(detail=True, methods=["get", "post"])
    def ligacoes(self, request, pk=None):
        from apps.core.models import LigacaoExterna

        obj = self.get_object()
        if request.method == "GET":
            return Response(self._ligacoes(obj))
        if not pode_no_registo(request.user, self.modulo, Operacao.EDITAR, obj, campo_partilhas="partilhada_com"):
            raise PermissionDenied(f"Não tem permissão para alterar este {self.nome_registo}.")
        s = LigacaoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        lig = LigacaoExterna.objects.create(
            tipo_conteudo=ContentType.objects.get_for_model(obj),
            objeto_id=obj.pk,
            criado_por=request.user,
            **s.validated_data,
        )
        registar(
            f"{self.nome_registo}.ligacao_criada",
            modulo=self.modulo,
            objeto=obj,
            request=request,
            dados={"ligacao": lig.pk, "titulo": lig.titulo, "url": lig.url},
        )
        return Response(self._ligacoes(obj), status=status.HTTP_201_CREATED)

    @extend_schema(request=LigacaoSerializer)
    @action(detail=True, methods=["patch", "delete"], url_path=r"ligacoes/(?P<ligacao_id>\d+)")
    def remover_ligacao(self, request, pk=None, ligacao_id=None):
        """PATCH corrige a ligação (tipo, título, endereço); DELETE remove-a. Ambos auditados (D-42)."""
        from apps.core.models import LigacaoExterna

        obj = self.get_object()
        lig = LigacaoExterna.objects.filter(
            pk=ligacao_id, tipo_conteudo=ContentType.objects.get_for_model(obj), objeto_id=obj.pk
        ).first()
        if lig is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if request.method == "PATCH":
            s = LigacaoSerializer(data=request.data, partial=True)
            s.is_valid(raise_exception=True)
            antes = {"tipo": lig.tipo.nome, "titulo": lig.titulo, "url": lig.url}
            for k, v in s.validated_data.items():
                setattr(lig, k, v)
            lig.save()
            depois = {"tipo": lig.tipo.nome, "titulo": lig.titulo, "url": lig.url}
            registar(f"{self.nome_registo}.ligacao_alterada", modulo=self.modulo, objeto=obj, request=request,
                     dados={"ligacao": lig.pk, "antes": antes, "depois": depois})  # fmt: skip
            return Response(self._ligacoes(obj))
        dados = {"ligacao": lig.pk, "titulo": lig.titulo, "url": lig.url}
        lig.delete()
        registar(f"{self.nome_registo}.ligacao_removida", modulo=self.modulo, objeto=obj, request=request, dados=dados)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def permissoes_gerais(self, request) -> dict:
        u = request.user
        return {
            "pode_criar": ambito_efetivo(u, self.modulo, Operacao.CRIAR) != Ambito.NENHUM,
            "pode_transferir": ambito_efetivo(u, self.modulo, Operacao.TRANSFERIR) != Ambito.NENHUM,
            "pode_restaurar": ambito_efetivo(u, self.modulo, Operacao.RESTAURAR) != Ambito.NENHUM,
        }


def _texto(v):
    return None if v is None else str(v)


def valor_legivel(modelo, campo: str, valor):
    """Para campos de relação, mostra o nome do registo em vez do identificador."""
    if valor is None:
        return None
    try:
        f = modelo._meta.get_field(campo)
    except Exception:  # noqa: BLE001
        return str(valor)
    if f.is_relation and f.related_model is not None:
        rel = f.related_model._default_manager.filter(pk=valor).first()
        return str(rel) if rel is not None else str(valor)
    if getattr(f, "choices", None):
        return dict(f.choices).get(valor, str(valor))
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    return str(valor)


class AcoesPorRegisto(dict):
    """Ações permitidas por registo, calculadas no servidor (a interface só as reflete)."""

    def __init__(self, utilizador, modulo, modelo):
        super().__init__()
        self.u, self.modulo, self.modelo = utilizador, modulo, modelo

    def get(self, pk, default=None):
        if pk not in self:
            obj = self.modelo.objects.get(pk=pk)
            kw = {"campo_partilhas": "partilhada_com"}
            self[pk] = {
                op: pode_no_registo(self.u, self.modulo, op, obj, **kw)
                for op in (Operacao.EDITAR, Operacao.ELIMINAR, Operacao.TRANSFERIR, Operacao.APROVAR)
            }
        return super().get(pk, default)


_CLASSES_COM_PERSONALIZADOS: dict = {}


def com_personalizados(base, ecra):
    """Acrescenta à resposta de um registo os valores dos campos personalizados e os nomes legíveis (D-44)."""
    if not (isinstance(base, type) and issubclass(base, serializers.BaseSerializer)):
        return base
    chave = (base, ecra)
    if chave not in _CLASSES_COM_PERSONALIZADOS:

        def to_representation(self, instance):
            dados = super(nova, self).to_representation(instance)
            if hasattr(instance, "campos_personalizados") and isinstance(dados, dict):
                pedido = self.context.get("request")
                valores = instance.campos_personalizados or {}
                calculados = calcular_todos(ecra, instance)
                dados["campos_personalizados"] = {**valores, **calculados} if calculados else valores
                dados["campos_personalizados_nomes"] = (
                    representar_personalizados(ecra, valores, pedido.user) if pedido else {}
                )
            return dados

        nova = type(base.__name__, (base,), {"to_representation": to_representation, "__module__": base.__module__})
        _CLASSES_COM_PERSONALIZADOS[chave] = nova
    return _CLASSES_COM_PERSONALIZADOS[chave]
