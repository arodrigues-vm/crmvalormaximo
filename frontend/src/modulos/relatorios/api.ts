import { descarregar, pedido } from '../../api/cliente'

export interface ColunaRel {
  chave: string
  nome: string
  tipo: 'texto' | 'numero' | 'moeda' | 'data' | 'momento' | 'sim_nao' | 'hora'
  lista: string | null
  ordenavel: boolean
  periodo: boolean
}

export interface EcraRel {
  ecra: string
  nome: string
  pode_exportar: boolean
  colunas: ColunaRel[]
  omissao: string[]
  opcoes: Record<string, { id: number; nome: string }[]>
  tem_responsavel: boolean
}

export interface Filtros {
  periodo?: { campo: string; de: string; ate: string }
  listas?: Record<string, number[]>
  responsaveis?: number[]
}

export interface Definicao {
  ecra: string
  colunas: string[]
  filtros: Filtros
  ordem: { coluna: string; desc: boolean }[]
}

export interface Previa {
  colunas: ColunaRel[]
  linhas: (string | number | boolean | null)[][]
  total: number
  totais: (string | null)[]
}

export interface ModeloRel extends Definicao {
  id: number
  nome: string
  descricao: string
  todos: boolean
  partilhada_com: number[]
  responsavel_nome: string
  meu: boolean
}

const M = '/api/relatorios/modelos/'
export const relatoriosApi = {
  catalogo: () => pedido<EcraRel[]>('/api/relatorios/catalogo/'),
  gerar: (d: Definicao) => pedido<Previa>('/api/relatorios/gerar/', { json: d }),
  exportar: (d: Definicao & { formato: string; titulo: string }) =>
    descarregar('/api/relatorios/exportar/', { json: d }),
  modelos: () => pedido<ModeloRel[]>(M),
  criar: (d: Partial<ModeloRel>) => pedido<ModeloRel>(M, { json: d }),
  atualizar: (id: number, d: Partial<ModeloRel>) => pedido<ModeloRel>(`${M}${id}/`, { method: 'PATCH', json: d }),
  apagar: (id: number) => pedido<void>(`${M}${id}/`, { method: 'DELETE' }),
}
