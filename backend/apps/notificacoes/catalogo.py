"""Tipos de notificação (os acontecimentos) e os seus valores iniciais (o Administrador muda-os)."""

# chave: (nome, descrição, sino, email, push)
TIPOS = {
    "lead_nova": ("Nova oportunidade atribuída", "Uma oportunidade de angariação nova passa a ser sua.", True, True,
                  True),
    "tarefa_hoje": ("Tarefa para hoje", "Uma tarefa sua tem prazo hoje.", True, False, False),
    "tarefa_atrasada": ("Tarefa atrasada", "Uma tarefa sua passou o prazo e ainda está por fazer.", True, True,
                        False),
    "compromisso_proximo": ("Compromisso a começar", "Um compromisso seu começa em breve (antecedência em Parâmetros).",
                            True, False, True),
    "visita_proxima": ("Visita a começar", "Uma visita sua começa em breve (antecedência em Parâmetros).", True, False,
                       True),
    "aniversario": ("Aniversário de cliente", "Hoje é o aniversário de uma entidade de que é responsável.", True,
                    False, False),
    "cmi_a_expirar": ("CMI a expirar", "Um contrato de mediação seu chegou a um dos avisos de fim (Parâmetros).",
                      True, True, False),
    "aprovacao_pendente": ("Pedido à espera da sua decisão", "Um pedido de autorização que pode decidir.", True, True,
                           False),
    "registo_recebido": ("Registo passado ou partilhado consigo", "Passou a ser responsável por um registo ou ele foi "
                         "partilhado consigo; também avisa a decisão dos seus pedidos.", True, True, False),
    "automacao": ("Avisos das automações", "Avisos criados pelas automações configuradas.", True, True, True),
    "copia_seguranca": ("Cópia de segurança falhou", "A cópia automática diária falhou (só Administradores).", True,
                        True, True),
}  # fmt: skip
CANAIS_EXTERNOS = ("email", "push")
