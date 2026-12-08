import { pedido } from '../../api/cliente'

export interface WidgetPref {
  chave: string
  ativo: boolean
  titulo: string
  /** Largura numa grelha de 12 colunas: '1/4', '1/3', '1/2', '2/3', '3/4' ou '1' (toda). */
  largura?: string
  /** 'auto', 'pequena', 'media' ou 'grande'. */
  altura?: string
  /** Cor de fundo do quadro e dos campos (cartões) dentro dele: 'normal', 'dourado', 'azul'… */
  fundo?: string
  fundo_campos?: string
  /** Só no quadro «Contadores»: cor de fundo de cada contador. */
  fundos?: Record<string, string>
  nome?: string
  descricao?: string
}

export interface Opcao {
  valor: string
  nome: string
}

export interface Disposicao {
  personalizado: boolean
  /** De onde vem a disposição: escolha da pessoa, de partida do perfil, ou de origem. */
  origem?: 'pessoal' | 'perfil' | 'sistema'
  /** O perfil da pessoa tem um Dashboard de partida definido pelo Administrador. */
  perfil_definido?: boolean
  widgets: WidgetPref[]
  contadores: string[]
  contadores_disponiveis: { chave: string; nome: string }[]
  larguras: Opcao[]
  alturas: Opcao[]
  /** Cores de fundo; `forte` = tom forte, com texto branco (D-75). */
  fundos: (Opcao & { forte?: boolean })[]
}

export interface DisposicaoPerfil extends Disposicao {
  perfil: string
  nome_perfil: string
  /** Quantas pessoas deste perfil têm um Dashboard pessoal (não veem o de partida). */
  pessoais: number
}

export interface EscolhaPainel {
  widgets: WidgetPref[]
  contadores: string[]
}

export interface Contador {
  chave?: string
  nome: string
  n: number
  caminho: string
}

export interface Item {
  titulo: string
  data: string | null
  inicio?: string | null
  hora?: string | null
  caminho: string
  detalhe?: string
  origem?: string
}

export interface DadosWidget {
  contadores?: Contador[]
  itens?: (Item | Contador)[]
  dias?: number
}

export interface Comissoes {
  acesso: boolean
  apuradas: string | null
  media: string | null
  n_apuradas: number
  n_zero: number
  n_por_apurar: number
  n_sem_acesso: number
}

export interface Metricas {
  volume_total: string
  n_transacoes: number
  ticket_medio: string | null
  comissoes: Comissoes
  pagas_consultores: string | null
  volume_este_mes?: string
  periodo?: { inicio: string; fim: string }
  acesso_transacoes?: boolean
}

export interface Contagem {
  chave: string
  nome: string
  caminho: string
  linhas: { nome: string; n: number }[]
  total: number
}

export interface Estatisticas {
  metricas: Metricas
  evolucao: (Metricas & { mes: string })[]
  contagens: Contagem[]
  filtros: { equipas: { id: number; nome: string }[]; pessoas: { id: number; nome: string }[] }
}

const q = (p: Record<string, string>) => {
  const s = new URLSearchParams(Object.entries(p).filter(([, v]) => v)).toString()
  return s ? `?${s}` : ''
}

export const painelApi = {
  disposicao: () => pedido<Disposicao>('/api/painel/'),
  guardar: (d: EscolhaPainel) => pedido<Disposicao>('/api/painel/', { method: 'PUT', json: d }),
  repor: () => pedido<Disposicao>('/api/painel/repor/', { method: 'POST' }),
  perfil: (perfil: string) => pedido<DisposicaoPerfil>(`/api/painel/perfis/${perfil}/`),
  guardarPerfil: (perfil: string, d: EscolhaPainel & { aplicar_a_todos?: boolean }) =>
    pedido<DisposicaoPerfil>(`/api/painel/perfis/${perfil}/`, { method: 'PUT', json: d }),
  reporPerfil: (perfil: string) => pedido<DisposicaoPerfil>(`/api/painel/perfis/${perfil}/`, { method: 'DELETE' }),
  widget: <T = DadosWidget>(chave: string, p: Record<string, string> = {}) =>
    pedido<T>(`/api/painel/widgets/${chave}/${q(p)}`),
  estatisticas: (p: Record<string, string>) => pedido<Estatisticas>(`/api/estatisticas/${q(p)}`),
}

/** Períodos rápidos (datas civis em Lisboa, calculadas no navegador só para preencher o filtro). */
export function periodoRapido(tipo: 'mes' | 'ano' | '12meses', hoje = new Date()): { inicio: string; fim: string } {
  const iso = (d: Date) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  const fim = iso(hoje)
  if (tipo === 'mes') return { inicio: iso(new Date(hoje.getFullYear(), hoje.getMonth(), 1)), fim }
  if (tipo === 'ano') return { inicio: iso(new Date(hoje.getFullYear(), 0, 1)), fim }
  return { inicio: iso(new Date(hoje.getFullYear() - 1, hoje.getMonth() + 1, 1)), fim }
}
