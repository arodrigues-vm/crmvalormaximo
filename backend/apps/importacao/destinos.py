"""Destinos da importação: que campos se podem preencher, como se converte o texto do ficheiro e como se ligam os
registos entre módulos.

- O catálogo de campos vem dos próprios serializers dos módulos (as mesmas regras do ecrã), mais os campos
  acrescentados (D-44) e alguns campos especiais (telefones, proprietários, entidade/imóvel ligados, id externo).
- **Nunca** se importa consentimento de marketing (Q08): esses campos não estão no catálogo.
- Ligações entre módulos (preservar relações): uma coluna pode indicar a entidade/imóvel pelo **id externo** dado
  num lote anterior, pela referência do CRM (ENT-…, IMO-…), pelo NIF ou pelo email.
"""

import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.utils.module_loading import import_string
from rest_framework import serializers

from apps.configuracao.campos import CampoValorLista
from apps.configuracao.models import ValorLista

CONFIG = {
    "entidades": {
        "viewset": "apps.entidades.views.EntidadeViewSet",
        "serializer": "apps.entidades.serializers.EntidadeSerializer",
        "modelo": "apps.entidades.models.Entidade",
        "ecra": "entidades",
        "especiais": {
            "telefone_1": "Telefone 1 (principal)",
            "telefone_2": "Telefone 2",
            "telefone_3": "Telefone 3",
        },
    },
    "imoveis": {
        "viewset": "apps.imoveis.views.ImovelViewSet",
        "serializer": "apps.imoveis.serializers.ImovelSerializer",
        "modelo": "apps.imoveis.models.Imovel",
        "ecra": "imoveis",
        "especiais": {
            "proprietario_1": "Proprietário 1 (id externo, referência, NIF ou email)",
            "proprietario_2": "Proprietário 2 (id externo, referência, NIF ou email)",
        },
    },
    "oportunidades": {
        "viewset": "apps.oportunidades.views.OportunidadeViewSet",
        "serializer": "apps.oportunidades.serializers.OportunidadeSerializer",
        "modelo": "apps.oportunidades.models.Oportunidade",
        "ecra": "oportunidades",
        "especiais": {
            "entidade": "Proprietário (id externo, referência, NIF ou email)",
            "imovel": "Imóvel (id externo ou referência)",
        },
    },
    "procuras": {
        "viewset": "apps.procuras.views.ProcuraViewSet",
        "serializer": "apps.procuras.serializers.ProcuraSerializer",
        "modelo": "apps.procuras.models.Procura",
        "ecra": "procuras",
        "especiais": {"entidade": "Cliente (id externo, referência, NIF ou email)"},
    },
    # D-76: CMI, visitas e propostas. As partes do CMI vêm dos proprietários do imóvel (D-35), como no ecrã.
    "angariacoes": {
        "viewset": "apps.angariacoes.views.AngariacaoViewSet",
        "serializer": "apps.angariacoes.serializers.AngariacaoSerializer",
        "modelo": "apps.angariacoes.models.Angariacao",
        "ecra": "angariacoes",
        "especiais": {"imovel": "Imóvel (id externo ou referência IMO-…)"},
        "obrigatorios": {"imovel"},
    },
    "visitas": {
        "viewset": "apps.visitas.views.VisitaViewSet",
        "serializer": "apps.visitas.serializers.VisitaSerializer",
        "modelo": "apps.visitas.models.Visita",
        "ecra": "visitas",
        "especiais": {
            "entidade": "Cliente que visitou (id externo, referência, NIF ou email)",
            "imovel": "Imóvel (id externo ou referência IMO-…)",
        },
    },
    "propostas": {
        "viewset": "apps.propostas.views.PropostaViewSet",
        "serializer": "apps.propostas.serializers.PropostaSerializer",
        "modelo": "apps.propostas.models.Proposta",
        "ecra": "propostas",
        "especiais": {
            "entidade": "Comprador (id externo, referência, NIF ou email)",
            "imovel": "Imóvel (id externo ou referência IMO-…)",
            "ronda_valor": "Valor da proposta (€)",
            "ronda_data": "Data da proposta",
            "ronda_autor": "Proposta feita por (Comprador ou Proprietário)",
            "ronda_condicoes": "Condições da proposta",
        },
        "obrigatorios": {"entidade", "ronda_valor"},
    },
}

# Tipo dos campos especiais (os que não vêm do serializer).
TIPOS_ESPECIAIS = {
    "imovel": {"tipo": "imovel"},
    "entidade": {"tipo": "entidade"},
    "ronda_valor": {"tipo": "decimal"},
    "ronda_data": {"tipo": "data"},
    "ronda_autor": {"tipo": "escolha", "opcoes": {"comprador": "Comprador", "proprietario": "Proprietário"}},
    "ronda_condicoes": {"tipo": "texto"},
}

