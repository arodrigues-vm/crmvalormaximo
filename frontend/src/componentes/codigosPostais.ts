import { pedido } from '../api/cliente'

/** Código postal dos CTT devolvido pela pesquisa (D-82). */
export interface CodigoPostalCtt {
  codigo: string
  designacao: string
  localidade: string
  /** Rua escolhida (ou a única do código); vazia quando o código tem várias ruas ou nenhuma (D-84). */
  rua: string
  arruamentos: string
  concelho: { id: number; nome: string }
  distrito: { id: number; nome: string }
}

export const procurarCodigosPostais = (termo: string) =>
  pedido<CodigoPostalCtt[]>(`/api/localizacao/codigos-postais/?${new URLSearchParams({ pesquisa: termo })}`)

export interface EstadoCodigosPostais {
  total: number
  importado_em: string | null
  pode_importar: boolean
}

const IMPORTACAO = '/api/localizacao/codigos-postais/importacao/'

export const codigosPostaisApi = {
  estado: () => pedido<EstadoCodigosPostais>(IMPORTACAO),
  importar: (ficheiro: File) => {
    const d = new FormData()
    d.append('ficheiro', ficheiro)
    return pedido<EstadoCodigosPostais>(IMPORTACAO, { method: 'POST', body: d })
  },
}
