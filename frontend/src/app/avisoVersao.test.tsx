import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../test/utilitarios'
import { VERSAO } from '../versao'

afterEach(() => vi.restoreAllMocks())

const BASE = {
  '/api/auth/eu/': () => json(UTILIZADOR_CONSULTOR),
  '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
}

describe('Versão no menu e aviso de versão nova', () => {
  it('mostra a versão em uso no fundo do menu', async () => {
    simularApi({ ...BASE, '/versao.json': () => json({ versao: VERSAO }) })
    desenhar('/')
    expect(await screen.findByText(`Versão ${VERSAO}`, { exact: false })).toBeInTheDocument()
    expect(screen.queryByText(/Há uma versão nova/)).not.toBeInTheDocument()
  })

  it('avisa quando o servidor tem uma versão mais recente', async () => {
    simularApi({ ...BASE, '/versao.json': () => json({ versao: '2099.01.01-1' }) })
    desenhar('/')
    expect(await screen.findByText(/Há uma versão nova do CRM/)).toHaveTextContent('2099.01.01-1')
    expect(screen.getByRole('button', { name: 'Atualizar agora' })).toBeInTheDocument()
  })
})
