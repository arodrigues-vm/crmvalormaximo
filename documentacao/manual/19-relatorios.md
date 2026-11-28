# 19. Relatórios e exportações

Neste capítulo: o botão **Exportar** das listas, a página **Relatórios** (escolher colunas, filtros, período e
ordem, guardar e exportar) e a **ficha do imóvel em PDF**.

Regras de ouro:

- **Cada pessoa só exporta os registos a que tem acesso.** O CRM volta a confirmar as permissões no momento de
  gerar o ficheiro.
- **Para descarregar um ficheiro é preciso a permissão «exportar» do módulo.** Sem ela, só se vê a pré-visualização
  no ecrã.
- **Cada exportação fica registada** na auditoria: quem, quando, o quê e em que formato.
- Os ficheiros são gerados na hora e **não ficam guardados no servidor**. Guarde-os em lugar seguro: muitos têm
  dados pessoais de clientes.

## 19.1 Exportar uma lista

Nas listas de Entidades, Imóveis, Angariações, Oportunidades, Procuras, Visitas, Propostas, Transações e Tarefas:

1. Escolha os filtros e a pesquisa, como faz habitualmente.
2. Carregue em **Exportar** e escolha **Excel**, **CSV** ou **PDF**.
3. O ficheiro é descarregado com os registos que a lista mostra (todas as páginas, até 10 000).

![Exportar uma lista](imagens/72-exportar.png)

- **Excel:** cada coluna fica pronta a trabalhar (valores em euros como números, datas como datas, filtros no
  cabeçalho).
- **CSV:** texto simples, separado por «;», para outros programas.
- **PDF:** para imprimir ou enviar, com o logótipo.

## 19.2 Relatórios: escolher o que aparece

1. No menu, em «Finanças e Análise», carregue em **Relatórios**.
2. Escolha o **Módulo** (por exemplo, Transações).
3. **Colunas:** use **Acrescentar coluna** para juntar campos, incluindo os acrescentados pelo Administrador.
   Mude a ordem com **↑** e **↓** e tire uma coluna com **✕**.
4. **Filtros:**
   - **Período pela data de**: escolha a data (por exemplo, Data da escritura) e indique **De** e **Até**;
   - **Responsáveis**: só as pessoas que escolher;
   - uma lista por cada campo de escolha (Estado, Operação, Tipo…): só os valores que escolher.
5. **Ordem:** escolha até três critérios, crescente ou decrescente.
6. O **Resultado** atualiza-se sozinho. Mostra quantos registos há, as primeiras 100 linhas e, no fim, os
   **totais** das colunas de valores e números.

![Relatórios](imagens/71-relatorios.png)

## 19.3 Exportar um relatório

1. Se quiser, escreva o **Título do ficheiro**.
2. Carregue em **Exportar Excel**, **Exportar CSV** ou **Exportar PDF**.

## 19.4 Guardar um relatório para usar outra vez

1. Carregue em **Guardar como novo relatório**.
2. Dê-lhe um **nome** e escolha **Quem o pode usar**:
   - **Só eu**;
   - **Todos**. Mesmo assim, cada pessoa vê só os dados a que tem acesso, porque partilhar o relatório não dá
     acesso a dados.
3. Os relatórios guardados aparecem no topo da página. Carregue num para o abrir. Os dados são sempre os de hoje.
4. Num relatório seu, pode **Guardar alterações** ou **Apagar relatório**. Apagar um relatório não apaga dados.

## 19.5 Ficha do imóvel em PDF

Na ficha de um imóvel, carregue em **Ficha em PDF**. Sai uma ficha de apresentação para dar a clientes, com:

- o logótipo, a referência e a fotografia;
- o tipo, a tipologia, a localidade e a freguesia;
- o preço, as características e a descrição;
- o contacto do responsável (nome, email e telefone).

**Para proteger os proprietários, a ficha não mostra** quem são os proprietários, a rua e o número da porta, os
documentos e as observações internas.

![Ficha do imóvel em PDF](imagens/73-ficha-imovel.png)

## 19.6 Quem pode fazer o quê

| Ação | Quem pode |
|------|-----------|
| Usar os Relatórios e guardar relatórios | Todos os perfis (cada um os seus) |
| Ver dados num relatório | Pela permissão «consultar» de cada módulo |
| Descarregar ficheiros (listas, relatórios e ficha do imóvel) | Pela permissão «exportar» de cada módulo. Por omissão, o Assistente não exporta. |
| Alterar ou apagar um relatório guardado | Quem o criou, ou o Administrador |
