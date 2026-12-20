# 18. Equipa, Agentes e Agências

## 18.A Equipa

A **Equipa** são as pessoas da agência que usam o CRM (consultores, responsáveis, assistentes,
administradores). Cada membro tem uma conta individual para entrar. Abra **Equipa** no menu (secção
*Organização*).

### Ver a equipa

- A lista mostra nome, perfil, equipa, função e contacto. Por omissão aparecem só os membros **ativos**; use o
  filtro *Situação* para ver os desativados.
- Pesquise pelo nome ou email e filtre por equipa ou perfil.
- Todos podem consultar a lista; **só o Administrador** cria e altera membros.

### Acrescentar um membro (Administrador)

1. Carregue em **+ Novo membro**.
2. Em **Dados profissionais**: nome, função, identificação profissional, NIF, telefone e **equipa**.
3. Em **Acesso ao CRM**: o **email** com que vai entrar, o **perfil** (Administrador, Responsável de Equipa,
   Consultor, Assistente — decide o que pode ver e fazer) e uma **palavra-passe inicial** (mínimo 12
   caracteres). Entregue-a à pessoa de forma segura; ela pode mudá-la depois em «Esqueci-me da palavra-passe».
4. Carregue em **Guardar**.

### Alterar, desativar e repor os dois passos

- **Editar** permite mudar os dados, o perfil, a equipa ou definir uma **nova palavra-passe**.
- Quando alguém sai da agência, mude **Pode entrar no CRM** para *Não*: deixa de conseguir entrar, mas os
  registos e o histórico ficam. Depois passe os registos dessa pessoa a outro responsável (ver abaixo).
- Se alguém perder o telemóvel, use **Repor dois passos** na ficha do membro.
- Não é possível desativar nem mudar o perfil da sua própria conta (para não ficar sem acesso por engano).

### Equipas

No separador **Equipas** cria, corrige o nome (**Mudar nome**) e desativa as equipas (por exemplo, *Equipa
Norte*). O Responsável de Equipa vê e
gere os registos dos membros da sua equipa.

### Responsável de cada registo

Nas fichas de **Imóveis** e **Entidades**, o campo **Responsável** indica quem acompanha o registo. Ao criar,
fica quem cria (*Eu próprio*). Para passar a outra pessoa, edite o registo e escolha-a na lista:

- o **Administrador** pode escolher qualquer membro ativo;
- o **Responsável de Equipa** escolhe entre os membros da sua equipa;
- o **Consultor** não vê este campo (não passa registos a outros).

A mudança fica no histórico do registo e na auditoria. Para transferir ou partilhar com motivo e pedidos de
autorização, use o bloco **Responsável e partilhas** da ficha (capítulo [26](26-partilhar-transferir.md)).

# Agentes e Agências

**Agentes** são profissionais imobiliários — da nossa agência ou de outras — com quem trabalhamos (por exemplo,
nas visitas: o agente do comprador e o agente do imóvel). Um agente **não é** um utilizador da aplicação: não
entra no CRM nem tem permissões. **Agências** são as empresas a que os agentes pertencem.

Referências: AGT-000001 (agentes) e AGC-000001 (agências).

## 18.1 Registar a nossa agência (uma vez)

1. Abra **Agências** no menu (secção *Organização*) e carregue em **+ Nova agência**.
2. Escreva o nome (por exemplo «Valor Máximo»), escolha o **tipo *Própria*** e preencha NIF, licença AMI,
   contactos e morada (na localização bastam o distrito e o concelho; a freguesia é opcional).
3. Carregue em **Guardar**.

O tipo *Própria* é importante: os clientes dos agentes desta agência geram interesses automáticos nas visitas.

## 18.2 Registar uma agência externa ou da rede

Igual ao anterior, escolhendo o tipo **Rede** ou **Externa**.

## 18.3 Registar um agente

1. Abra **Agentes** e carregue em **+ Novo agente**.
2. Preencha o nome, o **tipo de agente** (*Agente da rede* ou *Agente externo*), NIF, telefone e email.
3. Em **Agência**, escreva parte do nome e escolha-a.
4. Carregue em **Guardar**.

Os agentes são sempre pessoas **de fora** da nossa equipa (da rede ou de outras agências). Os nossos consultores
estão em **Equipa** (secção 18.A), por isso a ficha do agente já não tem o campo «Utilizador da aplicação».

O **tipo de agente** é importante: é por ele que o CRM sabe se o agente é *da Rede* ou *Externo*. Nos imóveis,
visitas, propostas e transações, quando escolhe um agente, só aparecem os do tipo certo. Confirme que cada agente
tem o tipo correto. O antigo tipo «Consultor» foi desativado (os agentes que o tinham mantêm-no até o mudar).

## 18.4 Listas, pesquisa e inativação

- Pesquise por nome, NIF, email, telefone ou (nos agentes) pelo nome da agência; filtre por tipo de agente e
  tipo de agência. As listas estão ordenadas por nome.
- Quando deixa de trabalhar com um agente ou agência, mude o **Status** para *Inativo* em vez de eliminar.
- Na ficha da agência vê os agentes que lhe pertencem.
- Os tipos de agente, tipos de agência e status são listas editáveis pelo Administrador (anexo A).
- Os campos acrescentados pelo Administrador podem aparecer como colunas e filtros destas listas (anexo A).

## 18.5 Quem pode fazer o quê

Por omissão, todos podem **consultar** agentes e agências. O **Consultor** pode **criar** agentes e agências e
**editar os que criou**; o Responsável de Equipa e o Administrador editam todos. O Administrador pode alterar
estas permissões.

## Comissão habitual de cada membro

Na ficha de cada membro da **Equipa** (botão **Editar**), o separador **Comissão habitual** define como o
consultor costuma receber:

- **Percentagem de cada componente** — indique a % da componente angariação e a % da componente venda que vai
  para o consultor (o resto fica para a agência);
- **Valor fixo para a agência (o resto para o consultor)** — indique o valor (€) que fica para a agência.

O CRM propõe estes valores sempre que se apura uma comissão (capítulo 11), onde podem ser mudados caso a caso.
