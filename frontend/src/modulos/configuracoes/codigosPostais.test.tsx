import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const ADMIN = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    configuracoes: Object.fromEntries(['consultar', 'editar', 'administrar'].map((o) => [o, 'todos'])),
  },
}

const CARREGADOS = { total: 191816, importado_em: '2026-12-15T20:00:00Z', pode_importar: true }

afterEach(() => vi.restoreAllMocks())

describe('Códigos postais dos CTT (D-82)', () => {
  it('o Administrador envia o ficheiro e vê o total; erros do servidor aparecem', async () => {
    let falhar = true
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/localizacao/codigos-postais/importacao/': () =>
        json(falhar ? { total: 0, importado_em: null, pode_importar: true } : CARREGADOS),
      'POST /api/localizacao/codigos-postais/importacao/': () =>
        falhar ? json({ ficheiro: 'O ZIP não tem o ficheiro todos_cp.txt.' }, 400) : json(CARREGADOS),
    })
    desenhar('/configuracoes/codigos-postais')
    expect(await screen.findByText('Ainda não há códigos postais carregados.')).toBeInTheDocument()
    const ficheiro = new File(['x'], 'todos_cp.zip', { type: 'application/zip' })
    fireEvent.change(screen.getByLabelText('Ficheiro dos CTT'), { target: { files: [ficheiro] } })
    fireEvent.click(screen.getByRole('button', { name: 'Importar' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('não tem o ficheiro todos_cp.txt')
    falhar = false
    fireEvent.click(screen.getByRole('button', { name: 'Importar' }))
    await waitFor(() => expect(screen.getAllByRole('status')[0]).toHaveTextContent(/191\D?816 códigos postais/))
    const post = pedidos.filter((p) => p.metodo === 'POST').at(-1)!
    expect(post.url.pathname).toBe('/api/localizacao/codigos-postais/importacao/')
  })
})
