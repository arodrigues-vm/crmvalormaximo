import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { json, simularApi } from '../../test/utilitarios'
import { DialogoWhatsApp } from './DialogoWhatsApp'

afterEach(() => vi.restoreAllMocks())

describe('WhatsApp (D-58)', () => {
  it('abre com a mensagem-modelo e só regista o contacto se a pessoa disser que enviou', async () => {
    const pedidos = simularApi({
      '/api/comunicacao/whatsapp/modelos/': () => json([{ id: 3, nome: 'Primeiro contacto', texto: 'Olá Bruno' }]),
      '/api/comunicacao/whatsapp/': () => json({ url: 'https://wa.me/351912345678?text=Ol%C3%A1%20Bruno' }),
      '/api/entidades/4/interacoes/': () => json([], 201),
    })
    const janela = { location: { href: '' }, close: vi.fn() }
    vi.spyOn(window, 'open').mockReturnValue(janela as unknown as Window)
    const fechar = vi.fn()
    render(
      <QueryClientProvider client={new QueryClient()}>
        <DialogoWhatsApp
          entidade={4}
          telefone={7}
          tipos={[
            { id: 1, nome: 'Chamada telefónica' },
            { id: 2, nome: 'WhatsApp' },
          ]}
          podeRegistar
          aoFechar={fechar}
        />
      </QueryClientProvider>,
    )
    await screen.findByRole('option', { name: 'Primeiro contacto' })
    fireEvent.change(screen.getByLabelText('Mensagem-modelo'), { target: { value: '3' } })
    expect(screen.getByLabelText('Mensagem')).toHaveValue('Olá Bruno')
    fireEvent.click(screen.getByRole('button', { name: 'Abrir WhatsApp' }))
    expect(await screen.findByText('Enviou a mensagem?')).toBeInTheDocument()
    expect(janela.location.href).toContain('wa.me/351912345678')
    expect(pedidos.some((p) => p.url.pathname.includes('interacoes'))).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Sim, registar o contacto' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.url.pathname === '/api/entidades/4/interacoes/')
      expect(p?.corpo).toMatchObject({ tipo: 2, resumo: 'WhatsApp: Olá Bruno' })
    })
    expect(fechar).toHaveBeenCalled()
  })
})
