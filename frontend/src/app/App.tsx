/* eslint-disable react-refresh/only-export-components -- ficheiro de definição de rotas */
import { RelatorioAngariacao } from '../modulos/angariacoes/relatorio/RelatorioAngariacao'
import { RelatorioPublico } from '../modulos/angariacoes/relatorio/RelatorioPublico'
import { Navigate, Outlet, useLocation, type RouteObject } from 'react-router-dom'

import type { Operacao } from '../api/cliente'

import { EntidadeEditar, EntidadeNova } from '../modulos/entidades/EntidadeFormulario'
import { EntidadeConsulta } from '../modulos/entidades/EntidadeConsulta'
import { EntidadesLista } from '../modulos/entidades/EntidadesLista'
import { AngariacaoConsulta } from '../modulos/angariacoes/AngariacaoConsulta'
import { AngariacaoEditar, AngariacaoNova } from '../modulos/angariacoes/AngariacaoFormulario'
import { AngariacoesLista } from '../modulos/angariacoes/AngariacoesLista'
import { Configuracoes } from '../modulos/configuracoes/Configuracoes'
import { DashboardPerfis } from '../modulos/configuracoes/DashboardPerfis'
import { Disposicoes } from '../modulos/configuracoes/Disposicoes'
import { ListasValores } from '../modulos/configuracoes/ListasValores'
import { MenuLateral } from '../modulos/configuracoes/MenuLateral'
import { Manual } from '../modulos/manual/Manual'
import { Agenda } from '../modulos/agenda/Agenda'
import { CompromissoConsulta } from '../modulos/agenda/CompromissoConsulta'
import { CompromissoEditar, CompromissoNovo } from '../modulos/agenda/CompromissoFormulario'
import { ModelosTarefa } from '../modulos/configuracoes/ModelosTarefa'
import { ConfigEmails } from '../modulos/comunicacao/ConfigEmails'
import { Relatorios } from '../modulos/relatorios/Relatorios'
import { ApoioAngariacao } from '../modulos/apoio-angariacao/ApoioAngariacao'
import { GuiaoEditar, GuiaoFicha, GuiaoNovo, GuioesLista } from '../modulos/apoio-angariacao/Guioes'
import { Contactar } from '../modulos/apoio-angariacao/Contactar'
import { Metodo } from '../modulos/apoio-angariacao/Metodo'
import { ReuniaoEditar, ReuniaoFicha, ReuniaoNova } from '../modulos/apoio-angariacao/Reunioes'
import { EstatisticasAngariacao } from '../modulos/apoio-angariacao/Estatisticas'
import { Importacao } from '../modulos/importacao/Importacao'
import { ConfigProtecaoDados } from '../modulos/rgpd/ConfigProtecaoDados'
import { LoteImportacao } from '../modulos/importacao/Lote'
import { Sugestoes } from '../modulos/apoio-angariacao/Sugestoes'
import { ObjecaoEditar, ObjecaoFicha, ObjecaoNova, ObjecoesLista } from '../modulos/apoio-angariacao/Objecoes'
import { Reuniao } from '../modulos/apoio-angariacao/Reuniao'
import { SimulacaoEditar, SimulacaoNova, Treino } from '../modulos/apoio-angariacao/Treino'
import { Automacoes } from '../modulos/notificacoes/Automacoes'
import { ConfigNotificacoes } from '../modulos/notificacoes/ConfigNotificacoes'
import { EnvioConsulta } from '../modulos/comunicacao/EnvioConsulta'
import { EnvioEditar, EnvioNovo } from '../modulos/comunicacao/EnvioFormulario'
import { EnviosLista } from '../modulos/comunicacao/EnviosLista'
import { ConfigPlanos } from '../modulos/marketing-entidades/ConfigPlanos'
import { InscricaoConsulta } from '../modulos/marketing-entidades/InscricaoConsulta'
import { InscricoesLista } from '../modulos/marketing-entidades/InscricoesLista'
import { PlanoConsulta } from '../modulos/marketing/PlanoConsulta'
import { PlanoEditar } from '../modulos/marketing/PlanoEditar'
import { PlanosLista } from '../modulos/marketing/PlanosLista'
import { CodigosPostais } from '../modulos/configuracoes/CodigosPostais'
import { Parametros } from '../modulos/configuracoes/Parametros'
import { TarefaConsulta } from '../modulos/tarefas/TarefaConsulta'
import { TarefaEditar, TarefaNova } from '../modulos/tarefas/TarefaFormulario'
import { TarefasCentral } from '../modulos/tarefas/TarefasCentral'
import { TarefasLista } from '../modulos/tarefas/TarefasLista'
import { ImoveisLista } from '../modulos/imoveis/ImoveisLista'
import { ImovelConsulta } from '../modulos/imoveis/ImovelConsulta'
import { ImovelEditar, ImovelNovo } from '../modulos/imoveis/ImovelFormulario'
import { OportunidadeConsulta } from '../modulos/oportunidades/OportunidadeConsulta'
import { OportunidadeEditar, OportunidadeNova } from '../modulos/oportunidades/OportunidadeFormulario'
import { OportunidadesLista } from '../modulos/oportunidades/OportunidadesLista'
import { EquipasLista, MembroConsulta, MembroEditar, MembroNovo, MembrosLista } from '../modulos/equipa/Equipa'
import { PropostaConsulta } from '../modulos/propostas/PropostaConsulta'
import { PropostaEditar, PropostaNova } from '../modulos/propostas/PropostaFormulario'
import { PropostasLista } from '../modulos/propostas/PropostasLista'
import { ComissaoConsulta } from '../modulos/comissoes/ComissaoConsulta'
import { ComissaoEditar } from '../modulos/comissoes/ComissaoFormulario'
import { ComissoesLista } from '../modulos/comissoes/ComissoesLista'
import { DocumentoConsulta } from '../modulos/faturacao/DocumentoConsulta'
import { DocumentoEditar, DocumentoNovo } from '../modulos/faturacao/DocumentoFormulario'
import { DocumentosLista } from '../modulos/faturacao/DocumentosLista'
import { TransacaoConsulta } from '../modulos/transacoes/TransacaoConsulta'
import { TransacaoEditar, TransacaoNova } from '../modulos/transacoes/TransacaoFormulario'
import { TransacoesLista } from '../modulos/transacoes/TransacoesLista'
import {
  AgenciaConsulta,
  AgenciaEditar,
  AgenciaNovo,
  AgenciasLista,
  AgenteConsulta,
  AgenteEditar,
  AgenteNovo,
  AgentesLista,
} from '../modulos/agentes/Paginas'
import { Documentos } from '../modulos/documentos/Documentos'
import { Responsaveis } from '../modulos/responsaveis/Responsaveis'
import { GlossarioLista, TermoConsulta, TermoEditar, TermoNovo } from '../modulos/glossario/Paginas'
import { InteresseConsulta } from '../modulos/visitas/InteresseConsulta'
import { InteresseEditar, InteresseNovo } from '../modulos/visitas/InteresseFormulario'
import { InteressesLista } from '../modulos/visitas/InteressesLista'
import { VisitaConsulta } from '../modulos/visitas/VisitaConsulta'
import { VisitaEditar, VisitaNova } from '../modulos/visitas/VisitaFormulario'
import { VisitasLista } from '../modulos/visitas/VisitasLista'
import { ProcuraConsulta } from '../modulos/procuras/ProcuraConsulta'
import { ProcuraEditar, ProcuraNova } from '../modulos/procuras/ProcuraFormulario'
import { ProcurasLista } from '../modulos/procuras/ProcurasLista'
import { ConfigurarMfa } from '../paginas/ConfigurarMfa'
import { Conta } from '../paginas/Conta'
import { Dashboard } from '../paginas/Dashboard'
import { Estatisticas } from '../modulos/painel/Estatisticas'
import { Entrar } from '../paginas/Entrar'
import { DefinirPassword, PedirRecuperacao } from '../paginas/Recuperar'
import { Layout } from './Layout'
import { useSessao } from './sessao'