# Nunca importáveis: consentimentos (Q08), controlo interno e ligações por número interno.
EXCLUIDOS = {
    "id", "versao", "referencia", "confirmar_duplicado", "consentimento_marketing", "consentimento_marketing_em",
    "eliminado_em", "campos_personalizados", "partilhada_com", "duplicado_de", "acoes", "freguesia", "concelho",
    "telefones",    "proprietarios", "quem_recomendou", "imovel_contacto", "agente_responsavel", "entidade", "imovel",
    "intervenientes", "participantes", "ronda_inicial", "visita", "acompanhantes", "procura",
}  # fmt: skip

# Nomes de colunas comuns (inclui a exportação do Outlook em português e em inglês).
ALIASES = {
    "id_externo": ["id", "id externo", "codigo", "codigo cliente", "n cliente", "numero de cliente", "ref",
                   "ref externa"],
    "nome": ["nome proprio", "primeiro nome", "first name", "given name"],
    "apelido": ["apelido", "ultimo nome", "last name", "surname", "family name", "sobrenome"],
    "email": ["email", "e-mail", "e mail", "correio eletronico", "endereco de correio eletronico", "e-mail address",
              "endereco de e-mail", "email address"],
    "telefone_1": ["telemovel", "mobile phone", "telefone", "telefone principal", "primary phone", "phone", "movel"],
    "telefone_2": ["telefone da empresa", "business phone", "telefone do emprego", "telefone trabalho"],
    "telefone_3": ["telefone de casa", "home phone", "telefone residencial", "telefone fixo"],
    "empresa": ["empresa", "company", "organizacao"],
    "cargo": ["cargo", "job title", "funcao", "titulo profissional"],
    "nif": ["nif", "contribuinte", "numero de contribuinte", "n contribuinte"],
    "data_nascimento": ["data de nascimento", "birthday", "aniversario", "nascimento"],
    "rua": ["morada", "rua", "home street", "business street", "endereco", "rua da residencia"],
    "codigo_postal": ["codigo postal", "cp", "home postal code", "business postal code", "codigo postal da residencia"],
    "localidade": ["localidade", "cidade", "home city", "business city", "cidade da residencia"],
    "observacoes": ["notas", "notes", "observacoes", "obs"],
    "responsavel": ["responsavel", "consultor", "angariador", "comercial"],
    "preco": ["preco", "valor", "preco de venda", "preco pedido"],
    "proprietario_1": ["proprietario", "dono", "nif do proprietario", "proprietario 1"],
    "proprietario_2": ["proprietario 2", "coproprietario"],
    "entidade": ["proprietario", "cliente", "entidade", "nif do cliente", "id do cliente"],
    "imovel": ["imovel", "referencia do imovel", "id do imovel"],
}  # fmt: skip


def norm(t) -> str:
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _rotulo(modelo, nome, campo) -> str:
    try:
        v = str(modelo._meta.get_field(nome).verbose_name)
    except Exception:  # noqa: BLE001 — campo só do serializer
        v = campo.label or nome.replace("_", " ")
    return v[:1].upper() + v[1:]


def _tipo(campo) -> dict | None:
    if isinstance(campo, serializers.ManyRelatedField) and isinstance(campo.child_relation, CampoValorLista):
        return {"tipo": "lista_multipla", "lista": campo.child_relation.chave}
    if isinstance(campo, CampoValorLista):
        return {"tipo": "lista", "lista": campo.chave}
    if isinstance(campo, serializers.ChoiceField):
        return {"tipo": "escolha", "opcoes": {str(k): str(v) for k, v in campo.choices.items()}}
    if isinstance(campo, serializers.BooleanField):
        return {"tipo": "sim_nao"}
    if isinstance(campo, serializers.DecimalField | serializers.FloatField):
        return {"tipo": "decimal"}
    if isinstance(campo, serializers.IntegerField):
        return {"tipo": "inteiro"}
    if isinstance(campo, serializers.DateTimeField):
        return {"tipo": "data_hora"}
    if isinstance(campo, serializers.DateField):
        return {"tipo": "data"}
    if isinstance(campo, serializers.CharField):  # inclui Email e URL
        return {"tipo": "texto"}
    return None


