"""Listas usadas pelo código, com os valores iniciais aprovados (14/11/2026).

Os valores são apenas o ponto de partida: o Administrador altera-os na aplicação.
"""

from apps.core.paises import PAISES, ordem_paises
from apps.painel.cores import FUNDOS

CAT_OPERACAO = [{"valor": "venda", "nome": "Venda"}, {"valor": "arrendamento", "nome": "Arrendamento"}]
CAT_STATUS = [
    {"valor": "ativo", "nome": "Ativo"},
    {"valor": "inativo", "nome": "Inativo"},
    {"valor": "arquivado", "nome": "Arquivado (escondido por omissão)"},
]

# Listas com categorias: chave -> categorias. Os valores iniciais são pares (nome, categoria).
CAT_REGIME = [
    {"valor": "exclusivo", "nome": "Exclusivo"},
    {"valor": "nao_exclusivo", "nome": "Não exclusivo"},
]

CAT_ESTADO_COMERCIALIZACAO = [
    {"valor": "preparacao", "nome": "Em preparação (entra nas correspondências)"},
    {"valor": "disponivel", "nome": "Disponível (entra nas correspondências)"},
    {"valor": "reservado", "nome": "Reservado (fora das correspondências)"},
    {"valor": "indisponivel", "nome": "Indisponível (fora das correspondências)"},
]
CAT_ESTADO_OPORTUNIDADE = [
    {"valor": "aberta", "nome": "Em curso"},
    {"valor": "ganha", "nome": "Angariada"},
    {"valor": "perdida", "nome": "Perdida"},
]
CAT_ESTADO_PROCURA = [
    {"valor": "ativa", "nome": "Ativa (procura correspondências)"},
    {"valor": "inativa", "nome": "Inativa"},
]

# Cores dos quadros do relatório para proprietários (D-73). A categoria é a cor real (fundo e texto validados para
# leitura, ver `relatorio_proprietario.CORES`); o Administrador muda os nomes, a ordem e desativa as que não quer.
CAT_CORES_RELATORIO = [
    {"valor": "marinho", "nome": "Azul-marinho"},
    {"valor": "azul", "nome": "Azul"},
    {"valor": "verde", "nome": "Verde"},
    {"valor": "dourado", "nome": "Dourado"},
    {"valor": "bordeaux", "nome": "Bordeaux"},
    {"valor": "roxo", "nome": "Roxo"},
    {"valor": "cinzento", "nome": "Cinzento"},
    {"valor": "azul_claro", "nome": "Azul claro"},
    {"valor": "verde_claro", "nome": "Verde claro"},
    {"valor": "dourado_claro", "nome": "Dourado claro"},
    {"valor": "rosa_claro", "nome": "Rosa claro"},
    {"valor": "branco", "nome": "Branco"},
]

CAT_ESTADO_VISITA = [
    {"valor": "agendada", "nome": "Agendada"},
    {"valor": "confirmada", "nome": "Confirmada"},
    {"valor": "realizada", "nome": "Realizada"},
    {"valor": "cancelada", "nome": "Cancelada"},
    {"valor": "nao_compareceu", "nome": "Não compareceu"},
]
CAT_ESTADO_INTERESSE = [
    {"valor": "ativo", "nome": "Ativo (em acompanhamento)"},
    {"valor": "inativo", "nome": "Inativo"},
]

CAT_TIPO_AGENCIA = [
    {"valor": "propria", "nome": "Própria (a nossa agência)"},
    {"valor": "rede", "nome": "Rede"},
    {"valor": "externa", "nome": "Externa"},
]

# D-77: os agentes são só da Rede ou externos (quem entra no CRM está na Equipa).
CAT_TIPO_AGENTE = [
    {"valor": "rede", "nome": "Agente da Rede"},
    {"valor": "externa", "nome": "Agente externo"},
]

# D-77: de onde é o imóvel (não registado) ou o cliente (com imóvel registado) nas visitas, propostas e
# transações. «Equipa»: cliente nosso (ficha em Entidades); «Rede»/«Externo»: responsável escolhido em Agentes.
CAT_ORIGEM_NEGOCIO = [
    {"valor": "equipa", "nome": "Equipa (cliente nosso)"},
    {"valor": "rede", "nome": "Rede"},
    {"valor": "externa", "nome": "Externo"},
]

