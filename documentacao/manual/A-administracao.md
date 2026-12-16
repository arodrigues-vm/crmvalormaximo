# A. Administração

Esta parte destina-se ao **Administrador**.

## A.1 Listas de valores

Todas as listas suspensas da aplicação (tipos de imóvel, tipologias, estados de comercialização, tipos de
cliente, status, estados civis, Sim/Não/Não sabe, entidades bancárias, momentos de pagamento, origens de contacto, zonas comerciais, …) editam-se em **Configurações → Listas de valores**, sem
qualquer programação.

![Listas de valores](imagens/20-configuracoes-listas.png)

1. Escolha a lista à esquerda (agrupadas por módulo; o número indica os valores ativos).
2. Para **acrescentar**, escreva o novo valor em *Novo valor* e carregue em **+ Adicionar**.
3. Para **mudar o nome**, carregue em **Renomear**, altere e carregue em **Guardar**. O novo nome passa a
   aparecer em todos os registos que já usavam esse valor.
4. Para **mudar a ordem** em que aparecem nas listas suspensas, use as setas **↑** e **↓**.
5. Para **deixar de usar** um valor, carregue em **Desativar**.

**Porque não há «Apagar»?** Para não estragar registos antigos. Um valor desativado:
- deixa de aparecer nas listas para novos registos;
- continua a aparecer nos registos que já o tinham (e pode ser mantido ao editá-los);
- pode ser **reativado** a qualquer momento.

Todas as alterações às listas ficam registadas na auditoria.

### Listas com categorias fixas

Nas listas **Operações** e **Status do imóvel**, cada valor pertence a uma **categoria fixa**, da qual dependem
regras da aplicação:

| Lista | Categorias | Para que servem |
|-------|------------|-----------------|
| Operações | Venda, Arrendamento | O cálculo de comissões de venda e de arrendamento é diferente. |
| Status do imóvel | Ativo, Inativo, Arquivado | Os imóveis com status da categoria *Arquivado* ficam escondidos da lista por omissão. |
| Estados de comercialização | Em preparação, Disponível, Reservado, Indisponível | Só *Disponível* e *Em preparação* entram nas correspondências com procuras. |
| Estados de oportunidade | Em curso, Angariada, Perdida | Separadores da lista de oportunidades. |
| Estados de procura | Ativa, Inativa | Só as procuras ativas geram correspondências. |
| Tipos de agente | Da Rede, Externo | Filtra os agentes que se podem escolher conforme a angariação do imóvel ou a origem do imóvel/cliente. |
| Formas de tratamento | Masculino (o senhor), Feminino (a senhora) | Os guiões do Apoio à Angariação dizem «o senhor» ou «a senhora» conforme a categoria. |
| Países fiscais | Código do país (PT, ES, FR, …) | País fiscal das entidades (todos os países, Portugal em primeiro). O código identifica o país e não muda; o nome pode ser alterado e os países que não usa podem ser desativados. O NIF só é verificado para Portugal. |
| Origem do imóvel e do cliente | Equipa, Rede, Externo | Nas visitas, propostas e transações: «Angariação» (imóvel não registado) e «O cliente é». |

Pode criar os valores que quiser (por exemplo, *Venda em leilão*), mas ao criar tem de escolher a categoria.
Depois de definida, a categoria de um valor **não muda** (pode renomeá-lo, reordená-lo ou desativá-lo). Se um
valor antigo aparecer *«Sem categoria — escolher…»*, escolha-a uma vez na lista ao lado do nome.

![Lista com categorias](imagens/26-listas-categorias.png)

A lista **Tipos de ligação externa** (Fotografias, Documentos, Outro) define os tipos usados nas ligações
para pastas do OneDrive ou de outros serviços.


## A.2 Parâmetros

Em **Configurações → Parâmetros** alteram-se parâmetros de funcionamento:

- **Taxa de IVA por omissão nos CMI:** a taxa que aparece já preenchida num CMI novo (por omissão 23). Pode ser
  mudada em cada CMI.
- **Avisos de expiração do CMI:** dias antes do fim em que aparecem avisos (por omissão 120, 60 e 30).
  Escreva os valores separados por vírgulas e carregue em **Guardar**.
- **Repartição da comissão: % do lado da angariação:** a percentagem da comissão total que o CRM propõe para o
  lado da angariação (por omissão 50; o resto é do lado da venda). Pode ser mudada em cada comissão.
- **Exigir início de sessão em dois passos aos Administradores:** *Sim* (por omissão e recomendado) ou *Não*.
  Com *Não*, os Administradores deixam de ser obrigados a usar o código do telemóvel e podem desligá-lo em
  **A minha conta** (capítulo 1). A alteração grava-se logo ao escolher e fica na auditoria.

