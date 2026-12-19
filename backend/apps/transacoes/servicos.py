"""Estados da transação e efeitos sugeridos (F3-06, Q14, AT-09).

O CRM só **propõe** efeitos sobre o Imóvel e o CMI; aplica apenas os que o utilizador confirmar e regista-os
na transação (com o valor anterior) para os poder desfazer, também com confirmação, se a transação for reaberta.
Nunca há cascatas: outras propostas, visitas, procuras e tarefas não são tocadas.
"""

from django.utils import timezone
from rest_framework import serializers

from apps.angariacoes.models import Angariacao
from apps.angariacoes.servicos import conflitos, descrever_conflitos
from apps.configuracao.models import ValorLista
from apps.contas.models import Operacao
from apps.contas.permissoes import pode_no_registo
from apps.core.auditoria import registar

FINAIS = ("concluida", "cancelada")
SO_VENDA = ("cpcv", "escritura")


def _estado_imovel_final(t):
    """Estado de comercialização a propor ao concluir: «Vendido» ou «Arrendado» (pelo nome, na lista)."""
    nome = "Arrendado" if t.arrendamento else "Vendido"
    return ValorLista.objects.filter(lista__chave="estados_comercializacao", nome=nome, ativo=True).first()


def efeitos_propostos(t, nova_categoria: str, utilizador) -> list[dict]:
    """Lista de efeitos que o utilizador pode confirmar, para a mudança para `nova_categoria`."""
    efeitos = []
    atual = t.estado.categoria if t.estado else "preparacao"
    if nova_categoria == "concluida":
        i = t.imovel
        alvo = _estado_imovel_final(t)
        if (
            i
            and alvo
            and i.estado_comercializacao_id != alvo.pk
            and pode_no_registo(utilizador, "imoveis", Operacao.EDITAR, i, campo_partilhas="partilhada_com")
        ):
            efeitos.append(
                {
                    "chave": "imovel_estado",
                    "descricao": f"Imóvel {i.referencia}: estado de comercialização passa a «{alvo.nome}».",
                    "antes": i.estado_comercializacao.nome if i.estado_comercializacao else None,
                    "depois": alvo.nome,
                }
            )
        c = t.angariacao
        if (
            c
            and c.situacao == Angariacao.Situacao.EM_CURSO
            and pode_no_registo(utilizador, "angariacoes", Operacao.EDITAR, c, campo_partilhas="partilhada_com")
        ):
            efeitos.append(
                {
                    "chave": "cmi_concluir",
                    "descricao": f"CMI {c.referencia}: passa a «Concluída (negócio realizado)».",
                    "antes": c.get_situacao_display(),
                    "depois": Angariacao.Situacao.CONCLUIDA.label,
                }
            )
        # D-50: tarefas de pós-venda a partir dos modelos (só as confirmadas são criadas).
        from apps.tarefas.servicos import modelos_por_usar, pode_criar

        if pode_criar(utilizador):
            marco = "assinatura do contrato" if t.arrendamento else "escritura"
            for m in modelos_por_usar(t):
                efeitos.append(
                    {
                        "chave": f"tarefa_{m.pk}",
                        "descricao": f"Criar a tarefa de pós-venda «{m.nome}» "
                        f"(prazo: {m.dias_apos} dias depois da {marco}).",
                        "antes": None,
                        "depois": m.nome,
                    }
                )
    elif atual in FINAIS and nova_categoria not in FINAIS:
        # Reabrir: propõe desfazer o que foi aplicado ao concluir.
        efeitos += efeitos_a_desfazer(t)
    return efeitos


def efeitos_a_desfazer(t) -> list[dict]:
    """Alterações feitas ao imóvel e ao CMI ao concluir que ainda não foram desfeitas (reabrir ou eliminar)."""
    return [
        {
            "chave": f"desfazer_{e['chave']}",
            "descricao": f"Desfazer: {e['descricao']} (volta a «{e.get('antes') or '—'}»).",
            "antes": e.get("depois"),
            "depois": e.get("antes"),
        }
        for e in t.efeitos_aplicados
        if not e.get("revertido") and not e["chave"].startswith("tarefa_")
    ]


def validar_datas_proposta(proposta, datas):
    """D-88 (incidente 16): as datas do CPCV e da escritura, efetivas ou previstas, nunca podem ser anteriores à data
    de aceitação da proposta (nas propostas antigas sem ela, à da última proposta/contraproposta)."""
    base = proposta.data_base_transacao if proposta else None
    if base is None:
        return
    nomes = {"data_cpcv": "do CPCV", "data_escritura": "da escritura", "data_cpcv_prevista": "prevista do CPCV",
             "data_escritura_prevista": "prevista da escritura"}  # fmt: skip
    for campo, nome in nomes.items():
        if datas.get(campo) and datas[campo] < base:
            raise serializers.ValidationError(
                {campo: f"A data {nome} não pode ser anterior à aceitação da proposta ({base:%d/%m/%Y})."}
            )