# D-46: «Cliente externo» (cliente de outra agência): nas visitas e propostas o responsável escolhe-se em Agentes.
CAT_TIPO_CLIENTE = [
    {"valor": "geral", "nome": "Tipo de cliente"},
    {"valor": "cliente_externo", "nome": "Cliente externo (responsável escolhido em Agentes)"},
]

CAT_ESTADO_PROPOSTA = [
    {"valor": "negociacao", "nome": "Em negociação"},
    {"valor": "aceite", "nome": "Aceite (pode gerar transação)"},
    {"valor": "recusada", "nome": "Recusada"},
    {"valor": "retirada", "nome": "Retirada pelo comprador"},
    {"valor": "expirada", "nome": "Expirada"},
]

# D-47: estados da transação. «cpcv» e «escritura» só se usam na venda.
CAT_ESTADO_TRANSACAO = [
    {"valor": "preparacao", "nome": "Em preparação"},
    {"valor": "cpcv", "nome": "CPCV assinado (só venda)"},
    {"valor": "escritura", "nome": "Escritura marcada (só venda)"},
    {"valor": "concluida", "nome": "Concluída (escritura / contrato de arrendamento)"},
    {"valor": "cancelada", "nome": "Cancelada"},
]

# D-49: quanto da comissão se paga no CPCV (o resto na escritura). Usado para propor as prestações.
CAT_MOMENTO_PAGAMENTO = [
    {"valor": "cpcv_100", "nome": "100% no CPCV"},
    {"valor": "cpcv_50", "nome": "50% no CPCV e 50% na escritura"},
    {"valor": "escritura_100", "nome": "100% na escritura"},
]
CAT_TIPO_DOCUMENTO = [
    {"valor": "fatura", "nome": "Fatura (fica a pagar)"},
    {"valor": "recibo", "nome": "Recibo / fatura-recibo"},
    {"valor": "credito", "nome": "Nota de crédito (reduz o valor a pagar)"},
]

# D-50: tipos de documento da transação; a categoria diz a que operação se aplicam (lista de verificação).
CAT_DOCUMENTO_TRANSACAO = [
    {"valor": "ambos", "nome": "Venda e arrendamento"},
    {"valor": "venda", "nome": "Só venda"},
    {"valor": "arrendamento", "nome": "Só arrendamento"},
]
CAT_ESTADO_TAREFA = [
    {"valor": "aberta", "nome": "Por fazer"},
    {"valor": "em_curso", "nome": "Em curso"},
    {"valor": "concluida", "nome": "Concluída"},
    {"valor": "cancelada", "nome": "Cancelada"},
    {"valor": "substituida", "nome": "Não executada — plano substituído (só o CRM a usa, num novo ciclo)"},
]
CAT_CATEGORIA_TAREFA = [
    {"valor": "pos_venda", "nome": "Pós-venda (ligada a uma transação concluída)"},
    {"valor": "geral", "nome": "Geral"},
    {"valor": "marketing", "nome": "Marketing de imóveis (ligada a um plano)"},
    {"valor": "marketing_entidades", "nome": "Marketing de entidades (ligada a um plano de entidades)"},
]

CAT_ESTADO_COMPROMISSO = [
    {"valor": "agendado", "nome": "Agendado"},
    {"valor": "concluido", "nome": "Concluído"},
    {"valor": "cancelado", "nome": "Cancelado"},
]

CAT_ORIGEM_CONTEUDO = [
    {"valor": "formacao", "nome": "Formação"},
    {"valor": "adaptacao", "nome": "Adaptação"},
    {"valor": "proposta_complementar", "nome": "Proposta complementar"},
    {"valor": "nao_recomendado", "nome": "Não recomendado (usar caso a caso)"},
    {"valor": "texto_proprio", "nome": "Texto próprio"},
]
CAT_GRUPO_PRINCIPIO = [
    {"valor": "comunicacao_pnl", "nome": "Comunicação (PNL)"},
    {"valor": "prospecao_e_servico", "nome": "Prospeção e serviço"},
    {"valor": "nao_aplicar", "nome": "Pontos a não aplicar"},
]

CAT_RESULTADO_CONTACTO = [
    {"valor": "reuniao_marcada", "nome": "Reunião marcada"},
    {"valor": "recusou", "nome": "Recusou (deixar a porta aberta)"},
    {"valor": "ligar_mais_tarde", "nome": "Ligar mais tarde"},
    {"valor": "sem_resposta", "nome": "Sem resposta"},
    {"valor": "nao_esta_a_venda", "nome": "Não está à venda"},
    {"valor": "ja_vendido", "nome": "Já vendido"},
]

