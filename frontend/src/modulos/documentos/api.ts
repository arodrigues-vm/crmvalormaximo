import { pedido } from '../../api/cliente'

type Opcao = { id: number; nome: string }

export interface Documento {
  id: number
  titulo: string
  url: string
  tipo: number
  tipo_nome: string
  tipo_documento: number | null
  tipo_documento_nome: string | null
  ecra: string
  ecra_nome: string
  registo_id: number
  registo_titulo: string
  criado_em: string
  criado_por_nome: string | null
  pode_editar: boolean
}

export interface OpcoesDocumentos {
  tipos: Opcao[]
  tipos_documento: Opcao[]
  ecras: { id: string; nome: string }[]
}

const base = '/api/documentos/'

export const documentosApi = {
  listar: (params: Record<string, string>) =>
    pedido<{ count: number; results: Documento[] }>(`${base}?${new URLSearchParams(params)}`),
  opcoes: () => pedido<OpcoesDocumentos>(`${base}opcoes/`),
  atualizar: (id: number, dados: unknown) => pedido<Documento>(`${base}${id}/`, { method: 'PATCH', json: dados }),
  remover: (id: number) => pedido<null>(`${base}${id}/`, { method: 'DELETE' }),
}