def catalogo(destino: str) -> list[dict]:
    """Campos que se podem preencher no destino: [{"campo", "nome", "tipo", ...}]."""
    from apps.configuracao.models import CampoPersonalizado

    cfg = CONFIG[destino]
    modelo = import_string(cfg["modelo"])
    ser = import_string(cfg["serializer"])()
    saida = [{"campo": "id_externo", "nome": "Id externo (para ligar registos noutros lotes)", "tipo": "chave"}]
    for nome, campo in ser.fields.items():
        if campo.read_only or nome in EXCLUIDOS:
            continue
        if nome == "responsavel":
            saida.append({"campo": nome, "nome": "Responsável (nome ou email do utilizador)", "tipo": "utilizador"})
            continue
        if isinstance(campo, serializers.PrimaryKeyRelatedField) and not isinstance(campo, CampoValorLista):
            continue
        t = _tipo(campo)
        if t:
            saida.append({"campo": nome, "nome": _rotulo(modelo, nome, campo), "obrigatorio": campo.required, **t})
    obrigatorios = cfg.get("obrigatorios", {"entidade"})
    for k, nome in cfg["especiais"].items():
        t = {"tipo": "telefone"} if k.startswith("telefone") else TIPOS_ESPECIAIS.get(k, {"tipo": "entidade"})
        saida.append({"campo": k, "nome": nome, **t, "obrigatorio": k in obrigatorios})
    for c in CampoPersonalizado.objects.filter(ecra=cfg["ecra"], ativo=True).select_related("lista"):
        if c.tipo in ("relacao", "relacao_multipla"):
            continue
        saida.append({"campo": f"cp:{c.chave}", "nome": f"{c.nome} (campo acrescentado)", "tipo": f"cp_{c.tipo}",
                      "lista": c.lista.chave if c.lista_id else None, "obrigatorio": c.obrigatorio})  # fmt: skip
    return saida


def sugerir(destino: str, cabecalhos: list[str]) -> dict:
    """Sugestão de mapeamento pelos nomes das colunas (rótulos dos campos e nomes comuns, incl. Outlook)."""
    campos = catalogo(destino)
    por_nome = {norm(c["nome"]): c["campo"] for c in campos}
    por_nome.update({norm(c["campo"].replace("_", " ")): c["campo"] for c in campos})
    validos = {c["campo"] for c in campos}
    usados, saida = set(), {}
    for i, h in enumerate(cabecalhos):
        n = norm(h)
        campo = por_nome.get(n)
        if not campo:
            campo = next((k for k, lst in ALIASES.items() if k in validos and n in {norm(x) for x in lst}), None)
        if campo and campo not in usados:
            usados.add(campo)
            saida[str(i)] = campo
    return saida


# Conversão do texto do ficheiro -------------------------------------------------------------------------------------


class ErroValor(ValueError):
    pass


def _numero(t: str) -> Decimal:
    s = re.sub(r"[^\d,.\-]", "", t)
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return Decimal(s)
    except InvalidOperation as e:
        raise ErroValor(f"«{t}» não é um número.") from e


def _data(t: str) -> date:
    t = t.strip()
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(t, f).date()
        except ValueError:
            continue
    raise ErroValor(f"«{t}» não é uma data (use dd/mm/aaaa).")


SIM = {"sim", "s", "yes", "y", "true", "1", "x", "verdadeiro"}
NAO = {"nao", "n", "no", "false", "0", "falso"}


def _sim_nao(t: str) -> bool:
    n = norm(t)
    if n in SIM:
        return True
    if n in NAO:
        return False
    raise ErroValor(f"«{t}» não é Sim/Não.")


class Conversor:
    """Converte texto → valor do serializer. Guarda caches por lote (listas, utilizadores)."""

    def __init__(self, destino: str):
        self.campos = {c["campo"]: c for c in catalogo(destino)}
        self._listas: dict[str, dict] = {}
        self._utilizadores = None

    def _lista(self, chave: str) -> dict:
        if chave not in self._listas:
            self._listas[chave] = {
                norm(v.nome): v.pk for v in ValorLista.objects.filter(lista__chave=chave, ativo=True)
            }
        return self._listas[chave]

    def _valor_lista(self, chave: str, t: str) -> int:
        pk = self._lista(chave).get(norm(t))
        if pk is None:
            from apps.configuracao.models import Lista

            nome = Lista.objects.filter(chave=chave).values_list("nome", flat=True).first() or chave
            raise ErroValor(f"«{t}» não existe na lista «{nome}» (acrescente-o em Configurações → Listas de valores "
                            f"ou corrija o ficheiro).")  # fmt: skip
        return pk

    def _utilizador(self, t: str) -> int:
        from apps.contas.models import Utilizador

        if self._utilizadores is None:
            self._utilizadores = {}
            for u in Utilizador.objects.filter(is_active=True):
                self._utilizadores[norm(u.nome)] = u.pk
                self._utilizadores[norm(u.email)] = u.pk
        pk = self._utilizadores.get(norm(t))
        if pk is None:
            raise ErroValor(f"Utilizador «{t}» não encontrado (use o nome ou o email de um utilizador ativo).")
        return pk

    def converter(self, campo: str, t: str):
        c = self.campos[campo]
        tipo = c["tipo"].removeprefix("cp_")
        if tipo in ("texto", "texto_longo", "email", "url", "telefone", "chave", "entidade", "imovel"):
            return t
        if tipo == "lista":
            return self._valor_lista(c["lista"], t)
        if tipo == "lista_multipla":
            return [self._valor_lista(c["lista"], p) for p in re.split(r"[;,|/]", t) if p.strip()]
        if tipo == "escolha":
            for k, nome in c["opcoes"].items():
                if norm(t) in (norm(k), norm(nome)):
                    return k
            raise ErroValor(f"«{t}» não é uma opção válida ({', '.join(c['opcoes'].values())}).")
        if tipo == "sim_nao":
            return _sim_nao(t)
        if tipo in ("decimal", "moeda"):
            return str(_numero(t))
        if tipo == "inteiro":
            n = _numero(t)
            if n != n.to_integral_value():
                raise ErroValor(f"«{t}» não é um número inteiro.")
            return int(n)
        if tipo == "data":
            return _data(t).isoformat()
        if tipo == "data_hora":
            return datetime.combine(_data(t), datetime.min.time()).isoformat()
        if tipo == "utilizador":
            return self._utilizador(t)
        raise ErroValor(f"Tipo de campo não suportado: {tipo}.")