# D-88: dados da proposta que a transação copia ao ser gerada (chave → campos da transação e da última
# proposta/contraproposta). Se a proposta for corrigida depois, o CRM propõe atualizar a transação (com confirmação).
DADOS_DA_PROPOSTA = {
    "valor": ("Valor acordado", ("valor",), ("valor",)),
    "sinal": ("Sinal", ("sinal_valor", "sinal_unidade"), ("sinal_valor", "sinal_unidade")),
    "data_cpcv_prevista": ("Data prevista do CPCV", ("data_cpcv_prevista",), ("data_cpcv",)),
    "data_escritura_prevista": ("Data prevista da escritura", ("data_escritura_prevista",), ("data_escritura",)),
}


def _numero(v) -> str:
    """1234567.5 → «1 234 567,50» (como no resto do CRM)."""
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")


def _texto(campos, obj):
    v = [getattr(obj, c) for c in campos]
    if v[0] is None or v[0] == "":
        return "—"
    if campos[0] == "sinal_valor":
        return f"{_numero(v[0]).removesuffix(',00')} %" if v[1] == "percentagem" else f"{_numero(v[0])} €"
    if hasattr(v[0], "strftime"):
        return f"{v[0]:%d/%m/%Y}"
    return f"{_numero(v[0])} €"


def diferencas_proposta(t) -> list[dict]:
    """O que difere entre a transação (ainda não concluída nem cancelada) e a última proposta/contraproposta."""
    if t.proposta_id is None or (t.estado and t.estado.categoria in FINAIS):
        return []
    ultima = t.proposta.ultima_ronda
    if ultima is None:
        return []
    difs = []
    for chave, (nome, campos_t, campos_r) in DADOS_DA_PROPOSTA.items():
        atual = [getattr(t, c) for c in campos_t]
        novo = [getattr(ultima, c) for c in campos_r]
        if chave == "sinal" and novo[0] is None:
            novo[1] = ""
        if atual != novo:
            difs.append({
                "chave": chave, "nome": nome, "transacao": _texto(campos_t, t), "proposta": _texto(campos_r, ultima),
                "valores": {ct: (None if v is None else str(v)) for ct, v in zip(campos_t, novo, strict=True)},
            })  # fmt: skip
    return difs


def validar_mudanca(t, nova, dados):
    """Regras da mudança de estado. Devolve a categoria nova."""
    cat = nova.categoria
    atual = t.estado.categoria if t.estado else "preparacao"
    if t.estado_id == nova.pk:
        raise serializers.ValidationError({"estado": "A transação já está neste estado."})
    if t.arrendamento and cat in SO_VENDA:
        raise serializers.ValidationError({"estado": "No arrendamento não há CPCV nem escritura."})
    motivo = (dados.get("motivo") or "").strip()
    if cat == "cancelada" and not motivo:
        raise serializers.ValidationError({"motivo": "Indique o motivo do cancelamento."})
    if atual in FINAIS and cat not in FINAIS and not motivo:
        raise serializers.ValidationError({"motivo": "Indique o motivo para reabrir a transação."})
    data = lambda c: dados.get(c) if c in dados else getattr(t, c)  # noqa: E731
    if cat == "cpcv" and not data("data_cpcv"):
        raise serializers.ValidationError({"data_cpcv": "Indique a data em que o CPCV foi assinado."})
    if cat == "escritura" and not data("data_escritura_prevista"):
        raise serializers.ValidationError({"data_escritura_prevista": "Indique a data marcada para a escritura."})
    if cat == "concluida" and not data("data_escritura"):
        campo = "a data do contrato" if t.arrendamento else "a data da escritura"
        raise serializers.ValidationError({"data_escritura": f"Indique {campo}."})
    hoje = timezone.localdate()
    for c in ("data_cpcv", "data_escritura"):
        if dados.get(c) and dados[c] > hoje:
            raise serializers.ValidationError({c: "Uma data efetiva não pode ser no futuro."})
    validar_datas_proposta(t.proposta, {c: dados.get(c) for c in ("data_cpcv", "data_escritura")})
    # Piloto, incidente 15 (17/12/2026): a escritura marcada não pode ser no passado nem antes do CPCV.
    cpcv = data("data_cpcv")
    if cat == "escritura":
        marcada = data("data_escritura_prevista")
        if marcada < hoje:
            raise serializers.ValidationError(
                {"data_escritura_prevista": "A data marcada para a escritura não pode ser anterior a hoje."}
            )
        if cpcv and marcada < cpcv:
            raise serializers.ValidationError(
                {"data_escritura_prevista": f"A escritura não pode ser antes do CPCV ({cpcv:%d/%m/%Y})."}
            )
    if cat == "concluida" and not t.arrendamento and cpcv and data("data_escritura") < cpcv:
        raise serializers.ValidationError(
            {"data_escritura": f"A data da escritura não pode ser anterior à do CPCV ({cpcv:%d/%m/%Y})."}
        )
    return cat