CAT_RESULTADO_REUNIAO = [
    {"valor": "acordo_exclusivo", "nome": "Acordo em exclusivo"},
    {"valor": "acordo_nao_exclusivo", "nome": "Acordo sem exclusivo"},
    {"valor": "nova_reuniao", "nome": "Nova reunião"},
    {"valor": "recusou", "nome": "Recusou"},
]

CAT_TIPO_IMOVEL = [
    {"valor": "residencial", "nome": "Residencial (conta para a meta de exclusivos residenciais)"},
    {"valor": "outro", "nome": "Outro"},
]

# Formas de tratamento (D-79): a categoria diz se os guiões tratam por «o senhor» ou «a senhora».
CAT_TRATAMENTO = [
    {"valor": "masculino", "nome": "Masculino (o senhor)"},
    {"valor": "feminino", "nome": "Feminino (a senhora)"},
]
DESCRICAO_TRATAMENTO = (
    "Como tratar a pessoa nos guiões e cartas. A categoria diz se o texto usa «o senhor» ou «a senhora». "
    "Sem forma de tratamento na ficha, os guiões usam só o nome e o Contactar pede para a escolher."
)

# País fiscal das entidades (D-78): a categoria é o código ISO (chave estável, guardada na entidade).
CAT_PAIS = [{"valor": c, "nome": f"{n} ({c})"} for c, n in sorted(PAISES.items(), key=lambda p: p[1])]
# Todos os países, Portugal em primeiro e os restantes por ordem alfabética (decisão do proprietário, 11/12/2026).
PAISES_INICIAIS = ordem_paises()
DESCRICAO_PAISES = (
    "Países que aparecem no campo País fiscal das entidades. O código (PT, FR…) identifica o país e não muda; "
    "o nome pode ser alterado. O NIF só é verificado quando o país é Portugal."
)

CATEGORIAS = {
    "tipos_imovel": CAT_TIPO_IMOVEL,
    "resultados_reuniao": CAT_RESULTADO_REUNIAO,
    "resultados_contacto": CAT_RESULTADO_CONTACTO,
    "origens_conteudo_angariacao": CAT_ORIGEM_CONTEUDO,
    "grupos_principio_angariacao": CAT_GRUPO_PRINCIPIO,
    "estados_compromisso": CAT_ESTADO_COMPROMISSO,
    "tipos_documento_transacao": CAT_DOCUMENTO_TRANSACAO,
    "estados_tarefa": CAT_ESTADO_TAREFA,
    "categorias_tarefa": CAT_CATEGORIA_TAREFA,
    "momentos_pagamento_comissao": CAT_MOMENTO_PAGAMENTO,
    "tipos_documento_consultor": CAT_TIPO_DOCUMENTO,
    "estados_transacao": CAT_ESTADO_TRANSACAO,
    "operacoes": CAT_OPERACAO,
    "status_imovel": CAT_STATUS,
    "status_entidade": CAT_STATUS,
    "regimes_cmi": CAT_REGIME,
    "estados_comercializacao": CAT_ESTADO_COMERCIALIZACAO,
    "estados_oportunidade": CAT_ESTADO_OPORTUNIDADE,
    "estados_procura": CAT_ESTADO_PROCURA,
    "estados_visita": CAT_ESTADO_VISITA,
    "estados_proposta": CAT_ESTADO_PROPOSTA,
    "tipos_agencia": CAT_TIPO_AGENCIA,
    "tipos_angariacao": CAT_TIPO_AGENCIA,
    "papeis_entidade": CAT_TIPO_CLIENTE,
    "tipos_agente": CAT_TIPO_AGENTE,
    "origens_negocio": CAT_ORIGEM_NEGOCIO,
    "paises_fiscais": CAT_PAIS,
    "formas_tratamento": CAT_TRATAMENTO,
    "status_agentes": CAT_STATUS,
    "estados_interesse": CAT_ESTADO_INTERESSE,
    "cores_relatorio": CAT_CORES_RELATORIO,
    "cores_dashboard": [{"valor": k, "nome": n} for k, n in FUNDOS.items() if k != "normal"],
}

