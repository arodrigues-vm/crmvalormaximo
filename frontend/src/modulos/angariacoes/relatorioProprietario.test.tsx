import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { json, simularApi } from '../../test/utilitarios'
import { RelatorioProprietario } from './RelatorioProprietario'

const SECCOES = [
  { id: 1, chave: 'imovel', nome: 'O imóvel' },
  { id: 2, chave: 'contactos', nome: 'Contactos gerados' },
  { id: 3, chave: 'propostas', nome: 'Propostas recebidas' },
]

afterEach(() => vi.restoreAllMocks())

function desenhar(aoFechar = () => {}) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={qc}>
      <RelatorioProprietario id={7} inicio="2026-10-01" seccoes={SECCOES} aberto aoFechar={aoFechar} />
    </QueryClientProvider>,
  )
}

describe('Relatório para os proprietários (D-70)', () => {
  it('envia período, secções e mensagem e descarrega o PDF', async () => {
    URL.createObjectURL = vi.fn(() => 'blob:x')
    URL.revokeObjectURL = vi.fn()
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    const pedidos = simularApi({
      'POST /api/angariacoes/7/relatorio-proprietario/': () =>
        new Response(new Blob(['%PDF']), {
          status: 200,
          headers: { 'content-type': 'application/pdf', 'content-disposition': 'attachment; filename="r.pdf"' },
        }),
    })
    const aoFechar = vi.fn()
    desenhar(aoFechar)
    expect(screen.getByLabelText('Desde')).toHaveValue('2026-10-01')
    fireEvent.change(screen.getByLabelText('Até'), { target: { value: '2026-12-01' } })
    fireEvent.change(screen.getByLabelText(/Mensagem para os proprietários/), {
      target: { value: 'Ponto de situação' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Gerar PDF' }))
    await waitFor(() => expect(aoFechar).toHaveBeenCalled())
    const p = pedidos.find((x) => x.url.pathname === '/api/angariacoes/7/relatorio-proprietario/')!
    expect(p.corpo).toEqual({
      de: '2026-10-01',
      ate: '2026-12-01',
      mensagem: 'Ponto de situação',
      seccoes: ['imovel', 'contactos', 'propostas'],
    })
  })

  it('mostra os erros do servidor junto ao campo', async () => {
    simularApi({
      'POST /api/angariacoes/7/relatorio-proprietario/': () =>
        json({ ate: ['A data final tem de ser igual ou posterior à inicial.'] }, 400),
    })
    desenhar()
    fireEvent.click(screen.getByRole('button', { name: 'Gerar PDF' }))
    expect(await screen.findByText(/A data final tem de ser igual/)).toBeInTheDocument()
  })
})
