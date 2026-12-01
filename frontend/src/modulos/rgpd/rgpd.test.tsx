import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ProvedorSessao } from '../../app/sessao'
import { json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'
import { ConfigProtecaoDados } from './ConfigProtecaoDados'
import { ProtecaoDadosEntidade } from './ProtecaoDadosEntidade'

afterEach(() => vi.restoreAllMocks())

const tudo = { consultar: 'todos', criar: 'todos', editar: 'todos', eliminar: 'todos', exportar: 'todos' }
const ADMIN = {
  ...UTILIZADOR_CONSULTOR,
  perfil: 'administrador',
  permissoes: { entidades: tudo, configuracoes: tudo },
}

function so(el: ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={qc}>
      <ProvedorSessao>
        <RouterProvider router={createMemoryRouter([{ path: '/', element: el }])} />
      </ProvedorSessao>
    </QueryClientProvider>,
  )
}

describe('Proteção de dados (F5-05)', () => {
  it('só anonimiza depois de escrever a referência', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      '/api/rgpd/entidades/7/anonimizacao/': () => json({ ativa: true, bloqueios: {}, ligados: { Oportunidades: 1 } }),
      'POST /api/rgpd/entidades/7/anonimizacao/': () => json({ referencia: 'ENT-000007' }),
    })
    so(<ProtecaoDadosEntidade id={7} referencia="ENT-000007" />)
    fireEvent.click(await screen.findByRole('button', { name: /Direitos da pessoa/ }))
    fireEvent.click(await screen.findByRole('button', { name: 'Anonimizar esta entidade…' }))
    const botao = screen.getByRole('button', { name: 'Anonimizar' })
    expect(botao).toBeDisabled()
    fireEvent.change(screen.getByLabelText('Escreva ENT-000007 para confirmar'), { target: { value: 'ent-000007' } })
    expect(botao).toBeEnabled()
    fireEvent.click(botao)
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'POST')
      expect(p?.corpo).toEqual({ confirmacao: 'ent-000007' })
    })
  })

  it('mostra o bloqueio quando há obrigação de conservar', async () => {
    simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      '/api/rgpd/entidades/7/anonimizacao/': () => json({ ativa: true, bloqueios: { Propostas: 1 }, ligados: {} }),
    })
    so(<ProtecaoDadosEntidade id={7} referencia="ENT-000007" />)
    fireEvent.click(await screen.findByRole('button', { name: /Direitos da pessoa/ }))
    expect(await screen.findByText(/obrigação de conservar \(Propostas: 1\)/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Anonimizar esta entidade…' })).not.toBeInTheDocument()
  })

  it('ativa uma regra com prazo, base legal e quem validou', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      '/api/rgpd/regras/': () =>
        json([
          {
            id: 1,
            chave: 'auditoria',
            nome: 'Registos de auditoria',
            descricao: 'x',
            prazo_meses: null,
            base_legal: '',
            fonte_validacao: '',
            ativa: false,
            validada_por_nome: null,
            validada_em: null,
          },
        ]),
      '/api/rgpd/relatorio/': () => json([]),
      'PATCH /api/rgpd/regras/1/': () => json({}),
    })
    so(<ConfigProtecaoDados />)
    fireEvent.click(await screen.findByText('Registos de auditoria'))
    fireEvent.change(screen.getByLabelText('Prazo (meses)'), { target: { value: '60' } })
    fireEvent.change(screen.getByLabelText('Validado por / fonte'), { target: { value: 'Jurista (ensaio)' } })
    fireEvent.change(screen.getByLabelText('Base legal'), { target: { value: 'Ensaio' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar e ativar' }))
    await waitFor(() =>
      expect(pedidos.find((x) => x.metodo === 'PATCH')?.corpo).toEqual({
        prazo_meses: 60,
        base_legal: 'Ensaio',
        fonte_validacao: 'Jurista (ensaio)',
        ativa: true,
      }),
    )
  })
})
