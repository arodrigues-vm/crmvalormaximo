import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ProvedorSessao } from '../../app/sessao'
import { json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'
import { FerramentasPrecoBloco } from './Preco'
import { ProprietariosQueRecusaram } from './Reativa'

afterEach(() => vi.restoreAllMocks())

const U = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, 'apoio-angariacao': { consultar: 'todos' } },
}

function so(el: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const router = createMemoryRouter([{ path: '/', element: el }])
  render(
    <QueryClientProvider client={qc}>
      <ProvedorSessao>
        <RouterProvider router={router} />
      </ProvedorSessao>
    </QueryClientProvider>,
  )
}

const abrir = async (titulo: string) => fireEvent.click(await screen.findByRole('button', { name: new RegExp(titulo) }))

describe('Fase D — angariação reativa', () => {
  it('só procura quando se pede e liga ao Contactar com a procura', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/angariacao/reativa/': () =>
        json({
          procura: { id: 3, referencia: 'PRC-000003', historia: { tipologia: 'T3', preco: '300 000 €' } },
          resultados: [
            {
              oportunidade: {
                id: 7,
                referencia: 'OPA-000007',
                entidade: 'Ana Ficticio',
                estado: 'Perdida',
                responsavel: 'Rui',
              },
              imovel: null,
              descricao: 'T3 Vila Ensaio',
              preco: '290000',
              motivo: 'Perdida',
              pode_contactar: true,
              criterios: [
                { criterio: 'tipologia', estado: 'desconhecido', obrigatorio: true, detalhe: 'T3 (provisório)' },
              ],
              obrigatorios_por_confirmar: 1,
            },
          ],
        }),
    })
    so(<ProprietariosQueRecusaram procura={3} />)
    await abrir('Proprietários que recusaram')
    expect(pedidos.some((p) => p.url.pathname === '/api/angariacao/reativa/')).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Procurar proprietários que recusaram' }))
    expect(await screen.findByText(/OPA-000007/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Contactar' })).toHaveAttribute(
      'href',
      '/angariacao/contactar?oportunidade=7&procura=3',
    )
    expect(screen.getByText('1 por confirmar')).toBeInTheDocument()
  })
})

describe('Fase D — ferramentas de preço', () => {
  it('mostra o alvo e recalcula o tempo com a taxa escrita', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/angariacao/preco/9/': (url) =>
        json({
          alvo: {
            faixa: 'nenhuma',
            texto: 'Com sem visitas, as formações sugerem um ajuste de cerca de 10 a 12 %.',
            visitas: 0,
            propostas: 0,
            dias: 60,
            pct_min: '10',
            pct_max: '12',
            preco: '300000',
            preco_alvo: ['264000', '270000'],
          },
          tempo: {
            meses: url.searchParams.get('taxa') ? '25.9' : null,
            texto: url.searchParams.get('taxa')
              ? 'cerca de 25,9 meses'
              : 'Indique a valorização anual do mercado (%) e a fonte.',
            mercado: '270000',
            pedido: '300000',
            taxa: url.searchParams.get('taxa'),
            taxa_parametro: null,
            fonte: '',
          },
        }),
    })
    so(<FerramentasPrecoBloco cmi={9} />)
    await abrir('Ferramentas de preço')
    expect(await screen.findByText(/10 a 12 %/)).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(/Valorização anual/), { target: { value: '5' } })
    fireEvent.click(screen.getByRole('button', { name: 'Calcular' }))
    expect(await screen.findByText('cerca de 25,9 meses')).toBeInTheDocument()
    await waitFor(() =>
      expect(
        pedidos.some((p) => p.url.searchParams.get('taxa') === '5' && p.url.searchParams.get('mercado') === '270000'),
      ).toBe(true),
    )
  })
})
