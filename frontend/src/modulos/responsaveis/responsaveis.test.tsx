import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { json, simularApi } from '../../test/utilitarios'
import { Responsaveis } from './Responsaveis'

const ANA = { id: 1, nome: 'Ana Ensaio', equipa: 'Norte' }
const RUI = { id: 2, nome: 'Rui Ensaio', equipa: 'Norte' }
const PENDENTE = {
  id: 5,
  tipo: 'transferencia',
  tipo_nome: 'Transferência de responsável',
  estado: 'pendente',
  estado_nome: 'À espera de autorização',
  de: ANA,
  para: RUI,
  manter_partilha: false,
  motivo: 'Férias',
  requerente: ANA,
  pedido_em: '2026-12-08T10:00:00Z',
  decidido_por: null,
  decidido_em: null,
  motivo_decisao: '',
  pode_decidir: true,
  pode_cancelar: false,
  ecra: 'imoveis',
  registo_id: 7,
  registo_titulo: 'IMO-000007 · Moradia T3',
}

function desenhar() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <Responsaveis />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => vi.restoreAllMocks())

describe('Pedidos e transferências (D-76)', () => {
  it('lista os pedidos por decidir com ligação ao registo e autoriza', async () => {
    const pedidos = simularApi({
      'GET /api/titularidade/pendentes/': () => json([PENDENTE]),
      'GET /api/titularidade/em-massa/': () => json({ detail: 'Sem permissão' }, 403),
      'POST /api/titularidade/imoveis/7/5/decidir/': () => json({}),
    })
    desenhar()
    expect(await screen.findByRole('link', { name: 'IMO-000007 · Moradia T3' })).toHaveAttribute('href', '/imoveis/7')
    // Sem permissão: a transferência em massa não aparece.
    expect(screen.queryByText('Transferir todos os registos de uma pessoa')).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Autorizar' }))
    const dialogo = await screen.findByRole('dialog')
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Autorizar pedido' }))
    await waitFor(() =>
      expect(pedidos.some((p) => p.metodo === 'POST' && p.url.pathname.endsWith('/5/decidir/'))).toBe(true),
    )
  })

  it('transfere todos os registos de uma pessoa com prévia e confirmação', async () => {
    const pedidos = simularApi({
      'GET /api/titularidade/pendentes/': () => json([]),
      'GET /api/titularidade/em-massa/': (url) =>
        json({
          pessoas: [
            { ...ANA, ativo: false },
            { ...RUI, ativo: true },
          ],
          destinos: [ANA, RUI],
          previa: url.searchParams.get('de')
            ? [
                { ecra: 'imoveis', nome: 'Imóveis', total: 2 },
                { ecra: 'entidades', nome: 'Entidades', total: 1 },
              ]
            : null,
        }),
      'POST /api/titularidade/em-massa/': () => json({ total: 2, transferidos: [] }, 201),
    })
    desenhar()
    expect(await screen.findByText('Não há pedidos à espera de decisão.')).toBeInTheDocument()
    fireEvent.change(await screen.findByLabelText('De (pessoa que deixa os registos)'), { target: { value: '1' } })
    expect(await screen.findByRole('button', { name: 'Transferir 3 registos' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Ana Ensaio (Norte) — inativo' })).toBeInTheDocument()
    // A própria pessoa não aparece como destino.
    const para = screen.getByLabelText('Para (quem fica com os registos)')
    expect(within(para).queryByRole('option', { name: /Ana/ })).not.toBeInTheDocument()
    fireEvent.change(para, { target: { value: '2' } })
    // Sem motivo não avança.
    fireEvent.click(screen.getByRole('button', { name: 'Transferir 3 registos' }))
    expect(await screen.findByText('Indique o motivo.')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Motivo'), { target: { value: 'Saída da Ana' } })
    // Tirar as Entidades: passam só os imóveis.
    fireEvent.click(screen.getByLabelText('Tipos de registo a transferir'))
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Entidades (1)' }))
    fireEvent.click(screen.getByRole('button', { name: 'Transferir 2 registos' }))
    const dialogo = await screen.findByRole('dialog')
    expect(within(dialogo).getByText('Imóveis: 2')).toBeInTheDocument()
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Confirmar e transferir' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toEqual({
      de: 1,
      para: 2,
      ecras: ['imoveis'],
      motivo: 'Saída da Ana',
      manter_partilha: false,
      confirmar_total: 2,
    })
    expect(await screen.findByText(/Foram transferidos 2 registos de Ana Ensaio para Rui Ensaio/)).toBeInTheDocument()
  })
})
