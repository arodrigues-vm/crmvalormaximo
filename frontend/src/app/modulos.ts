// Navegação lateral: os módulos funcionais agrupados por área.
// "disponivel" passa a true à medida que cada fase é implementada.
export interface Modulo {
  chave: string
  nome: string
  caminho: string
  disponivel: boolean
  /** Módulo de permissões, quando é diferente da chave (ex.: Seguimento Compradores usa as de Visitas). */
  permissao?: string
  /** Visível para todos, sem permissão própria (ex.: o Manual). */
  livre?: boolean
}

export interface GrupoModulos {
  nome: string
  modulos: Modulo[]
}

const m = (chave: string, nome: string, disponivel = false): Modulo => ({
  chave,
  nome,
  caminho: chave === 'dashboard' ? '/' : `/${chave}`,
  disponivel,
})

export const GRUPOS: GrupoModulos[] = [
  {
    nome: 'Geral',
    modulos: [m('dashboard', 'Dashboard', true), m('tarefas', 'Tarefas', true), m('agenda', 'Agenda', true)],
  },
  {
    nome: 'Comercial',
    modulos: [
      m('entidades', 'Entidades', true),
      m('imoveis', 'Imóveis', true),
      m('angariacoes', 'Angariações', true),
      m('oportunidades', 'Oportunidades de Angariação', true),
      // Biblioteca e treino da angariação (D-60), com permissões próprias.
      {
        chave: 'angariacao',
        nome: 'Apoio à Angariação',
        caminho: '/angariacao',
        disponivel: true,
        permissao: 'apoio-angariacao',
      },
      m('procuras', 'Procuras e Qualificação', true),
      m('visitas', 'Visitas', true),
      // Interesses dos compradores (D-36), com nome escolhido pelo proprietário (D-45).
      {
        chave: 'seguimento',
        nome: 'Seguimento Compradores',
        caminho: '/visitas/interesses',
        disponivel: true,
        permissao: 'visitas',
      },
      m('propostas', 'Propostas', true),
      m('transacoes', 'Transações', true),
      m('pos-venda', 'Pós-Venda', true),
    ],
  },
  {
    nome: 'Marketing e Comunicação',
    modulos: [
      m('marketing-imoveis', 'Plano de Marketing de Imóveis', true),
      m('marketing-entidades', 'Marketing de Entidades', true),
      m('comunicacao', 'Comunicação', true),
    ],
  },
  {
    nome: 'Finanças e Análise',
    modulos: [
      m('faturacao', 'Faturação e Comissões', true),
      m('estatisticas', 'Estatísticas', true),
      m('relatorios', 'Relatórios', true),
      m('documentos', 'Documentos', true),
    ],
  },
  {
    nome: 'Organização',
    modulos: [
      m('equipa', 'Equipa', true),
      m('agentes', 'Agentes', true),
      m('agencias', 'Agências', true),
      // Pedidos de transferência/partilha por decidir e transferência de todos os registos de uma pessoa (D-76).
      {
        chave: 'responsaveis',
        nome: 'Pedidos e transferências',
        caminho: '/responsaveis',
        disponivel: true,
        livre: true,
      },
    ],
  },
  {
    nome: 'Sistema',
    modulos: [
      m('glossario', 'Glossário', true),
      m('importacao', 'Importação de dados', true),
      { chave: 'manual', nome: 'Manual', caminho: '/ajuda', disponivel: true, livre: true },
      m('configuracoes', 'Configurações', true),
    ],
  },
]
