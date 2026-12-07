import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { json, simularApi } from '../../../test/utilitarios'
import type { DadosRelatorio } from '../api'
import { RelatorioAngariacao } from './RelatorioAngariacao'

const SECCOES = [
  { id: 1, chave: 'resumo', nome: 'Resumo em números' },
  { id: 2, chave: 'graficos', nome: 'Gráficos da atividade' },
  { id: 3, chave: 'contactos', nome: 'Contactos gerados' },
  { id: 4, chave: 'propostas', nome: 'Propostas recebidas' },
]

const DADOS: DadosRelatorio = {
  de: '2026-10-01',
  ate: '2026-12-01',
  titulo: {
    referencia_imovel: 'IMO-000001',
    referencia_cmi: 'CMI-000001',
    proprietarios: ['Ana Ensaio'],
    tem_fotografia: false,
    imovel_id: 3,
  },
  imovel: [{ rotulo: 'Tipologia', valor: 'T3' }],
  contrato: [],
  indicadores: {
    dias_no_mercado: 60,
    dias_para_fim: 120,
    preco: '250000.00',
    contactos: 3,
    proprios: 2,
    partilha: 1,
    mantem_interesse: 1,
    visitas_realizadas: 2,
    visitas_agendadas: 1,
    propostas: 1,
    melhor_proposta: '242000.00',
    melhor_proposta_pct: '96.8',
    marketing_realizadas: 4,
    marketing_previstas: 5,
    marketing_previstas_feitas: 4,
  },
  mensal: [
    { mes: '2026-10', contactos: 2, visitas: 1, propostas: 0, marketing: 2 },
    { mes: '2026-11', contactos: 1, visitas: 1, propostas: 1, marketing: 2 },
  ],
  funil: [
    { etapa: 'Contactos', total: 3 },
    { etapa: 'Visitaram', total: 2 },
  ],
  opiniao_media: [],
  opiniao_escala: [],
  compraria: { sim: 1, nao: 0, sem_resposta: 1 },
  marketing: [],
  proximas: [],
  tarefas: [],
  contactos: [
    {
      nome: 'Bruno Ensaio',
      origem: 'Nossa agência',
      partilha: false,
      primeiro: '2026-10-05',
      visitas: 1,
      proposta: true,
      interesse: 'Sim',
      grau: 'Alto',
    },
  ],
  visitas: [],
  propostas: [
    {
      data: '2026-11-10',
      nome: 'Bruno Ensaio',
      estado: 'Em negociação',
      estado_categoria: 'negociacao',
      valor: '242000.00',
      ultima: '1',
      rondas: 1,
    },
  ],
}

function desenhar(caminho = '/angariacoes/7/relatorio') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const router = createMemoryRouter([{ path: '/angariacoes/:id/relatorio', element: <RelatorioAngariacao /> }], {
    initialEntries: [caminho],
  })
  render(
    <QueryClientProvider client={qc}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  )
}

function simular(dados: (url: URL) => Response = () => json(DADOS)) {
  return simularApi({
    'GET /api/angariacoes/7/': () => json({ id: 7, data_inicio: '2026-10-01' }),
    'GET /api/angariacoes/opcoes/': () => json({ seccoes_relatorio: SECCOES }),
    'GET /api/angariacoes/7/relatorio-proprietario/dados/': dados,
    'POST /api/angariacoes/7/relatorio-proprietario/impresso/': () => new Response(null, { status: 204 }),
  })
}

beforeEach(() => {
  try {
    localStorage.clear()
  } catch {
    /* sem armazenamento */
  }
})
afterEach(() => vi.restoreAllMocks())

describe('Ecrã do relatório para os proprietários (D-71)', () => {
  it('mostra o resumo em números, os gráficos e as tabelas com os dados do servidor', async () => {
    const pedidos = simular()
    desenhar()
    const folha = await screen.findByRole('article', { name: 'Relatório para os proprietários' })
    expect(within(folha).getByText('dias no mercado')).toBeInTheDocument()
    expect(within(folha).getByText(/2 da nossa agência · 1 de parceiras/)).toBeInTheDocument()
    expect(within(folha).getByText(/96,8% do preço/)).toBeInTheDocument()
    expect(within(folha).getByText('Atividade mês a mês')).toBeInTheDocument()
    expect(within(folha).getByText('Do contacto à proposta')).toBeInTheDocument()
    expect(within(folha).getAllByText('Bruno Ensaio').length).toBeGreaterThan(0)
    const p = pedidos.find((x) => x.url.pathname.endsWith('/relatorio-proprietario/dados/'))!
    expect(p.url.searchParams.get('de')).toBe('2026-10-01')
    expect(p.url.searchParams.get('nomes')).toBe('completo')
  })

  it('pede os nomes anónimos e o período escolhido ao servidor', async () => {
    const pedidos = simular()
    desenhar()
    await screen.findByRole('article')
    fireEvent.change(screen.getByLabelText('Até'), { target: { value: '2026-11-30' } })
    fireEvent.change(screen.getByLabelText(/Nomes dos interessados/), { target: { value: 'anonimo' } })
    await waitFor(() =>
      expect(
        pedidos.some(
          (x) =>
            x.url.pathname.endsWith('/dados/') &&
            x.url.searchParams.get('nomes') === 'anonimo' &&
            x.url.searchParams.get('ate') === '2026-11-30',
        ),
      ).toBe(true),
    )
  })

  it('a mensagem aparece no topo e «Imprimir» fica na auditoria antes de abrir a impressão', async () => {
    const imprimir = vi.spyOn(window, 'print').mockImplementation(() => {})
    const pedidos = simular()
    desenhar()
    const folha = await screen.findByRole('article')
    fireEvent.change(screen.getByLabelText(/Mensagem para os proprietários/), {
      target: { value: 'Ponto de situação do mês' },
    })
    expect(within(folha).getByText('Ponto de situação do mês')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Imprimir ou guardar em PDF' }))
    await waitFor(() => expect(imprimir).toHaveBeenCalled())
    const p = pedidos.find((x) => x.url.pathname.endsWith('/impresso/'))!
    expect(p.corpo).toEqual({
      de: '2026-10-01',
      ate: expect.any(String),
      seccoes: ['resumo', 'graficos', 'contactos', 'propostas'],
      nomes: 'completo',
    })
  })

  it('só mostra as secções escolhidas', async () => {
    try {
      localStorage.setItem('relatorio-proprietarios:config', JSON.stringify({ seccoes: ['contactos'] }))
    } catch {
      /* sem armazenamento */
    }
    simular()
    desenhar()
    const folha = await screen.findByRole('article')
    expect(within(folha).getByText('Contactos gerados')).toBeInTheDocument()
    expect(within(folha).queryByText('Resumo em números')).not.toBeInTheDocument()
    expect(within(folha).queryByText('Atividade mês a mês')).not.toBeInTheDocument()
  })

  it('mostra os erros do período junto ao campo', async () => {
    simular(() => json({ ate: ['A data final tem de ser igual ou posterior à inicial.'] }, 400))
    desenhar('/angariacoes/7/relatorio?de=2026-12-01&ate=2026-10-01')
    expect(await screen.findByText(/A data final tem de ser igual/)).toBeInTheDocument()
  })
})
