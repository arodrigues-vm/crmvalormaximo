import { pedido } from '../../api/cliente'
import type { CampoQualificacao } from '../../componentes/camposQualificacao'
import type { EntradaHistorico } from '../../componentes/Ficha'

type Opcao = { id: number; nome: string }
type Pagina<T> = { count: number; results: T[] }

export interface Termo {
  id: number
  referencia: string
  termo: string
  categoria: number | null
  categoria_nome: string | null
  descricao: string
  observacoes: string
  responsavel: number
  criado_em: string
  atualizado_em: string
  versao: number
  acoes: { editar: boolean; eliminar: boolean }
  campos_personalizados?: Record<string, unknown>
}

export interface OpcoesGlossario {
  categorias: Opcao[]
  pode_criar: boolean
}

const base = '/api/glossario/'

export const glossarioApi = {
  listar: (params: Record<string, string>) => pedido<Pagina<Termo>>(`${base}?${new URLSearchParams(params)}`),
  obter: (id: string | number) => pedido<Termo>(`${base}${id}/`),
  criar: (dados: unknown) => pedido<Termo>(base, { json: dados }),
  atualizar: (id: number, dados: unknown) => pedido<Termo>(`${base}${id}/`, { method: 'PATCH', json: dados }),
  eliminar: (id: number) => pedido<null>(`${base}${id}/`, { method: 'DELETE' }),
  opcoes: () => pedido<OpcoesGlossario>(`${base}opcoes/`),
  historico: (id: number) => pedido<EntradaHistorico[]>(`${base}${id}/historico/`),
}

export const CAMPOS_TERMO: CampoQualificacao[] = [
  { campo: 'termo', rotulo: 'Termo', tipo: 'texto' },
  { campo: 'categoria', rotulo: 'Categoria', tipo: 'lista', lista: 'categorias' },
]

export const DESCRICAO: CampoQualificacao[] = [{ campo: 'descricao', rotulo: 'Descrição', tipo: 'longo' }]
export const OBSERVACOES: CampoQualificacao[] = [{ campo: 'observacoes', rotulo: 'Observações', tipo: 'longo' }]