As listas **Regimes de contrato (CMI)** (categorias Exclusivo / Não exclusivo) e **Papéis de interveniente
(CMI)** editam-se em *Listas de valores*.

## A.3 Disposição dos ecrãs

Em **Configurações → Disposição dos ecrãs** o Administrador escolhe como os campos aparecem em cada módulo.
A disposição vale **para todos os utilizadores**, tanto no ecrã de edição como na ficha de consulta.

1. Em **Módulo**, escolha o módulo: Entidades, Imóveis, Angariações (CMI), Oportunidades de Angariação,
   Procuras e Qualificação, Visitas, Interesses, Propostas, Agentes, Agências ou Equipa (membros).
2. Para mudar a **ordem dos separadores**, use as setas **↑** e **↓** ao lado do nome do separador.
3. Para mudar o **nome** de um separador, escreva o novo nome na caixa do separador.
4. Para mudar a **posição de um campo** dentro do separador, use as setas **↑** e **↓** ao lado do campo.
5. Para passar um campo para **outro separador**, escolha o separador na lista à direita do campo. O campo
   fica no fim desse separador; depois pode subi-lo com **↑**.
6. Para criar um separador novo, carregue em **Acrescentar separador** e mova campos para ele. Um separador
   vazio pode ser removido com **✕**.
7. Carregue em **Guardar**. A alteração fica registada na auditoria.

Para voltar à disposição original do CRM, carregue em **Restaurar disposição de origem**.

Alguns campos só aparecem num dos ecrãs (por exemplo, *Tempo restante* só na consulta e *Palavra-passe* só na
edição); a lista indica-o entre parênteses. Um separador sem campos aplicáveis não aparece.

As secções que mostram registos ligados (por exemplo *Angariações*, *Visitas*, *Ligações* e *Histórico*) não
são campos: aparecem sempre no fim da ficha.

![Disposição dos ecrãs](imagens/47-disposicao-ecras.png)

### Mudar o nome de um campo

1. Em **Configurações → Disposição dos ecrãs**, escolha o módulo.
2. Cada campo tem uma caixa com o nome de origem em cinzento. Escreva lá o nome que prefere
   (por exemplo, *Correio eletrónico* em vez de *Email*).
3. Carregue em **Guardar**. O novo nome aparece na edição, na ficha de consulta, nos **títulos das colunas das
   listas** e no **histórico de alterações**, para todos.

Para voltar ao nome de origem, apague o texto da caixa e guarde. Mudar o nome **não mexe nos dados**: só muda o
que se lê no ecrã. Nos campos compostos (por exemplo, *Proprietários* ou *Partes*), o nome novo aparece como
título por cima da lista.

## A.4 Acrescentar campos

O Administrador pode acrescentar campos novos a qualquer módulo, sem mexer no programa.

1. Em **Configurações → Disposição dos ecrãs**, escolha o módulo.
2. Se tiver alterações por guardar, carregue primeiro em **Guardar**.
3. Carregue em **Acrescentar campo**.
4. Escreva o **Nome do campo** (por exemplo, *Clube de futebol*).
5. Escolha o **Tipo de campo**:
   - *Texto*, *Texto longo*, *Número inteiro*, *Número decimal*, *Valor em euros*, *Data*, *Email*,
     *Link (endereço de site)*, *Telefone*, *Sim / Não*;
   - *Lista suspensa (uma opção)* ou *(várias opções)*: as opções acrescentam-se depois em
     **Listas de valores**, numa lista com o mesmo nome do campo;
   - *Ligação a um registo de outro módulo* (ou *a vários registos*): escolha em **Liga a registos de** o
     módulo (por exemplo, *Imóveis*). Na ficha aparece a ligação para abrir esse registo. Cada pessoa só vê e
     só pode escolher os registos a que tem acesso.
6. Escolha o **Separador** onde o campo fica. Depois pode mudá-lo de sítio como os outros campos.
7. Diga se o **preenchimento é obrigatório** e, se quiser, escreva um **texto de ajuda**.
8. Carregue em **Criar campo**.

![Campos acrescentados](imagens/48-campos-acrescentados.png)

Para alterar um campo acrescentado, carregue em **Editar campo** ao lado dele. Pode mudar o nome, o
preenchimento obrigatório e a ajuda. O **tipo não muda** depois de criado, para não estragar os valores já
gravados. Se precisar de outro tipo, crie um campo novo.

**Desativar e remover (para nunca perder dados):**

- **Desativar** esconde o campo de todos os ecrãs, mas os valores já gravados ficam guardados. Os campos
  desativados aparecem em *Campos desativados*, onde pode **Reativar** um campo, e os valores voltam a aparecer.