LISTAS = {
    # Apoio à Angariação (D-60)
    "resultados_reuniao": (
        "Resultados da reunião de angariação",
        "apoio-angariacao",
        "Como terminou a reunião. A categoria indica se houve acordo (e de que tipo).",
        [("Acordo em exclusivo", "acordo_exclusivo"), ("Acordo sem exclusivo", "acordo_nao_exclusivo"),
         ("Nova reunião", "nova_reuniao"), ("Recusou", "recusou")],
    ),
    "servicos_angariacao": (
        "Serviços apresentados na reunião",
        "apoio-angariacao",
        "D-60 e: só aparecem na reunião os serviços ativos. Desative os que a agência não presta (não prometer o "
        "que não se faz).",
        ["Análise da concorrência", "Relatório de avaliação", "Análise SWOT", "Plano de marketing",
         "Fotografia profissional", "Vídeo", "Visita virtual", "Home staging", "Relatório periódico ao proprietário"],
    ),
    "resultados_contacto": (
        "Resultados de contacto (angariação)",
        "apoio-angariacao",
        "Resultado de cada contacto registado com «Contactar». A categoria define o comportamento (ex.: reunião "
        "marcada pede data e hora).",
        [("Reunião marcada", "reuniao_marcada"), ("Recusou", "recusou"), ("Ligar mais tarde", "ligar_mais_tarde"),
         ("Sem resposta", "sem_resposta"), ("Não está à venda", "nao_esta_a_venda"), ("Já vendido", "ja_vendido")],
    ),
    "formas_tratamento": (
        "Formas de tratamento",
        "entidades",
        DESCRICAO_TRATAMENTO,
        [
            ("Senhor", "masculino"),
            ("Senhora", "feminino"),
            ("Senhora Dona", "feminino"),
            ("Doutor", "masculino"),
            ("Doutora", "feminino"),
            ("Engenheiro", "masculino"),
            ("Engenheira", "feminino"),
        ],
    ),
    "categorias_guiao": (
        "Categorias de guião",
        "apoio-angariacao",
        "Agrupam os guiões na biblioteca (Apoio à Angariação).",
        ["Telefone", "Presencial", "Cartas", "Mensagens", "Redes sociais", "Fidelização", "Compradores",
         "Consultar com cuidado"],
    ),
    "origens_conteudo_angariacao": (
        "Origem do conteúdo (angariação)",
        "apoio-angariacao",
        "De onde vem cada texto. «Não recomendado» nunca é sugerido automaticamente e pede confirmação ao ser usado.",
        [("Formação", "formacao"), ("Adaptação", "adaptacao"), ("Proposta complementar", "proposta_complementar"),
         ("Não recomendado", "nao_recomendado"), ("Texto próprio", "texto_proprio")],
    ),
    "fontes_formacao": (
        "Fontes (gravações das formações)",
        "apoio-angariacao",
        "Gravação de onde vem cada técnica.",
        ["Gravação 4", "Gravação 1.1", "Gravação 1.2", "Gravação 2.1", "Gravação 2.2", "Gravação 3.1", "Gravação 3.2",
         "PNL 1.1", "PNL 1.2", "PNL 2.1", "PNL 2.2", "PNL 3.1", "PNL 3.2", "PNL 4"],
    ),
    "momentos_objecao": (
        "Momentos das objeções",
        "apoio-angariacao",
        "Quando costuma aparecer cada objeção.",
        ["Telefone", "Reunião", "Comprador"],
    ),
    "grupos_principio_angariacao": (
        "Grupos dos princípios (método)",
        "apoio-angariacao",
        "Separadores do «Método» no Apoio à Angariação.",
        [("Comunicação (PNL)", "comunicacao_pnl"), ("Prospeção e serviço", "prospecao_e_servico"),
         ("Pontos a não aplicar", "nao_aplicar")],
    ),
    "operacoes": (
        "Operações",
        "imoveis",
        "Venda, arrendamento…",
        [("Venda", "venda"), ("Arrendamento", "arrendamento")],
    ),
    "status_imovel": (
        "Status do imóvel",
        "imoveis",
        "",
        [("Ativo", "ativo"), ("Inativo", "inativo"), ("Arquivado", "arquivado")],
    ),
    "regimes_cmi": (
        "Regimes de contrato (CMI)",
        "angariacoes",
        "Regime do contrato de mediação. A categoria Exclusivo impede contratos sobrepostos no mesmo imóvel.",
        [("Exclusivo", "exclusivo"), ("Não exclusivo", "nao_exclusivo")],
    ),
    "papeis_interveniente_cmi": (
        "Papéis de interveniente (CMI)",
        "angariacoes",
        "Qualidade em que cada parte intervém no contrato.",
        ["Proprietário", "Representante legal", "Procurador"],
    ),
    "artigos_matriciais": ("Tipos de artigo matricial", "imoveis", "", ["Urbano", "Rústico", "Misto"]),
    "climatizacoes": (
        "Climatização",
        "imoveis",
        "",
        ["Não tem", "Aquecimento central", "Ar condicionado", "Aquecimento central e AC",
         "Aquecimento e pré-instalação de AC", "AC e pré-instalação de aquecimento", "Pavimento radiante",
         "Pré-instalação de AC", "Pré-instalação de aquecimento"],
    ),
    "situacoes_imovel": (
        "Situação do imóvel",
        "imoveis",
        "",
        ["Construção concluída", "Projeto aprovado", "Imóvel restaurado", "Em beneficiação"],
    ),
    "fontes_areas": (
        "Fontes das áreas",
        "imoveis",
        "",
        ["CPU/R", "CRP", "Planta", "Levantamento", "Ficha técnica", "Medições", "Outro"],
    ),
    "quantidades": (
        "Quantidades (Não, 1 a 10)",
        "geral",
        "",
        ["Não", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
    ),
    "caixilharias": (
        "Caixilharias",
        "imoveis",
        "",
        ["Alumínio termolacado vidro duplo", "Alumínio termolacado vidro simples", "Alumínio anodizado vidro duplo",
         "Alumínio anodizado vidro simples", "Madeira vidro simples", "Madeira vidro duplo", "PVC vidro simples",
         "PVC vidro duplo", "Metálica"],
    ),
    "classificacoes": (
        "Classificações (Excelente a Muito mau)",
        "geral",
        "",
        ["Excelente", "Muito bom", "Bom", "Razoável", "Mau", "Muito mau"],
    ),
    "cozinhas": ("Cozinhas", "imoveis", "", ["Livre", "Mobilada", "Equipada", "Mobilada e equipada"]),
    "piscinas": ("Piscinas", "imoveis", "", ["Não", "Exterior", "Interior", "Exterior e interior"]),
    "garagens": (
        "Garagens",
        "imoveis",
        "",
        ["1 lugar", "Box 1 lugar", "2 lugares", "Box 2 lugares", "2 lugares em fila", "Box 2 lugares em fila",
         "2 lugares lado a lado", "Box 2 lugares lado a lado", "3 lugares", "Box 3 lugares", "4 lugares",
         "Box 4 lugares", "5 lugares", "Box 5 lugares"],
    ),
    "conservacoes": (
        "Estados de conservação",
        "imoveis",
        "",
        ["Novo", "Excelente", "Muito bom", "Bom", "Razoável", "Mau", "Muito mau", "Ruína"],
    ),
    "acabamentos": ("Acabamentos", "imoveis", "", ["Luxo", "Muito bons", "Bons", "Correntes", "Modestos", "Maus"]),
    "prioridades": ("Prioridades", "angariacoes", "", ["Muito baixa", "Baixa", "Média", "Alta", "Muito alta"]),
    "comercializacao_prevista": (
        "Comercialização prevista",
        "angariacoes",
        "Facilidade prevista de venda do imóvel angariado.",
        ["Imediato — até 6 meses", "Normal — 7 a 18 meses", "Difícil — 19 a 36 meses",
         "Muito difícil — mais de 36 meses"],
    ),
    "tipos_agencia": (
        "Tipos de agência",
        "agencias",
        "A categoria «Própria» identifica a nossa agência (ex.: interesses automáticos das visitas).",
        [("Própria", "propria"), ("Rede", "rede"), ("Externa", "externa")],
    ),
    "tipos_angariacao": (
        "Tipos de angariação",
        "imoveis",
        "D-46: com a categoria «Própria», o responsável do imóvel escolhe-se na Equipa; nas outras, em Agentes.",
        [("Própria", "propria"), ("Rede", "rede"), ("Externa", "externa")],
    ),
    "estados_transacao": (
        "Estados de transação",
        "transacoes",
        "No arrendamento não há CPCV nem escritura: passa de «Em preparação» a «Concluída».",
        [
            ("Em preparação", "preparacao"),
            ("CPCV assinado", "cpcv"),
            ("Escritura marcada", "escritura"),
            ("Concluída", "concluida"),
            ("Cancelada", "cancelada"),
        ],
    ),
    "tipos_documento_transacao": (
        "Tipos de documento da transação",
        "transacoes",
        "Lista de verificação dos documentos do negócio (ligações para o OneDrive, D-26/D-50).",
        [
            ("CPCV", "venda"),
            ("Escritura", "venda"),
            ("Contrato de arrendamento", "arrendamento"),
            ("Caderneta predial", "ambos"),
            ("Certidão permanente", "ambos"),
            ("Licença de utilização", "ambos"),
            ("Certificado energético", "ambos"),
            ("Ficha técnica de habitação", "venda"),
        ],
    ),
    "estados_tarefa": (
        "Estados de tarefa",
        "tarefas",
        "",
        [
            ("Por fazer", "aberta"),
            ("Em curso", "em_curso"),
            ("Concluída", "concluida"),
            ("Cancelada", "cancelada"),
            ("Não executada — Plano substituído", "substituida"),
        ],
    ),
    "categorias_tarefa": (
        "Categorias de tarefa",
        "tarefas",
        "«Pós-venda» exige uma transação concluída (escritura ou contrato).",
        [
            ("Pós-venda", "pos_venda"),
            ("Geral", "geral"),
            ("Marketing de imóveis", "marketing"),
            ("Marketing de entidades", "marketing_entidades"),
        ],
    ),
    "tipos_compromisso": (
        "Tipos de compromisso",
        "agenda",
        "Compromissos criados na Agenda (D-51).",
        ["Reunião", "Chamada", "Avaliação de imóvel", "Outro"],
    ),
    "estados_compromisso": (
        "Estados de compromisso",
        "agenda",
        "Cancelar e reabrir são ações expressas, com motivo (Cap. 17).",
        [("Agendado", "agendado"), ("Concluído", "concluido"), ("Cancelado", "cancelado")],
    ),
    "origens_negocio": (
        "Origem do imóvel e do cliente",
        "visitas",
        "D-77: nas visitas, propostas e transações, diz se o imóvel ou o cliente é da Equipa, da Rede ou externo.",
        [("Equipa", "equipa"), ("Rede", "rede"), ("Externo", "externa")],
    ),
    "tipos_agente": (
        "Tipos de agente",
        "agentes",
        "D-77: a categoria (Rede ou Externo) decide onde o agente se pode escolher como responsável.",
        [("Agente da rede", "rede"), ("Agente externo", "externa")],
    ),
    "status_agentes": (
        "Status de agentes e agências",
        "agentes",
        "",
        [("Ativo", "ativo"), ("Inativo", "inativo")],
    ),
    "estados_proposta": (
        "Estados de proposta",
        "propostas",
        "Só as propostas de categoria «Aceite» podem gerar uma transação.",
        [("Em negociação", "negociacao"), ("Aceite", "aceite"), ("Recusada", "recusada"),
         ("Retirada", "retirada"), ("Expirada", "expirada")],
    ),
    "papeis_participante": (
        "Papéis dos participantes (propostas e transações)",
        "propostas",
        "",
        ["Comprador", "Proprietário", "Representante legal", "Procurador"],
    ),
    "estados_visita": (
        "Estados de visita",
        "visitas",
        "A categoria decide o comportamento (ex.: só uma visita «Realizada» atualiza a última visita do interesse).",
        [("Agendada", "agendada"), ("Confirmada", "confirmada"), ("Realizada", "realizada"),
         ("Cancelada", "cancelada"), ("Não compareceu", "nao_compareceu")],
    ),
    "avaliacoes_visita": (
        "Avaliações da visita",
        "visitas",
        "Escala usada nos critérios da ficha de visita.",
        ["Muito mau", "Mau", "Médio", "Bom", "Muito bom"],
    ),
    "origens_interesse": (
        "Origens de interesse",
        "visitas",
        "",
        ["Visita", "Contacto telefónico", "Site / portal", "Email", "Outro"],
    ),
    "graus_interesse": ("Graus de interesse", "visitas", "", ["Muito baixo", "Baixo", "Médio", "Alto", "Muito alto"]),
    "estados_interesse": (
        "Estados de interesse",
        "visitas",
        "Só os interesses de categoria «Ativo» aparecem como em acompanhamento.",
        [("Ativo", "ativo"), ("Em negociação", "ativo"), ("Desistiu", "inativo"), ("Concluído", "inativo")],
    ),
    "momentos_pagamento_comissao": (
        "Momentos de pagamento da comissão",
        "angariacoes",
        "",
        [
            ("100% no CPCV", "cpcv_100"),
            ("50% no CPCV e 50% na escritura", "cpcv_50"),
            ("100% na escritura", "escritura_100"),
        ],
    ),
    "tipos_documento_consultor": (
        "Tipos de documento de consultor",
        "faturacao",
        "Documentos que os consultores emitem à agência pela sua parte da comissão (D-49).",
        [("Fatura", "fatura"), ("Fatura-recibo", "recibo"), ("Recibo", "recibo"), ("Nota de crédito", "credito")],
    ),
    "meios_pagamento": (
        "Meios de pagamento",
        "faturacao",
        "",
        ["Transferência bancária", "Cheque", "Numerário", "MB WAY"],
    ),
    "tipos_ligacao": (
        "Tipos de ligação externa",
        "geral",
        "Ligações para pastas do OneDrive ou outros serviços.",
        ["Fotografias", "Documentos", "Outro"],
    ),
    # chave: (nome, módulo, descrição, valores iniciais)
    "papeis_entidade": ("Tipos de cliente", "entidades", "Proprietário, comprador, arrendatário…", []),
    "paises_fiscais": (
        "Países fiscais",
        "entidades",
        DESCRICAO_PAISES,
        [(PAISES[c], c) for c in PAISES_INICIAIS],
    ),
    "estados_civis": (
        "Estados civis",
        "entidades",
        "",
        ["Casado(a)", "Solteiro(a)", "Viúvo(a)", "Divorciado(a)", "União de facto"],
    ),
    "regimes_casamento": (
        "Regimes de casamento",
        "entidades",
        "",
        ["Comunhão de bens adquiridos", "Comunhão geral de bens", "Separação de bens"],
    ),
    "sim_nao": ("Sim / Não", "geral", "Respostas Sim, Não ou Não sabe.", ["Sim", "Não", "Não sabe"]),
    "niveis_motivacao": (
        "Níveis de motivação",
        "geral",
        "",
        ["Muito baixa", "Baixa", "Média", "Alta", "Muito alta"],
    ),
    "destinos_imovel": (
        "Destinos do imóvel",
        "imoveis",
        "",
        ["Habitação", "Habitação ou serviços", "Comércio", "Escritório", "Armazém", "Garagem",
         "Habitação e comércio", "Habitação e escritórios", "Habitação, comércio e escritórios",
         "Habitação e armazém", "Armazém e escritório", "Outra"],
    ),
    "ocupacoes_imovel": (
        "Ocupações do imóvel",
        "imoveis",
        "",
        ["Devoluto", "Proprietário", "Arrendado", "Outro"],
    ),
    "entidades_bancarias": (
        "Entidades bancárias",
        "geral",
        "",
        ["Santander", "CGD", "Millennium", "BPI", "Novo Banco", "Banco CTT", "UCI"],
    ),
    "modos_pagamento": (
        "Modos de pagamento",
        "procuras",
        "",
        ["Financiamento", "Financiamento 100%", "Pronto pagamento"],
    ),
    "aceita_obras": (
        "Obras (aceita?)",
        "procuras",
        "Se o comprador aceita imóveis que precisem de obras.",
        ["Sim", "Não", "Depende", "Poucas obras", "Obras simples"],
    ),
    "status_entidade": (
        "Status da entidade",
        "entidades",
        "",
        [("Ativo", "ativo"), ("Inativo", "inativo")],
    ),
    # D-68: classificação e situação da entidade; status manual da angariação.
    "classificacoes_entidade": ("Classificação da entidade", "entidades", "Ouro, prata, bronze, lata…",
                                ["Ouro", "Prata", "Bronze", "Lata"]),
    "situacoes_entidade": ("Situação da entidade", "entidades", "Em que ponto está o contacto com a entidade.",
                           ["Novo", "Seguimento", "Não contactar"]),
    "status_angariacao": ("Status da angariação", "angariacoes",
                          "Situação comercial escolhida à mão (o estado do contrato é calculado pelas datas).",
                          ["Em preparação", "Em divulgação", "Suspensa", "Com proposta"]),
    "origens_contacto": ("Origens de contacto", "entidades", "Como o contacto chegou à agência.", []),
    "tipos_imovel": (
        "Tipos de imóvel",
        "imoveis",
        "",
        [("Apartamento", "residencial"), ("Moradia", "residencial"), ("Terreno", "outro"), ("Loja", "outro"),
         ("Escritório", "outro"), ("Armazém", "outro"), ("Garagem/Estacionamento", "outro"), ("Prédio", "outro"),
         ("Quinta/Herdade", "outro")],
    ),
    "tipologias": ("Tipologias", "imoveis", "", ["T0", "T1", "T2", "T3", "T4", "T5", "T6 ou mais"]),
    "estados_comercializacao": (
        "Estados de comercialização",
        "imoveis",
        "A categoria decide se o imóvel entra nas correspondências com procuras.",
        [
            ("Em preparação", "preparacao"),
            ("Disponível", "disponivel"),
            ("Proposta", "disponivel"),
            ("Reservado", "reservado"),
            ("Vendido", "indisponivel"),
            ("Arrendado", "indisponivel"),
            ("Retirado", "indisponivel"),
        ],
    ),
    "estados_oportunidade": (
        "Estados de oportunidade",
        "oportunidades",
        "",
        [
            ("Contacto", "aberta"),
            ("Pré-angariação", "aberta"),
            ("ACM apresentado", "aberta"),
            ("Pendente", "aberta"),
            ("Angariado", "ganha"),
            ("Cancelado", "perdida"),
        ],
    ),
    "estados_procura": (
        "Estados de procura",
        "procuras",
        "Só as procuras de categoria «Ativa» geram correspondências.",
        [("Ativa", "ativa"), ("Em pausa", "inativa"), ("Concluída", "inativa"), ("Desistiu", "inativa")],
    ),
    "urgencias": ("Urgências", "procuras", "", ["Alta", "Média", "Baixa"]),
    "tipos_interacao": (
        "Tipos de interação",
        "geral",
        "Chamadas, reuniões e outros contactos registados nas fichas.",
        ["Chamada telefónica", "Reunião presencial", "Email", "WhatsApp", "Visita ao imóvel", "Outro"],
    ),
    "condicoes_fisicas": (
        "Estados do imóvel",
        "imoveis",
        "Usado também nos critérios das procuras.",
        ["Novo(a)", "Usado(a)", "Reabilitado(a)", "Restaurado(a)", "Ruína"],
    ),
    "zonas_exteriores": (
        "Zonas exteriores",
        "imoveis",
        "",
        ["Varanda", "Terraço", "Jardim", "Logradouro", "Piscina", "Pátio"],
    ),
    "certificados_energeticos": (
        "Classes energéticas",
        "imoveis",
        "",
        ["A+", "A", "B", "B-", "C", "D", "E", "F", "Isento"],
    ),
    "cores_dashboard": (
        "Cores do Dashboard",
        "dashboard",
        "Cores que se podem escolher para o fundo dos quadros, dos campos e dos contadores do Dashboard. A cor real "
        "vem da categoria; pode mudar o nome, a ordem e desativar as que não quer.",
        [(n, k) for k, n in FUNDOS.items() if k != "normal"],
    ),
    "cores_relatorio": (
        "Cores dos quadros do relatório",
        "angariacoes",
        "Cores que se podem escolher para o fundo dos quadros do Resumo do relatório para proprietários.",
        [(c["nome"], c["valor"]) for c in CAT_CORES_RELATORIO],
    ),
    "zonas_comerciais": ("Zonas comerciais", "imoveis", "Zonas de atuação comercial (diferentes da CAOP).", []),
    "categorias_glossario": ("Categorias do glossário", "glossario", "Para agrupar os termos do glossário.",
                             ["Geral"]),
}  # fmt: skip


def semear_parametros():
    from .models import PARAMETROS, Parametro

    for chave, (nome, modulo, descricao, valor) in PARAMETROS.items():
        Parametro.objects.get_or_create(
            chave=chave, defaults={"nome": nome, "modulo": modulo, "descricao": descricao, "valor": valor}
        )


def semear_listas(**kwargs):
    """Cria as listas em falta. Os valores iniciais só são criados quando a lista é nova,
    para nunca repor valores que o Administrador tenha alterado ou desativado."""
    from .models import Lista, ValorLista

    for chave, (nome, modulo, descricao, valores) in LISTAS.items():
        lista, criada = Lista.objects.get_or_create(
            chave=chave,
            defaults={"nome": nome, "modulo": modulo, "descricao": descricao, "categorias": CATEGORIAS.get(chave, [])},
        )
        if criada:
            novos = []
            for ordem, v in enumerate(valores):
                nome_valor, categoria = v if isinstance(v, tuple) else (v, "")
                novos.append(ValorLista(lista=lista, nome=nome_valor, categoria=categoria, ordem=ordem))
            ValorLista.objects.bulk_create(novos)
    semear_parametros()