function AreaProtegida() {
  const { utilizador, aCarregar } = useSessao()
  const local = useLocation()
  if (aCarregar) return <p className="a-carregar">A carregar…</p>
  if (!utilizador) return <Navigate to="/entrar" replace state={{ de: local.pathname }} />
  if (utilizador.mfa_configuracao_pendente) return <ConfigurarMfa />
  return (
    <Layout>
      <Outlet />
    </Layout>
  )
}

/** Exige permissão de consulta no módulo (a API volta a verificar sempre). */
function ExigeModulo({ modulo, operacao = 'consultar' }: { modulo: string; operacao?: Operacao }) {
  const { pode } = useSessao()
  if (!pode(modulo, operacao)) return <p className="aviso">Não tem acesso a este módulo.</p>
  return <Outlet />
}

export const rotas: RouteObject[] = [
  { path: '/entrar', element: <Entrar /> },
  { path: '/recuperar', element: <PedirRecuperacao /> },
  { path: '/recuperar/:uid/:token', element: <DefinirPassword /> },
  { path: '/relatorio/:codigo', element: <RelatorioPublico /> },
  {
    element: <AreaProtegida />,
    children: [
      { index: true, element: <Dashboard /> },
      { path: 'estatisticas', element: <Estatisticas /> },
      {
        path: 'importacao',
        element: <ExigeModulo modulo="importacao" />,
        children: [
          { index: true, element: <Importacao /> },
          { path: ':id', element: <LoteImportacao /> },
        ],
      },
      {
        path: 'relatorios',
        element: <ExigeModulo modulo="relatorios" />,
        children: [{ index: true, element: <Relatorios /> }],
      },
      {
        path: 'entidades',
        element: <ExigeModulo modulo="entidades" />,
        children: [
          { index: true, element: <EntidadesLista /> },
          { path: 'nova', element: <EntidadeNova /> },
          { path: ':id', element: <EntidadeConsulta /> },
          { path: ':id/editar', element: <EntidadeEditar /> },
        ],
      },
      {
        path: 'imoveis',
        element: <ExigeModulo modulo="imoveis" />,
        children: [
          { index: true, element: <ImoveisLista /> },
          { path: 'novo', element: <ImovelNovo /> },
          { path: ':id', element: <ImovelConsulta /> },
          { path: ':id/editar', element: <ImovelEditar /> },
        ],
      },
      {
        path: 'angariacoes',
        element: <ExigeModulo modulo="angariacoes" />,
        children: [
          { index: true, element: <AngariacoesLista /> },
          { path: 'nova', element: <AngariacaoNova /> },
          { path: ':id', element: <AngariacaoConsulta /> },
          { path: ':id/editar', element: <AngariacaoEditar /> },
          { path: ':id/relatorio', element: <RelatorioAngariacao /> },
        ],
      },
      {
        path: 'agentes',
        element: <ExigeModulo modulo="agentes" />,
        children: [
          { index: true, element: <AgentesLista /> },
          { path: 'novo', element: <AgenteNovo /> },
          { path: ':id', element: <AgenteConsulta /> },
          { path: ':id/editar', element: <AgenteEditar /> },
        ],
      },
      {
        path: 'agencias',
        element: <ExigeModulo modulo="agencias" />,
        children: [
          { index: true, element: <AgenciasLista /> },
          { path: 'novo', element: <AgenciaNovo /> },
          { path: ':id', element: <AgenciaConsulta /> },
          { path: ':id/editar', element: <AgenciaEditar /> },
        ],
      },
      {
        path: 'glossario',
        element: <ExigeModulo modulo="glossario" />,
        children: [
          { index: true, element: <GlossarioLista /> },
          { path: 'novo', element: <TermoNovo /> },
          { path: ':id', element: <TermoConsulta /> },
          { path: ':id/editar', element: <TermoEditar /> },
        ],
      },
      {
        path: 'documentos',
        element: <ExigeModulo modulo="documentos" />,
        children: [{ index: true, element: <Documentos /> }],
      },
      {
        path: 'propostas',
        element: <ExigeModulo modulo="propostas" />,
        children: [
          { index: true, element: <PropostasLista /> },
          { path: 'nova', element: <PropostaNova /> },
          { path: ':id', element: <PropostaConsulta /> },
          { path: ':id/editar', element: <PropostaEditar /> },
        ],
      },
      {
        path: 'transacoes',
        element: <ExigeModulo modulo="transacoes" />,
        children: [
          { index: true, element: <TransacoesLista /> },
          { path: 'nova', element: <TransacaoNova /> },
          { path: ':id', element: <TransacaoConsulta /> },
          { path: ':id/editar', element: <TransacaoEditar /> },
        ],
      },
      {
        path: 'agenda',
        element: <ExigeModulo modulo="agenda" />,
        children: [
          { index: true, element: <Agenda /> },
          { path: 'compromissos/novo', element: <CompromissoNovo /> },
          { path: 'compromissos/:id', element: <CompromissoConsulta /> },
          { path: 'compromissos/:id/editar', element: <CompromissoEditar /> },
        ],
      },
      {
        path: 'comunicacao',
        element: <ExigeModulo modulo="comunicacao" />,
        children: [
          { index: true, element: <EnviosLista /> },
          { path: 'novo', element: <EnvioNovo /> },
          { path: ':id', element: <EnvioConsulta /> },
          { path: ':id/editar', element: <EnvioEditar /> },
        ],
      },
      {
        path: 'marketing-entidades',
        element: <ExigeModulo modulo="marketing-entidades" />,
        children: [
          { index: true, element: <InscricoesLista /> },
          { path: ':id', element: <InscricaoConsulta /> },
        ],
      },
      {
        path: 'marketing-imoveis',
        element: <ExigeModulo modulo="marketing-imoveis" />,
        children: [
          { index: true, element: <PlanosLista /> },
          { path: ':id', element: <PlanoConsulta /> },
          { path: ':id/editar', element: <PlanoEditar /> },
        ],
      },
      {
        path: 'tarefas',
        element: <ExigeModulo modulo="tarefas" />,
        children: [
          { index: true, element: <TarefasCentral /> },
          { path: 'nova', element: <TarefaNova /> },
          { path: ':id', element: <TarefaConsulta /> },
          { path: ':id/editar', element: <TarefaEditar /> },
        ],
      },
      {
        path: 'pos-venda',
        element: <ExigeModulo modulo="pos-venda" />,
        children: [
          { index: true, element: <TarefasLista /> },
          { path: 'nova', element: <TarefaNova posVenda /> },
          { path: ':id', element: <TarefaConsulta /> },
          { path: ':id/editar', element: <TarefaEditar /> },
        ],
      },
      {
        path: 'faturacao',
        element: <ExigeModulo modulo="faturacao" />,
        children: [
          { index: true, element: <ComissoesLista /> },
          { path: 'comissoes/:id', element: <ComissaoConsulta /> },
          { path: 'comissoes/:id/editar', element: <ComissaoEditar /> },
          { path: 'documentos', element: <DocumentosLista /> },
          { path: 'documentos/novo', element: <DocumentoNovo /> },
          { path: 'documentos/:id', element: <DocumentoConsulta /> },
          { path: 'documentos/:id/editar', element: <DocumentoEditar /> },
        ],
      },
      { path: 'conta', element: <Conta /> },
      {
        path: 'equipa',
        element: <ExigeModulo modulo="equipa" />,
        children: [
          { index: true, element: <MembrosLista /> },
          { path: 'equipas', element: <EquipasLista /> },
          { path: 'novo', element: <MembroNovo /> },
          { path: ':id', element: <MembroConsulta /> },
          { path: ':id/editar', element: <MembroEditar /> },
        ],
      },
      {
        path: 'visitas',
        element: <ExigeModulo modulo="visitas" />,
        children: [
          { index: true, element: <VisitasLista /> },
          { path: 'nova', element: <VisitaNova /> },
          { path: 'interesses', element: <InteressesLista /> },
          { path: 'interesses/novo', element: <InteresseNovo /> },
          { path: 'interesses/:id', element: <InteresseConsulta /> },
          { path: 'interesses/:id/editar', element: <InteresseEditar /> },
          { path: ':id', element: <VisitaConsulta /> },
          { path: ':id/editar', element: <VisitaEditar /> },
        ],
      },
      {
        path: 'angariacao',
        element: <ExigeModulo modulo="apoio-angariacao" />,
        children: [
          {
            element: <ApoioAngariacao />,
            children: [
              { index: true, element: <Navigate to="guioes" replace /> },
              { path: 'guioes', element: <GuioesLista /> },
              { path: 'objecoes', element: <ObjecoesLista /> },
              { path: 'reuniao', element: <Reuniao /> },
              { path: 'treino', element: <Treino /> },
              { path: 'metodo', element: <Metodo /> },
              { path: 'sugestoes', element: <Sugestoes /> },
              { path: 'estatisticas', element: <EstatisticasAngariacao /> },
            ],
          },
          { path: 'contactar', element: <Contactar /> },
          { path: 'reunioes/nova', element: <ReuniaoNova /> },
          { path: 'reunioes/:id', element: <ReuniaoFicha /> },
          { path: 'reunioes/:id/editar', element: <ReuniaoEditar /> },
          { path: 'guioes/novo', element: <GuiaoNovo /> },
          { path: 'guioes/:id', element: <GuiaoFicha /> },
          { path: 'guioes/:id/editar', element: <GuiaoEditar /> },
          { path: 'objecoes/nova', element: <ObjecaoNova /> },
          { path: 'objecoes/:id', element: <ObjecaoFicha /> },
          { path: 'objecoes/:id/editar', element: <ObjecaoEditar /> },
          { path: 'treino/simulacoes/nova', element: <SimulacaoNova /> },
          { path: 'treino/simulacoes/:id/editar', element: <SimulacaoEditar /> },
        ],
      },
      {
        path: 'oportunidades',
        element: <ExigeModulo modulo="oportunidades" />,
        children: [
          { index: true, element: <OportunidadesLista /> },
          { path: 'nova', element: <OportunidadeNova /> },
          { path: ':id', element: <OportunidadeConsulta /> },
          { path: ':id/editar', element: <OportunidadeEditar /> },
        ],
      },
      {
        path: 'procuras',
        element: <ExigeModulo modulo="procuras" />,
        children: [
          { index: true, element: <ProcurasLista /> },
          { path: 'nova', element: <ProcuraNova /> },
          { path: ':id', element: <ProcuraConsulta /> },
          { path: ':id/editar', element: <ProcuraEditar /> },
        ],
      },
      {
        path: 'configuracoes',
        element: <ExigeModulo modulo="configuracoes" operacao="administrar" />,
        children: [
          {
            element: <Configuracoes />,
            children: [
              { index: true, element: <Navigate to="listas" replace /> },
              { path: 'listas', element: <ListasValores /> },
              { path: 'parametros', element: <Parametros /> },
              { path: 'disposicao', element: <Disposicoes /> },
              { path: 'menu', element: <MenuLateral /> },
              { path: 'dashboard', element: <DashboardPerfis /> },
              { path: 'modelos-tarefa', element: <ModelosTarefa /> },
              { path: 'marketing-entidades', element: <ConfigPlanos /> },
              { path: 'emails', element: <ConfigEmails /> },
              { path: 'notificacoes', element: <ConfigNotificacoes /> },
              { path: 'automacoes', element: <Automacoes /> },
              { path: 'protecao-dados', element: <ConfigProtecaoDados /> },
              { path: 'codigos-postais', element: <CodigosPostais /> },
            ],
          },
        ],
      },
      { path: 'responsaveis', element: <Responsaveis /> },
      { path: 'ajuda', element: <Manual /> },
      { path: 'ajuda/:capitulo', element: <Manual /> },
      { path: '*', element: <p>Página não encontrada.</p> },
    ],
  },
]
