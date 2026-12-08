"""Paleta das cores de fundo do Dashboard (D-62, D-75, D-76).

As **chaves** são estáveis (guardam-se nas preferências e cada uma tem a sua cor no CSS do ecrã). Os **nomes**, a
ordem e quais se podem escolher vêm da lista configurável «Cores do Dashboard» (Configurações → Listas), cujas
categorias são estas chaves. Tons suaves levam texto escuro e os fortes texto branco (contraste sempre ≥ 4,5:1).
"""

FUNDOS_SUAVES = {"dourado": "Dourado", "amarelo": "Amarelo", "laranja": "Laranja", "vermelho": "Vermelho",
                 "rosa": "Rosa", "roxo": "Roxo", "azul": "Azul", "ceu": "Azul-céu", "turquesa": "Turquesa",
                 "verde": "Verde", "lima": "Verde-lima", "areia": "Areia", "cinzento": "Cinzento"}  # fmt: skip
FUNDOS_FORTES = {"marinho": "Azul-marinho (forte)", "azul_forte": "Azul (forte)", "petroleo": "Azul-petróleo (forte)",
                 "verde_forte": "Verde (forte)", "dourado_forte": "Dourado (forte)", "laranja_forte": "Laranja (forte)",
                 "vermelho_forte": "Vermelho (forte)", "bordeaux": "Bordeaux (forte)", "roxo_forte": "Roxo (forte)",
                 "grafite": "Grafite (forte)"}  # fmt: skip
FUNDOS = {"normal": "Normal", **FUNDOS_SUAVES, **FUNDOS_FORTES}
LISTA_CORES = "cores_dashboard"
