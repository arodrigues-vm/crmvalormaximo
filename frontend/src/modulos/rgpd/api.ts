import { descarregar, pedido } from '../../api/cliente'

export interface Anonimizacao {
  ativa: boolean
  bloqueios: Record<string, number>
  ligados: Record<string, number>
}

export interface Regra {
  id: number
  chave: string
  nome: string
  descricao: string
  prazo_meses: number | null
  base_legal: string
  fonte_validacao: string
  ativa: boolean
  validada_por_nome: string | null
  validada_em: string | null
}

export interface LinhaRelatorio {
  chave: string
  nome: string
  ativa: boolean
  prazo_meses: number | null
  total: number | null
  exemplos: string[]
}

export const rgpdApi = {
  exportar: (id: number) => descarregar(`/api/rgpd/entidades/${id}/exportar/`),
  anonimizacao: (id: number) => pedido<Anonimizacao>(`/api/rgpd/entidades/${id}/anonimizacao/`),
  anonimizar: (id: number, confirmacao: string) =>
    pedido<{ referencia: string }>(`/api/rgpd/entidades/${id}/anonimizacao/`, { json: { confirmacao } }),
  regras: () => pedido<Regra[]>('/api/rgpd/regras/'),
  gravarRegra: (id: number, d: Partial<Regra>) =>
    pedido<Regra>(`/api/rgpd/regras/${id}/`, { method: 'PATCH', json: d }),
  relatorio: () => pedido<LinhaRelatorio[]>('/api/rgpd/relatorio/'),
}
