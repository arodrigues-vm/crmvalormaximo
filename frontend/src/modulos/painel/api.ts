import { pedido } from '../../api/cliente'

export interface WidgetPref {
  chave: string
  ativo: boolean
  titulo: string
  nome?: string
  descricao?: string
}

export interface Disposicao {
  personalizado: boolean
  widgets: WidgetPref[]
  contadores: string[]
  contadores_disponiveis: { chave: string; nome: string }[]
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
  guardar: (d: { widgets: WidgetPref[]; contadores: string[] }) =>
    pedido<Disposicao>('/api/painel/', { method: 'PUT', json: d }),
  repor: () => pedido<Disposicao>('/api/painel/repor/', { method: 'POST' }),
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