def aplicar_efeitos(t, nova_categoria, escolhidos, utilizador, request=None, propostos=None):
    """Aplica só os efeitos escolhidos que continuam a ser propostos (reverifica tudo no servidor)."""
    if propostos is None:
        propostos = efeitos_propostos(t, nova_categoria, utilizador)
    possiveis = {e["chave"]: e for e in propostos}
    desconhecidos = set(escolhidos) - set(possiveis)
    if desconhecidos:
        raise serializers.ValidationError({"efeitos": "Alguns efeitos já não se aplicam. Recarregue e tente de novo."})
    agora = timezone.now().isoformat()
    aplicados = list(t.efeitos_aplicados)
    for chave in escolhidos:
        e = possiveis[chave]
        if chave == "imovel_estado":
            i = t.imovel
            antes = i.estado_comercializacao_id
            i.estado_comercializacao = _estado_imovel_final(t)
            i.atualizado_por = utilizador
            i.save()
            mudanca = {"estado_comercializacao_id": [antes, i.estado_comercializacao_id], "origem": t.referencia}
            registar("imovel.alterado", modulo="imoveis", objeto=i, request=request, dados=mudanca)
            aplicados.append({**e, "antes_id": antes, "em": agora, "por": utilizador.nome, "revertido": False})
        elif chave == "cmi_concluir":
            c = t.angariacao
            c.situacao = Angariacao.Situacao.CONCLUIDA
            c.situacao_motivo = f"Transação {t.referencia} concluída."
            c.atualizado_por = utilizador
            c.save()
            registar("angariacao.situacao", modulo="angariacoes", objeto=c, request=request,
                     dados={"de": "em_curso", "para": "concluida", "origem": t.referencia})  # fmt: skip
            aplicados.append({**e, "em": agora, "por": utilizador.nome, "revertido": False})
        elif chave.startswith("tarefa_"):
            # Tarefas de pós-venda: não ficam nos efeitos a desfazer (reabrir não altera tarefas, Cap. 15).
            from apps.tarefas.models import ModeloTarefa
            from apps.tarefas.servicos import criar_de_modelo

            modelo = ModeloTarefa.objects.get(pk=int(chave.removeprefix("tarefa_")))
            criar_de_modelo(t, modelo, utilizador, t.data_escritura, request=request)
        elif chave.startswith("desfazer_"):
            original = next(
                a for a in aplicados if a["chave"] == chave.removeprefix("desfazer_") and not a["revertido"]
            )
            if original["chave"] == "imovel_estado":
                i = t.imovel
                if not pode_no_registo(utilizador, "imoveis", Operacao.EDITAR, i, campo_partilhas="partilhada_com"):
                    raise serializers.ValidationError({"efeitos": "Sem permissão para alterar o imóvel."})
                antes = i.estado_comercializacao_id
                i.estado_comercializacao_id = original.get("antes_id")
                i.atualizado_por = utilizador
                i.save()
                registar("imovel.alterado", modulo="imoveis", objeto=i, request=request,
                         dados={"estado_comercializacao_id": [antes, i.estado_comercializacao_id],
                                "origem": f"Reabertura de {t.referencia}"})  # fmt: skip
            elif original["chave"] == "cmi_concluir":
                c = t.angariacao
                if c.data_inicio and c.data_fim_vigente:
                    choques = conflitos(c, c.data_inicio, c.data_fim_vigente)
                    if choques:
                        raise serializers.ValidationError(
                            {"efeitos": f"O CMI não pode ser reaberto: sobrepõe-se a {descrever_conflitos(choques)}."}
                        )
                c.situacao = Angariacao.Situacao.EM_CURSO
                c.situacao_motivo = f"Transação {t.referencia} reaberta."
                c.atualizado_por = utilizador
                c.save()
                registar("angariacao.situacao", modulo="angariacoes", objeto=c, request=request,
                         dados={"de": "concluida", "para": "em_curso", "origem": t.referencia})  # fmt: skip
            original["revertido"] = True
            original["revertido_em"] = agora
    t.efeitos_aplicados = aplicados


def comissao_ativa(t):
    """Comissão da transação que não está na lixeira (impede eliminar a transação)."""
    from apps.comissoes.models import Comissao

    return Comissao.objects.filter(transacao=t, eliminado_em__isnull=True).first()