- **Remover** só é possível enquanto nenhum registo tiver um valor nesse campo.

As alterações aos campos ficam registadas na auditoria. Os valores dos campos ficam no histórico de cada
registo, como os outros campos.

### Mostrar um campo acrescentado nas listas e nos filtros

Ao criar ou editar um campo acrescentado, há duas escolhas:

- **Mostrar como coluna na lista** — o campo passa a ser uma coluna da lista do módulo (no telemóvel aparece
  em cada cartão).
- **Usar nos filtros da lista** — aparece um filtro novo na barra da lista:
  - texto, email, link e telefone: uma caixa onde se escreve parte do valor;
  - listas suspensas e Sim / Não: uma lista para escolher a opção;
  - números, valores em euros e datas: duas caixas, **desde** e **até**.

As ligações a outros registos e os campos calculados não podem ser filtros.

Os filtros valem também no **Quadro** e na **Exportar**. Cada pessoa só vê os registos a que tem acesso.

Onde a lista não é uma tabela, os campos aparecem assim:

- **Guiões e objeções** (Apoio à Angariação): numa linha por baixo de cada cartão, por exemplo
  «Nível: 3 · Testada: Sim». Só aparecem os campos que têm valor.
- **Reuniões de angariação**: na lista de reuniões dentro da oportunidade (aqui não há filtros).
- **Agenda**: por baixo de cada compromisso, nas vistas Dia, Semana e Lista. Os filtros ficam na barra da
  Agenda. **Atenção:** como estes campos só existem nos compromissos, quando um destes filtros está preenchido
  a Agenda mostra **só os compromissos** que lhe obedecem; as visitas, as tarefas e os aniversários voltam a
  aparecer quando limpar o filtro.
- **Agentes e Agências**: como nos outros módulos, em colunas da tabela e filtros na barra.

![Campo acrescentado nos compromissos da Agenda, com o filtro](imagens/140-agenda-campos-acrescentados.png)

![Campo acrescentado nos cartões dos guiões](imagens/141-guioes-campos-acrescentados.png)

![Colunas e filtros acrescentados na lista dos Imóveis](imagens/134-colunas-filtros-lista.png)

![As mesmas colunas no telemóvel](imagens/136-colunas-telemovel.png)

### Campos calculados

Um campo **calculado** faz uma conta com outros campos do mesmo registo (por exemplo, *Preço com obras* =
Preço + Valor das obras). Ninguém o preenche: o CRM calcula-o sempre que o registo é mostrado, por isso está
sempre certo.

1. Em **Acrescentar campo**, escreva o nome e escolha o tipo **Calculado (fórmula)**.
2. Construa a **Fórmula**:
   - para pôr um campo, escolha-o em **Inserir campo na fórmula** (aparece entre parênteses retos, por
     exemplo `[preco]`);
   - entre os campos escreva as operações: `+` somar, `-` subtrair, `*` multiplicar, `/` dividir; pode usar
     números (por exemplo `0,05`) e parênteses;
   - por baixo aparece a fórmula com os nomes, para confirmar (por exemplo *Fica: [Preço] + [Valor das obras]*).
3. Em **Mostrar o resultado como**, escolha *Número inteiro*, *Número com 2 casas decimais* ou *Valor em euros*.
4. Se quiser, escolha **Mostrar como coluna na lista**.
5. Carregue em **Criar campo**. Se a fórmula tiver um erro, aparece a explicação a vermelho.

![Criar um campo calculado](imagens/133-campo-calculado.png)

Com datas:

- uma data menos outra dá o **número de dias** entre elas;
- `hoje` é a data de hoje (por exemplo, nas Angariações, `hoje - [data_inicio]` dá os dias desde o início do
  contrato).

Regras para não haver contas enganadas:

- se faltar algum valor, o resultado fica **vazio** (nunca aparece como zero);
- dividir por zero também dá resultado vazio;
- um campo calculado não pode usar-se a si próprio nem a outros calculados;
- um campo que esteja a ser usado numa fórmula não se pode remover (altere primeiro a fórmula).

O resultado aparece na ficha, na lista (se escolher) e nos **Relatórios**, como coluna de valores.

![Campo calculado na ficha do imóvel](imagens/135-calculado-na-ficha.png)

## A.5 Menu lateral

O Administrador pode arrumar o menu do lado esquerdo à medida da empresa. As alterações valem para todos os
utilizadores.

