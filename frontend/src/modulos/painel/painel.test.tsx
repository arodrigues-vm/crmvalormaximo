import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const UTIL = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, estatisticas: { consultar: 'atribuidos' } },
}

const DISPOSICAO = {
  personalizado: false,
  widgets: [
    { chave: 'alertas', ativo: true, titulo: '', nome: 'Alertas', descricao: '' },
    { chave: 'tarefas', ativo: true, titulo: 'As minhas', nome: 'Tarefas', descricao: '' },
    { chave: 'leads', ativo: false, titulo: '', nome: 'Leads por contactar', descricao: '' },
  ],
  contadores: ['imoveis'],
  contadores_disponiveis: [
    { chave: 'imoveis', nome: 'Imóveis' },
    { chave: 'tarefas', nome: 'As minhas tarefas por fazer' },
  ],
}

const METRICAS = {
  volume_total: '600000.00',
  n_transacoes: 3,
  ticket_medio: '200000.00',
  comissoes: {
    acesso: true,
    apuradas: '10000.00',
    media: '5000.00',
    n_apuradas: 2,
    n_zero: 1,
    n_por_apurar: 1,
    n_sem_acesso: 0,
  },
  pagas_consultores: '500.00',
  volume_este_mes: '0.00',
}

afterEach(() => vi.restoreAllMocks())

describe('Dashboard configurável (D-56)', () => {
  it('mostra só os quadros ligados, pela ordem escolhida, e guarda a personalização', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/saude/': () => json({ estado: 'ok', ambiente: 'dev' }),
      'GET /api/painel/': () => json(DISPOSICAO),
      'PUT /api/painel/': () => json(DISPOSICAO),
      '/api/painel/widgets/alertas/': () =>
        json({ itens: [{ nome: 'Tarefas atrasadas', n: 2, caminho: '/tarefas?vista=atrasadas' }] }),
      '/api/painel/widgets/tarefas/': () =>
        json({
          contadores: [{ nome: 'Atrasadas', n: 2, caminho: '/tarefas?vista=atrasadas' }],
          itens: [{ titulo: 'Ligar ao Bruno', data: '2026-11-20', caminho: '/tarefas/1' }],
        }),
    })
    desenhar('/')
    const quadros = await screen.findAllByRole('region')
    expect(quadros.map((q) => q.getAttribute('aria-label'))).toEqual(['Alertas', 'As minhas'])
    expect(screen.queryByText('Leads por contactar')).not.toBeInTheDocument()
    expect(await screen.findByText('Ligar ao Bruno')).toBeInTheDocument()
    const alerta = await within(quadros[0]).findByRole('link', { name: /Tarefas atrasadas/ })
    expect(alerta).toHaveAttribute('href', '/tarefas?vista=atrasadas')

    fireEvent.click(screen.getByRole('button', { name: 'Personalizar' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Descer Alertas' }))
    fireEvent.click(screen.getByRole('checkbox', { name: 'Leads por contactar' }))
    fireEvent.click(screen.getByRole('checkbox', { name: 'As minhas tarefas por fazer' }))
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PUT')).toBe(true))
    const corpo = pedidos.find((p) => p.metodo === 'PUT')!.corpo as {
      widgets: { chave: string; ativo: boolean }[]
      contadores: string[]
    }
    expect(corpo.widgets.map((w) => w.chave)).toEqual(['tarefas', 'alertas', 'leads'])
    expect(corpo.widgets[2].ativo).toBe(true)
    expect(corpo.contadores).toEqual(['imoveis', 'tarefas'])
  })
})

describe('Estatísticas (AT-06)', () => {
  it('mostra as métricas sem IVA com o denominador e envia os filtros', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/estatisticas/': () =>
        json({
          metricas: METRICAS,
          evolucao: [{ ...METRICAS, mes: '2026-11' }],
          contagens: [
            {
              chave: 'transacoes',
              nome: 'Transações',
              caminho: '/transacoes',
              total: 3,
              linhas: [{ nome: 'Concluída', n: 3 }],
            },
          ],
          filtros: { equipas: [], pessoas: [{ id: 1, nome: 'Ana' }] },
        }),
    })
    desenhar('/estatisticas')
    const resumo = await screen.findByTestId('resumo-financeiro')
    expect(within(resumo).getByText('Comissão Média (sem IVA)')).toBeInTheDocument()
    expect(within(resumo).getByText(/Sobre 2 transações apuradas, 1 com 0 € confirmado/)).toBeInTheDocument()
    expect(within(resumo).getByText(/1 transação por apurar/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Transações' })).toHaveAttribute('href', '/transacoes')
    fireEvent.click(screen.getByRole('button', { name: 'Este mês' }))
    await waitFor(() => {
      const ultimo = pedidos.filter((p) => p.url.pathname === '/api/estatisticas/').at(-1)!
      expect(ultimo.url.searchParams.get('inicio')?.endsWith('-01')).toBe(true)
    })
  })
})
