"""Fase F (D-60): lembrete «Confirmar a reunião no turno anterior» (checklist: telefonar e, a seguir, mensagem com
nome, contacto e hora).

- Criado como Tarefa quando a reunião é marcada (Contactar → «Reunião marcada») ou quando se cria uma reunião de
  angariação com data futura; ligado à oportunidade (ou à entidade) e ao responsável.
- Turno anterior: reunião a partir da hora da tarde (parâmetro) → manhã do próprio dia; antes → tarde do dia anterior.
  Se esse turno já passou, o prazo é hoje.
- Mudar a data da reunião atualiza a tarefa enquanto não estiver concluída (o anterior fica no histórico).
- Desliga-se no parâmetro `angariacao_confirmar_reuniao`. Os outros lembretes da especificação já existem: recontacto
  (Fase B), pós-escritura (modelos do Pós-Venda, D-50) e aniversário (avisos e Automações, F4-09).
"""

from datetime import timedelta

from django.utils import timezone

from apps.configuracao.models import parametro


def turno_anterior(inicio, hoje=None):
    """(data, «manhã»|«tarde») em que se deve confirmar a reunião."""
    local = timezone.localtime(inicio)
    hoje = hoje or timezone.localdate()
    if local.hour >= int(parametro("angariacao_hora_tarde")):
        dia, turno = local.date(), "manhã"
    else:
        dia, turno = local.date() - timedelta(days=1), "tarde"
    return max(dia, hoje), turno


def _textos(nome, inicio):
    local = timezone.localtime(inicio)
    dia, turno = turno_anterior(inicio)
    titulo = f"Confirmar reunião com {nome} ({local:%d/%m} às {local:%H:%M})"[:200]
    descricao = (f"Ligue na {turno} de {dia:%d/%m} para confirmar a reunião e, a seguir, envie uma mensagem com o "
                 f"seu nome, o seu contacto e a hora da reunião.")  # fmt: skip
    return titulo, descricao, dia


def sincronizar_confirmacao(tarefa, *, nome, inicio, origem_modulo, origem_id, responsavel, u):
    """Cria ou atualiza a tarefa de confirmação. Devolve a tarefa (ou a existente, ou None se desligado/passado)."""
    from apps.tarefas.models import Tarefa
    from apps.tarefas.servicos import valor_categoria

    if inicio is None:
        return tarefa
    titulo, descricao, prazo = _textos(nome, inicio)
    if tarefa is not None:
        if tarefa.concluida_em is None and tarefa.eliminado_em is None and (tarefa.titulo, tarefa.prazo) != (
            titulo, prazo):  # fmt: skip
            tarefa.titulo, tarefa.descricao, tarefa.prazo, tarefa.atualizado_por = titulo, descricao, prazo, u
            tarefa.save()
        return tarefa
    if not parametro("angariacao_confirmar_reuniao") or inicio <= timezone.now():
        return None
    return Tarefa.objects.create(
        titulo=titulo, descricao=descricao, prazo=prazo, categoria=valor_categoria("categorias_tarefa", "geral"),
        estado=valor_categoria("estados_tarefa", "aberta"), origem_modulo=origem_modulo, origem_id=origem_id,
        responsavel=responsavel, criado_por=u, atualizado_por=u,
    )  # fmt: skip
