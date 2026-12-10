import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { json, simularApi } from '../test/utilitarios'
import { Titularidade } from './Titularidade'

const ANA = { id: 1, nome: 'Ana Ensaio', equipa: 'Norte' }
const RUI = { id: 2, nome: 'Rui Ensaio', equipa: 'Norte' }
const ESTADO = {
  responsavel: ANA,
  partilhada_com: [],
  partilha_disponivel: true,
  pode_transferir: false,
  pode_partilhar: false,
  pode_pedir: true,
  destinos_transferir: [ANA, RUI],
  destinos_partilhar: [ANA, RUI],
  movimentos: [],
}
const PEDIDO = {
  id: 5,
  tipo: 'partilha',
  tipo_nome: 'Partilha',
  estado: 'pendente',
  estado_nome: 'À espera de autorização',
  de: null,
  para: RUI,
  manter_partilha: false,
  motivo: 'Ajuda na visita',
  requerente: ANA,
  pedido_em: '2026-12-04T10:00:00Z',
  decidido_por: null,
  decidido_em: null,
  motivo_decisao: '',
  pode_decidir: true,
  pode_cancelar: false,
}
function desenharBloco() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <Titularidade ecra="imoveis" id={9} />
    </QueryClientProvider>,
  )
}

afterEach(() => vi.restoreAllMocks())

describe('Responsável e partilhas', () => {
  it('quem não tem autorização envia um pedido com motivo', async () => {
    const pedidos = simularApi({
      '/api/titularidade/imoveis/9/': () => json(ESTADO),
      'POST /api/titularidade/imoveis/9/': () =>
        json({ ...ESTADO, movimentos: [{ ...PEDIDO, pode_decidir: false }] }, 201),
    })
    desenharBloco()
    fireEvent.click(await screen.findByRole('button', { name: /Responsável e partilhas/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Pedir partilha…' }))
    fireEvent.click(screen.getByRole('button', { name: 'Enviar pedido' }))
    expect(await screen.findByText('Escolha a pessoa.')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Partilhar com'), { target: { value: '2' } })
    fireEvent.change(screen.getByLabelText('Motivo'), { target: { value: 'Ajuda na visita' } })
    fireEvent.click(screen.getByRole('button', { name: 'Enviar pedido' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toEqual({
      tipo: 'partilha',
      para: 2,
      motivo: 'Ajuda na visita',
      manter_partilha: false,
    })
    expect(await screen.findByRole('heading', { name: 'À espera de autorização' })).toBeInTheDocument()
  })

  it('quem pode autorizar vê o pedido aberto e autoriza', async () => {
    const pedidos = simularApi({
      '/api/titularidade/imoveis/9/': () => json({ ...ESTADO, pode_partilhar: true, movimentos: [PEDIDO] }),
      'POST /api/titularidade/imoveis/9/5/decidir/': () =>
        json({
          ...ESTADO,
          partilhada_com: [RUI],
          movimentos: [{ ...PEDIDO, estado: 'executado', estado_nome: 'Feito' }],
        }),
    })
    desenharBloco()
    fireEvent.click(await screen.findByRole('button', { name: 'Autorizar' }))
    fireEvent.click(screen.getByRole('button', { name: 'Autorizar pedido' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toEqual({ decisao: 'aprovar', motivo: '' })
    expect(await screen.findByText('Feito')).toBeInTheDocument()
  })

  it('Responsável e Partilhado com no mesmo formato: nome em cima e dados por baixo (D-77)', async () => {
    simularApi({ '/api/titularidade/imoveis/9/': () => json({ ...ESTADO, partilhada_com: [RUI] }) })
    desenharBloco()
    fireEvent.click(await screen.findByRole('button', { name: /Responsável e partilhas/ }))
    for (const [rotulo, nome] of [
      ['Responsável', 'Ana Ensaio'],
      ['Partilhado com', 'Rui Ensaio'],
    ]) {
      const dt = screen.getByText(rotulo, { selector: 'dt' })
      expect(dt.parentElement).toHaveClass('dado')
      expect(dt.nextElementSibling?.tagName).toBe('DD')
      expect(dt.nextElementSibling).toHaveTextContent(nome)
    }
  })
})