1. Abra **Configurações → Menu lateral**.
2. Para mudar o **nome de um grupo** (por exemplo, *Geral*), escreva o novo nome na caixa do grupo.
3. Use as setas **↑** e **↓** ao lado do grupo para o subir ou descer no menu.
4. Em cada módulo pode:
   - mudar o **nome no menu** (por exemplo, *Clientes* em vez de *Entidades*);
   - usar **↑** e **↓** para o mudar de posição dentro do grupo;
   - escolher noutra lista suspensa o **grupo** para onde o quer mudar;
   - marcar **Esconder** para o tirar do menu.
5. Para criar um grupo novo, carregue em **Novo grupo**, dê-lhe um nome e mude para lá os módulos que quiser.
6. Carregue em **Gravar**. O menu muda para todos.

![Configuração do menu lateral](imagens/110-menu-lateral-configuracao.png)

Bom saber:

- **Esconder um módulo só o tira do menu.** As permissões continuam iguais: cada pessoa continua a ver no menu
  apenas os módulos a que tem acesso.
- As **Configurações** nunca se podem esconder, para não ficar sem forma de voltar atrás.
- Os grupos que ficarem vazios desaparecem quando grava.
- Para voltar ao menu de origem, carregue em **Repor de origem** e confirme.
- Cada alteração fica registada na auditoria (quem mudou e o que estava antes).
- Quando aparecer um módulo novo numa atualização da aplicação, ele entra no seu grupo de origem. Depois pode
  mudá-lo de sítio.

## A.6 Manual dentro da aplicação

Este manual também se lê dentro da aplicação, no PC e no telemóvel:

- carregue no botão **?** no canto de cima, ao lado do sino; ou
- abra **Manual** no menu lateral (grupo *Sistema*).

Abre-se o índice. Carregue no capítulo que quer ler. Para voltar, use **← Índice do manual**. O manual está
disponível para todos os utilizadores e é atualizado sempre que a aplicação é atualizada.

![Manual na aplicação](imagens/111-manual-na-aplicacao.png)

![Manual no telemóvel](imagens/112-manual-telemovel.png)

## A.7 Códigos postais e localizações oficiais

**Distritos, concelhos e freguesias** vêm da lista oficial **CAOP 2025** da Direção-Geral do Território
(29 distritos e ilhas, 308 concelhos, 3259 freguesias, já com as freguesias repostas em 2025). O CRM instala-a
sozinho; não tem de fazer nada.

Os **códigos postais** vêm do ficheiro oficial dos CTT, que tem de descarregar com a sua conta dos CTT (não pode
ir no código do CRM). Com eles carregados, nos campos **Código postal** das moradas basta escrever o código, a rua
ou a localidade e escolher da lista: o CRM preenche a localidade e escolhe o distrito e o concelho.

Enquanto a lista não for carregada, o campo **Código postal** avisa «A lista de códigos postais dos CTT ainda
não foi carregada neste CRM». O carregamento faz-se **uma vez em cada instalação** (o ficheiro não vem com o CRM).

Para carregar ou atualizar (por exemplo, uma vez por ano):

1. No site dos CTT, entre na sua conta e descarregue o ficheiro **todos_cp.zip** (área dos códigos postais →
   descarregar ficheiros). Não precisa de o abrir.
2. No CRM, abra **Configurações → Códigos postais**.
3. Em **Ficheiro dos CTT**, escolha o **todos_cp.zip** e carregue em **Importar**. Demora cerca de meio minuto.
4. No fim aparece quantos códigos ficaram carregados e a data.

Importar de novo substitui a lista anterior (se importou antes de 16/12/2026, importe outra vez para ficarem
todas as ruas de cada código); as moradas já gravadas não mudam. Se o ficheiro não for o dos CTT,
aparece uma mensagem e a lista que estava fica igual. A importação fica registada na auditoria.

## A.8 Versão instalada

Cada atualização do CRM tem uma **versão** no formato **ano.mês.dia-número** (por exemplo **2026.12.16-1** = 1.ª
atualização de 16/12/2026). A lista de versões e do que mudou em cada uma está em `documentacao/VERSOES.md`.

1. No fundo do menu lateral aparece **«Versão 2026.12.16-1»** (e, entre parênteses, um código interno).
2. Depois de instalar uma atualização na VPS, confirme que a versão é a indicada para essa atualização.
3. Se o servidor já tiver uma versão mais recente do que a que está no ecrã, aparece no topo um aviso
   **«Há uma versão nova do CRM»**. Carregue em **Atualizar agora**: o CRM vai buscar a versão nova e recarrega.
   (Um simples recarregar da página pode continuar a mostrar a versão antiga — use o botão.)
4. Se depois disso a versão continuar a não ser a indicada, a instalação na VPS não terminou bem: copie as últimas
   linhas do comando de instalação e envie-as.

O aviso aparece também no telemóvel e é verificado ao abrir o CRM, ao voltar a ele e a cada 5 minutos.
