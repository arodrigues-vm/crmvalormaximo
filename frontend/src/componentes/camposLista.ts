import { useQuery } from '@tanstack/react-query'

import { obterCampos, type CampoPersonalizadoDef } from './disposicao'
import { dataPt, formatarEuros } from './formatar'

/** Campos acrescentados marcados para as colunas e para os filtros da lista de um ecrã (D-67). */
export function useCamposLista(ecra: string) {
  const q = useQuery({
    queryKey: ['campos-personalizados', ecra],
    queryFn: () => obterCampos(ecra),
    staleTime: 5 * 60_000,
  })
  const ativos = (q.data?.campos ?? []).filter((c) => c.ativo)
  return { colunas: ativos.filter((c) => c.na_lista), filtros: ativos.filter((c) => c.nos_filtros) }
}

/** Texto de um valor (já em texto) para a lista, com o formato do tipo do campo. */
export function textoCp(c: CampoPersonalizadoDef, v: string | null | undefined) {
  if (v === null || v === undefined || v === '') return '—'
  const tipo = c.tipo === 'calculado' ? c.formato : c.tipo
  if (tipo === 'moeda') return formatarEuros(v) ?? v
  if (tipo === 'data') return dataPt(v) ?? v
  if (tipo === 'decimal' || tipo === 'inteiro') {
    const n = Number(v)
    return Number.isFinite(n) ? n.toLocaleString('pt-PT', { maximumFractionDigits: 6 }) : v
  }
  return v
}

/** Há algum filtro dos campos acrescentados ativo no endereço? */
export function temFiltroCp(params: URLSearchParams) {
  return [...params.entries()].some(([k, v]) => k.startsWith('cp_') && v !== '')
}
