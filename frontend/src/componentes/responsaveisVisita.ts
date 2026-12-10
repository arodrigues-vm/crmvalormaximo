import { useQuery } from '@tanstack/react-query'

import { entidadesApi } from '../modulos/entidades/api'
import { imoveisApi } from '../modulos/imoveis/api'

/** Lê das fichas o que é preciso para mostrar os responsáveis. */
export function useResponsaveisDasFichas(imovel: number | null, entidade: number | null) {
  const i = useQuery({
    queryKey: ['imoveis', String(imovel)],
    queryFn: () => imoveisApi.obter(String(imovel)),
    enabled: !!imovel,
    staleTime: 30_000,
  })
  const e = useQuery({
    queryKey: ['entidades', String(entidade)],
    queryFn: () => entidadesApi.obter(String(entidade)),
    enabled: !!entidade,
    staleTime: 30_000,
  })
  return {
    imovel: i.data,
    entidade: e.data,
  }
}

/** Opção de uma lista configurável com a sua categoria (ex.: «Origem do imóvel e do cliente»). */
export type OpcaoOrigem = { id: number; nome: string; categoria?: string }

/** Categoria («equipa», «rede», «externa») do valor escolhido, ou `undefined`. */
export function categoriaDe(opcoes: OpcaoOrigem[] | undefined, valor: string): string | undefined {
  return opcoes?.find((x) => String(x.id) === valor)?.categoria || undefined
}

/** Opções para «O imóvel é…» (só Rede e Externo) ou «O cliente é…» (Equipa, Rede e Externo). */
export function opcoesOrigem(opcoes: OpcaoOrigem[] | undefined, soDeFora = false) {
  return (opcoes ?? [])
    .filter((x) => !soDeFora || x.categoria === 'rede' || x.categoria === 'externa')
    .map((x) => ({ valor: x.id, nome: x.nome }))
}
