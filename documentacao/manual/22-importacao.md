# 22. Importação de dados

A **Importação de dados** traz para o CRM os contactos e registos que já tem noutros ficheiros: folhas de **Excel
(.xlsx)**, ficheiros **CSV** e os **contactos do Outlook** (exportados em CSV).

Regras que o CRM cumpre sempre:
- **nada é gravado sem confirmar**: primeiro vê uma prévia de cada linha;
- os possíveis **duplicados nunca se juntam sozinhos**: decide caso a caso;
- importar um contacto **nunca** dá autorização de marketing (fica «Desconhecido»);
- cada registo é criado com as **mesmas regras do ecrã** (campos obrigatórios, permissões, histórico);
- cada importação fica guardada num **lote** (IMP-…) com o relatório do que foi criado, ligado, completado e rejeitado.

Por omissão, só o **Administrador** importa. Pode dar acesso a outros perfis em Configurações → Permissões
(módulo «Importação de dados»).

## 22.1 Preparar o ficheiro

1. Ponha os nomes das colunas na **primeira linha** (ex.: Nome, Apelido, Email, Telemóvel).
2. Uma linha por registo. Linhas vazias são ignoradas.
3. Guarde como **.xlsx** (Excel) ou **.csv**. Ficheiros antigos **.xls**: abra no Excel e «Guardar como» .xlsx.
4. Máximo 20 MB por ficheiro. Ficheiros maiores: divida-os.

**Contactos do Outlook:** no Outlook, **Ficheiro → Abrir e Exportar → Importar/Exportar → Exportar para um ficheiro →
Valores Separados por Vírgulas (CSV) → Contactos**. O CRM reconhece as colunas do Outlook (em português e em inglês).

**Para ligar registos entre ficheiros** (por exemplo, imóveis aos seus proprietários), dê a cada pessoa um código
próprio numa coluna (ex.: «ID» = C001) e use o mesmo código na coluna «Proprietário» do ficheiro dos imóveis. Também
pode indicar o proprietário pela referência do CRM (ENT-…), pelo NIF ou pelo email.

**Ordem recomendada:** primeiro **Entidades**, depois **Imóveis**, depois **Oportunidades** e **Procuras**, e por
fim **Angariações (CMI)**, **Visitas** e **Propostas** (estas três precisam de encontrar o imóvel e, nas visitas e
propostas, o cliente).

**Colunas próprias destes três destinos:**
- **Angariações (CMI):** *Imóvel* (obrigatório — id externo ou referência IMO-…). Os proprietários vêm do imóvel.
- **Visitas:** *Cliente que visitou* e *Imóvel*, além da data e dos restantes campos da visita.
- **Propostas:** *Comprador* (obrigatório), *Imóvel*, *Valor da proposta (€)* (obrigatório), *Data da proposta*,
  *Proposta feita por* (Comprador ou Proprietário; por omissão Comprador) e *Condições da proposta*. Cada linha
  cria a proposta com o seu valor e condições.

Possíveis duplicados nestes destinos: uma angariação em curso para o mesmo imóvel; uma visita do mesmo cliente ao
mesmo imóvel no mesmo dia; uma proposta ativa do mesmo comprador para o mesmo imóvel.

## 22.2 Carregar

1. Menu **Sistema → Importação de dados**.
2. Em **Importar para**, escolha Entidades, Imóveis, Oportunidades, Procuras, Angariações (CMI), Visitas ou
   Propostas.
3. Em **Origem dos dados**, escreva de onde vêm (ex.: «Excel de clientes 2019-2024»).
4. Escolha o ficheiro e carregue em **Carregar**.

![Carregar um ficheiro](imagens/103-importacao-carregar.png)

## 22.3 Colunas e campos

1. O CRM sugere, para cada coluna, o campo do CRM. Confirme cada uma. Nas que não interessam, escolha
   **— não importar —**.
2. Num Excel com várias folhas, escolha a **folha**.
3. **Valores iguais para todas as linhas:** por exemplo «Operação = Venda» nos imóveis, ou o «Responsável». Só se
   aplicam às linhas sem valor nessa coluna.
4. **Escolher o que importar:**
   - só as linhas em que uma coluna tem certos valores (ex.: coluna «Categoria» = Cliente);
   - só as linhas de um período, por uma coluna de data.
5. **Guardar mapeamento**, se quiser usar as mesmas escolhas noutro ficheiro igual (ex.: «Contactos do Outlook»).
6. Carregue em **Guardar e ver a prévia**.

![Colunas e campos](imagens/104-importacao-colunas.png)

Os valores das listas (ex.: Tipologia, Origem) têm de existir em **Configurações → Listas de valores**, com o mesmo
nome (maiúsculas e acentos não contam). Se faltar algum, acrescente-o lá antes, ou corrija o ficheiro.

## 22.4 Prévia e duplicados

O CRM ensaia cada linha **sem gravar nada** e mostra:
- **Válidas** — vão ser criadas;
- **Com erros** — a mensagem diz o que falta ou está errado; estas linhas não são importadas;
- **Fora dos filtros** — não entram;
- **Possíveis duplicados** — já existe um registo parecido (mesmo NIF, email ou telefone), ou a linha repete outra
  do ficheiro.

![Prévia](imagens/105-importacao-previa.png)

Para cada possível duplicado, escolha:
- **Criar mesmo assim** — cria um registo novo;
- **Não importar**;
- **Usar ENT-… (sem alterar)** — não cria nada; o registo existente fica ligado à linha (útil para os lotes
  seguintes);
- **Completar ENT-… (só campos vazios)** — preenche no existente apenas os campos que estão vazios; nada é
  substituído.

Pode também decidir **todos de uma vez** (Não importar nenhum / Criar todos mesmo assim).

Para mudar colunas ou filtros, carregue em **Mudar colunas e filtros**: a prévia é refeita.

## 22.5 Importar e relatório

1. Carregue em **Importar** e confirme. A importação faz-se por partes, com uma barra de progresso. Se fechar a
   página a meio, volte a abrir o lote e carregue em **Continuar a importação**.
2. No fim, veja o **Resultado** por estado e carregue em **Descarregar relatório (CSV)**: uma linha por linha do
   ficheiro, com o resultado, a referência do registo e os erros.

![Resultado](imagens/107-importacao-resultado.png)

**Notas**
- Antes de confirmar, pode **Cancelar lote**: nada foi importado.
- Depois de concluído, **Apagar os dados do ficheiro** apaga as linhas guardadas no lote (proteção de dados); o
  resultado e as ligações aos registos ficam.
- Os registos importados aparecem nos módulos como quaisquer outros, com a autoria de quem importou e o histórico.
- Antes de importar os **dados reais**, faça um ensaio com uma cópia pequena do ficheiro e uma cópia de segurança
  (ver `COPIAS_SEGURANCA.md`).