# Ligações entre módulos --------------------------------------------------------------------------------------------


def resolver(tipo: str, t: str) -> int:
    """Entidade ou imóvel indicado no ficheiro → id. Ordem: id externo (lotes anteriores) → referência → NIF → email."""
    from apps.entidades.models import Entidade
    from apps.imoveis.models import Imovel

    from .models import Linha

    destino, modelo = ("entidades", Entidade) if tipo == "entidade" else ("imoveis", Imovel)
    anteriores = Linha.objects.filter(lote__destino=destino, lote__eliminado_em__isnull=True,
                                      chave_externa=t.strip(), registo_id__isnull=False)  # fmt: skip
    ext = anteriores.order_by("-id").values_list("registo_id", flat=True).first()
    if ext and modelo.objects.ativos().filter(pk=ext).exists():
        return ext
    qs = modelo.objects.ativos()
    r = qs.filter(referencia=t.strip().upper()).values_list("pk", flat=True).first()
    if r:
        return r
    if tipo == "entidade":
        nif = "".join(t.split()).upper()
        por_nif = list(qs.filter(nif=nif).values_list("pk", flat=True)[:2]) if nif else []
        por_email = list(qs.filter(email=t.strip().lower()).values_list("pk", flat=True)[:2]) if "@" in t else []
        achados = por_nif or por_email
        if len(achados) == 1:
            return achados[0]
        if len(achados) > 1:
            raise ErroValor(f"«{t}» corresponde a várias entidades: use a referência (ENT-…).")
        raise ErroValor(f"Entidade «{t}» não encontrada (id externo, referência, NIF ou email).")
    raise ErroValor(f"Imóvel «{t}» não encontrado (id externo ou referência IMO-…).")


def _tipo_telefone(numero: str) -> str:
    digitos = re.sub(r"\D", "", numero)
    digitos = digitos[3:] if digitos.startswith("351") and len(digitos) == 12 else digitos
    return "movel" if digitos.startswith("9") else "fixo" if digitos.startswith("2") else "outro"


def montar(destino: str, conversor: Conversor, valores: dict[str, str]) -> tuple[dict, str, list[str]]:
    """{campo: texto} → (dados para o serializer, id externo, erros)."""
    dados, erros, cps, telefones, proprietarios, ronda = {}, [], {}, [], [], {}
    externo = ""
    for campo, texto in valores.items():
        if not texto:
            continue
        nome = conversor.campos[campo]["nome"]
        try:
            v = conversor.converter(campo, texto)
            if campo == "id_externo":
                externo = v[:120]
            elif campo.startswith("telefone_"):
                telefones.append({"numero": v, "regiao": "PT", "tipo": _tipo_telefone(v),
                                  "principal": not telefones})  # fmt: skip
            elif campo.startswith("proprietario_"):
                proprietarios.append({"entidade": resolver("entidade", v)})
            elif campo in ("entidade", "imovel"):
                dados[campo] = resolver(campo, v)
            elif campo.startswith("ronda_"):
                ronda[campo.removeprefix("ronda_")] = v
            elif campo.startswith("cp:"):
                cps[campo[3:]] = v
            else:
                dados[campo] = v
        except ErroValor as e:
            erros.append(f"{nome}: {e}")
    if telefones:
        dados["telefones"] = telefones
    if proprietarios:
        dados["proprietarios"] = proprietarios
    if cps:
        dados["campos_personalizados"] = cps
    if ronda:  # 1.ª ronda da proposta (valor e condições), como no ecrã
        dados["ronda_inicial"] = {"autor": "comprador", **ronda}
    return dados, externo, erros
