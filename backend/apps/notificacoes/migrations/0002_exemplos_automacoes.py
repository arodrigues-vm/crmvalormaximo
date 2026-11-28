"""D-59: o CRM nasce com automações de exemplo, todas DESLIGADAS, para o Administrador rever e ligar."""

from django.db import migrations

EXEMPLOS = [
    {
        "nome": "Ligar a uma lead nova",
        "descricao": "Quando entra uma oportunidade de angariação, cria uma tarefa para o responsável ligar em 24 h.",
        "gatilho": "oportunidade_criada", "condicoes": {"listas": {}}, "acao": "criar_tarefa",
        "parametros": {"titulo": "Ligar à lead {nome}", "texto": "Primeiro contacto com a oportunidade {referencia}.",
                       "destinatario": "responsavel", "prazo_dias": 1},
    },
    {
        "nome": "CMI a 30 dias do fim",
        "descricao": "Avisa o responsável quando faltam 30 dias para o fim do contrato de mediação.",
        "gatilho": "cmi_a_expirar", "condicoes": {"dias": 30, "listas": {}}, "acao": "notificar",
        "parametros": {"titulo": "CMI {referencia} termina dentro de 30 dias",
                       "texto": "Fale com os proprietários sobre a renovação.", "destinatario": "responsavel"},
    },
    {
        "nome": "Aniversário de cliente",
        "descricao": "No dia do aniversário, lembra o responsável de dar os parabéns.",
        "gatilho": "aniversario_entidade", "condicoes": {"dias": 0, "listas": {}}, "acao": "notificar",
        "parametros": {"titulo": "Dar os parabéns a {nome}", "texto": "", "destinatario": "responsavel"},
    },
    {
        "nome": "Tarefa atrasada há 3 dias",
        "descricao": "Avisa o responsável quando uma tarefa está atrasada há 3 dias.",
        "gatilho": "tarefa_atrasada", "condicoes": {"dias": 3, "listas": {}}, "acao": "notificar",
        "parametros": {"titulo": "Tarefa atrasada há 3 dias: {nome}", "texto": "", "destinatario": "responsavel"},
    },
]  # fmt: skip


def criar(apps, schema_editor):
    Automacao = apps.get_model("notificacoes", "Automacao")
    for i, e in enumerate(EXEMPLOS):
        if not Automacao.objects.filter(nome=e["nome"]).exists():
            Automacao.objects.create(ativo=False, ordem=i, **e)


class Migration(migrations.Migration):
    dependencies = [("notificacoes", "0001_initial")]
    operations = [migrations.RunPython(criar, migrations.RunPython.noop)]
