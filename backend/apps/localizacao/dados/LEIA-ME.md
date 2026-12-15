# Dados oficiais de localização

`caop2025.csv` — freguesias, concelhos e distritos/ilhas da **Carta Administrativa Oficial de Portugal (CAOP)
2025**, da Direção-Geral do Território (DGT), obtidos a 15/12/2026 dos serviços de dados abertos da DGT
(`infogeo.dgterritorio.gov.pt`: FreguesiaCAOP2025, Freguesias do Arquipélago da Madeira e Freguesias dos Grupos
Central, Ocidental e Oriental dos Açores). Fonte: © Direção-Geral do Território, dados abertos (CC BY 4.0).

Os nomes dos distritos e ilhas usam a designação administrativa (DI) — por exemplo «Ilha da Madeira», «Ilha de
São Miguel». Totais: 29 distritos/ilhas, 308 concelhos, 3259 freguesias.

Para atualizar quando sair uma CAOP nova: substituir o ficheiro (mesmas colunas `dicofre;freguesia;concelho;distrito`)
e criar uma migração que volte a chamar `carregar`, ou correr `python manage.py importar_caop --marcar-inativas`.
