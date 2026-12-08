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
  larguras: ['1/4', '1/3', '1/2', '2/3', '3/4', '1'].map((valor) => ({ valor, nome: valor })),
  alturas: ['auto', 'pequena', 'media', 'grande'].map((valor) => ({ valor, nome: valor })),
  fundos: [
    ...['normal', 'dourado', 'verde', 'turquesa'].map((valor) => ({ valor, nome: valor, forte: false })),
    ...['marinho', 'bordeaux'].map((valor) => ({ valor, nome: valor, forte: true })),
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

  it('aplica a largura e a altura escolhidas e grava a arrumação feita no próprio Dashboard', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/saude/': () => json({ estado: 'ok', ambiente: 'dev' }),
      'GET /api/painel/': () =>
        json({
          ...DISPOSICAO,
          widgets: DISPOSICAO.widgets.map((w, i) => (i === 0 ? { ...w, largura: '1/2', altura: 'grande' } : w)),
        }),
      'PUT /api/painel/': (_u, init) => json({ ...DISPOSICAO, ...JSON.parse(String(init?.body)) }),
      '/api/painel/widgets/alertas/': () => json({ itens: [] }),
      '/api/painel/widgets/tarefas/': () => json({ contadores: [], itens: [] }),
    })
    desenhar('/')
    const [alertas, tarefas] = await screen.findAllByRole('region')
    expect(alertas).toHaveClass('largura-1-2', 'altura-grande')
    expect(tarefas).toHaveClass('largura-1-3', 'altura-auto')

    fireEvent.click(screen.getByRole('button', { name: 'Arrumar' }))
    fireEvent.click(screen.getByRole('button', { name: 'Mais largo: As minhas' }))
    fireEvent.click(screen.getByRole('button', { name: 'Mover As minhas para trás' }))
    expect(screen.getAllByRole('region').map((q) => q.getAttribute('aria-label'))).toEqual(['As minhas', 'Alertas'])
    fireEvent.click(screen.getByRole('button', { name: 'Guardar arrumação' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PUT')).toBe(true))
    const corpo = pedidos.find((p) => p.metodo === 'PUT')!.corpo as {
      widgets: { chave: string; largura?: string; altura?: string }[]
      contadores: string[]
    }
    expect(corpo.widgets.map((w) => [w.chave, w.largura])).toEqual([
      ['tarefas', '1/2'],
      ['alertas', '1/2'],
      ['leads', undefined],
    ])
    expect(corpo.widgets[1].altura).toBe('grande')
    expect(corpo.contadores).toEqual(['imoveis'])
    expect(await screen.findByRole('button', { name: 'Arrumar' })).toBeInTheDocument()
  })

  it('o Administrador define o Dashboard de partida de cada perfil', async () => {
    const ADMIN = {
      ...UTILIZADOR_CONSULTOR,
      permissoes: {
        ...UTILIZADOR_CONSULTOR.permissoes,
        configuracoes: Object.fromEntries(['consultar', 'editar', 'administrar'].map((o) => [o, 'todos'])),
      },
    }
    const perfil = (p: string, extra = {}) => ({ ...DISPOSICAO, perfil: p, nome_perfil: p, pessoais: 0, ...extra })
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/painel/perfis/consultor/': () => json(perfil('consultor')),
      'GET /api/painel/perfis/responsavel/': () => json(perfil('responsavel')),
      'PUT /api/painel/perfis/responsavel/': (_u, init) =>
        json(perfil('responsavel', { ...JSON.parse(String(init?.body)), personalizado: true })),
      'GET /api/painel/perfis/administrador/': () => json(perfil('administrador', { pessoais: 2 })),
      'PUT /api/painel/perfis/administrador/': (_u, init) =>
        json(perfil('administrador', { ...JSON.parse(String(init?.body)), personalizado: true, pessoais: 0 })),
    })
    desenhar('/configuracoes/dashboard')
    fireEvent.change(await screen.findByLabelText('Perfil'), { target: { value: 'responsavel' } })
    fireEvent.change(await screen.findByLabelText('Largura de Alertas'), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText('Altura de Alertas'), { target: { value: 'pequena' } })
    fireEvent.click(screen.getByRole('button', { name: 'Gravar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PUT')).toBe(true))
    const put = pedidos.find((p) => p.metodo === 'PUT')!
    expect(put.url.pathname).toBe('/api/painel/perfis/responsavel/')
    expect((put.corpo as { widgets: { largura?: string; altura?: string }[] }).widgets[0]).toMatchObject({
      largura: '1',
      altura: 'pequena',
    })
    expect(await screen.findByText(/gravado/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Repor de origem' })).toBeInTheDocument()

    // Quem já tem Dashboard pessoal: o Administrador vê quantos são e pode aplicar a todos.
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    fireEvent.change(screen.getByLabelText('Perfil'), { target: { value: 'administrador' } })
    expect(await screen.findByText(/2 pessoas com este perfil têm um Dashboard pessoal/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('checkbox', { name: /Aplicar também a quem já personalizou/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Gravar' }))
    await waitFor(() => expect(pedidos.filter((p) => p.metodo === 'PUT')).toHaveLength(2))
    expect((pedidos.filter((p) => p.metodo === 'PUT')[1].corpo as { aplicar_a_todos: boolean }).aplicar_a_todos).toBe(
      true,
    )
  })

  it('avisa quem vê o Dashboard pessoal quando o perfil tem um definido, e deixa passar a ele', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/saude/': () => json({ estado: 'ok', ambiente: 'dev' }),
      'GET /api/painel/': () => json({ ...DISPOSICAO, origem: 'pessoal', perfil_definido: true }),
      'POST /api/painel/repor/': () => json({ ...DISPOSICAO, origem: 'perfil', perfil_definido: true }),
      '/api/painel/widgets/alertas/': () => json({ itens: [] }),
      '/api/painel/widgets/tarefas/': () => json({ contadores: [], itens: [] }),
    })
    desenhar('/')
    expect(await screen.findByText(/Está a ver o seu Dashboard pessoal/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Usar o do meu perfil' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    await waitFor(() => expect(screen.queryByText(/Está a ver o seu Dashboard pessoal/)).toBeNull())
  })
})

describe('Fundos do Dashboard (D-62)', () => {
  it('aplica os fundos escolhidos aos quadros e aos contadores e grava-os', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/saude/': () => json({ estado: 'ok', ambiente: 'dev' }),
      'GET /api/painel/': () =>
        json({
          ...DISPOSICAO,
          widgets: [
            { chave: 'alertas', ativo: true, titulo: '', nome: 'Alertas', fundo: 'dourado', fundo_campos: 'marinho' },
            { chave: 'contadores', ativo: true, titulo: '', nome: 'Contadores', fundos: { imoveis: 'verde' } },
          ],
        }),
      'PUT /api/painel/': () => json(DISPOSICAO),
      '/api/painel/widgets/alertas/': () => json({ itens: [{ nome: 'Tarefas atrasadas', n: 2, caminho: '/t' }] }),
      '/api/painel/widgets/contadores/': () =>
        json({
          contadores: [
            { chave: 'imoveis', nome: 'Imóveis', n: 3, caminho: '/imoveis' },
            { chave: 'tarefas', nome: 'As minhas tarefas por fazer', n: 1, caminho: '/tarefas' },
          ],
        }),
    })
    desenhar('/')
    const [alertas] = await screen.findAllByRole('region')
    expect(alertas).toHaveClass('fundo-dourado', 'campos-marinho')
    expect(await screen.findByRole('link', { name: /Imóveis/ })).toHaveClass('contador', 'fundo-verde')
    expect(screen.getByRole('link', { name: /As minhas tarefas/ })).not.toHaveClass('fundo-verde')

    fireEvent.click(screen.getByRole('button', { name: 'Personalizar' }))
    fireEvent.change(await screen.findByLabelText('Fundo de Contadores'), { target: { value: 'marinho' } })
    fireEvent.change(screen.getByLabelText('Fundo do contador Imóveis'), { target: { value: 'normal' } })
    fireEvent.change(screen.getByLabelText('Fundo do contador As minhas tarefas por fazer'), {
      target: { value: 'dourado' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PUT')).toBe(true))
    const corpo = pedidos.find((p) => p.metodo === 'PUT')!.corpo as {
      widgets: { chave: string; fundo?: string; fundo_campos?: string; fundos?: Record<string, string> }[]
    }
    const cont = corpo.widgets.find((w) => w.chave === 'contadores')!
    expect(cont.fundo).toBe('marinho')
    expect(cont.fundos).toEqual({ tarefas: 'dourado' })
    expect(corpo.widgets.find((w) => w.chave === 'alertas')!.fundo_campos).toBe('marinho')
  })

  it('mostra as cores em dois grupos, tons suaves e tons fortes (D-75)', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/saude/': () => json({ estado: 'ok', ambiente: 'dev' }),
      'GET /api/painel/': () => json(DISPOSICAO),
      '/api/painel/widgets/alertas/': () => json({ itens: [] }),
      '/api/painel/widgets/contadores/': () => json({ contadores: [] }),
    })
    desenhar('/')
    fireEvent.click(await screen.findByRole('button', { name: 'Personalizar' }))
    const lista = await screen.findByLabelText('Fundo de Alertas')
    const grupos = lista.querySelectorAll('optgroup')
    expect([...grupos].map((g) => g.label)).toEqual(['Tons suaves', 'Tons fortes'])
    expect(within(grupos[0] as HTMLElement).getByRole('option', { name: 'Fundo: turquesa' })).toBeInTheDocument()
    expect(within(grupos[1] as HTMLElement).getByRole('option', { name: 'Fundo: bordeaux' })).toBeInTheDocument()
    expect(lista.querySelector('option')!.textContent).toBe('Fundo: normal')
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
