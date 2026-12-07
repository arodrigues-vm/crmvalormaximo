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
  { id: 5, chave: 'comparacao', nome: 'Comparação com imóveis semelhantes' },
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
  comparacao: {
    disponivel: true,
    criterios: 'Moradia · Venda · concelho de Ensaio · área entre 75 e 125 m²',
    minimo: 3,
    meses: 24,
    este: { preco: '250000.00', preco_m2: '2500', dias: 60 },
    a_venda: { n: 1, preco: null, preco_m2: null, dias: null },
    vendidos: { n: 3, preco: '220000', preco_m2: '2200', dias: 140 },
  },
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

const HISTORICO = [
  {
    id: 1,
    forma: 'pdf',
    forma_nome: 'PDF simples descarregado',
    de: '2026-10-01',
    ate: '2026-12-01',
    seccoes: ['resumo'],
    nomes: 'completo',
    destinatarios: '',
    criado_em: '2026-12-01T10:00:00Z',
    criado_por: 'Consultor Demo',
    ligacao: null,
    envios: [],
  },
]
const LIGACAO = {
  id: 9,
  url: 'http://localhost/relatorio/abc',
  de: null,
  seccoes: ['resumo'],
  nomes: 'completo',
  mensagem: '',
  ativa: true,
  disponivel: true,
  acessos: 0,
  ultimo_acesso: null,
  criado_em: '2026-12-07T10:00:00Z',
  criado_por: 'Consultor Demo',
  desligada_em: null,
  valida_ate: '2027-06-01',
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
    'GET /api/angariacoes/7/relatorio-proprietario/historico/': () => json({ historico: HISTORICO, ligacoes: [] }),
    'GET /api/angariacoes/7/relatorio-proprietario/envio/': () =>
      json({
        pode_enviar: true,
        destinatarios: [{ id: 21, nome: 'Ana Ensaio', email: 'ana@exemplo.pt' }],
        remetentes: [{ valor: '3', nome: 'Valor Máximo <geral@exemplo.pt>' }],
        assunto: 'Relatório da angariação do seu imóvel (IMO-000001)',
        texto: 'Olá {nome},\n{mensagem}\n{ligacao}',
        modo: 'simulacao',
      }),
    'POST /api/angariacoes/7/relatorio-proprietario/enviar/': () =>
      json(
        {
          historico: {
            ...HISTORICO[0],
            forma: 'email',
            envios: [
              { referencia: 'EML-1', nome: 'Ana Ensaio', estado: 'Aceite pelo fornecedor', estado_chave: 'aceite' },
            ],
          },
          ligacao: LIGACAO,
          erros: [],
        },
        201,
      ),
    'POST /api/angariacoes/7/relatorio-proprietario/ligacoes/': () => json(LIGACAO, 201),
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
      seccoes: ['resumo', 'graficos', 'contactos', 'propostas', 'comparacao'],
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

describe('Partilhar e comparar (D-72)', () => {
  it('mostra a comparação com imóveis semelhantes e o histórico', async () => {
    simular()
    desenhar()
    const folha = await screen.findByRole('article')
    expect(within(folha).getByText('Comparação com imóveis semelhantes')).toBeInTheDocument()
    expect(within(folha).getByText('semelhantes à venda agora')).toBeInTheDocument()
    expect(within(folha).getAllByText('Dados insuficientes').length).toBeGreaterThan(0)
    expect(within(folha).getByText(/concelho de Ensaio/)).toBeInTheDocument()
    expect(await screen.findByText('PDF simples')).toBeInTheDocument()
  })

  it('envia por email com as secções escolhidas', async () => {
    const pedidos = simular()
    desenhar()
    await screen.findByRole('article')
    fireEvent.click(screen.getByRole('button', { name: 'Enviar por email…' }))
    const botao = await screen.findByRole('button', { name: 'Enviar a 1 proprietário(s)' })
    fireEvent.click(botao)
    expect(await screen.findByText(/Email enviado com o PDF em anexo/)).toBeInTheDocument()
    const p = pedidos.find((x) => x.url.pathname.endsWith('/enviar/'))!
    expect(p.corpo).toMatchObject({
      destinatarios: [21],
      remetente: 3,
      seccoes: ['resumo', 'graficos', 'contactos', 'propostas', 'comparacao'],
      nomes: 'completo',
      texto: 'Olá {nome},\n{mensagem}\n{ligacao}',
    })
  })

  it('cria a ligação de consulta e mostra-a para copiar', async () => {
    const pedidos = simular()
    desenhar()
    await screen.findByRole('article')
    fireEvent.click(screen.getByRole('button', { name: 'Criar ligação de consulta…' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Criar ligação' }))
    expect(await screen.findByDisplayValue('http://localhost/relatorio/abc')).toBeInTheDocument()
    const p = pedidos.find((x) => x.url.pathname.endsWith('/ligacoes/'))!
    expect(p.corpo).toMatchObject({ de: null, nomes: 'completo' })
  })

  it('a página pública mostra o relatório ou avisa que a ligação já não funciona', async () => {
    const { RelatorioPublico } = await import('./RelatorioPublico')
    simularApi({
      'GET /api/publico/relatorio/bom/': () => json({ ...DADOS, seccoes: ['resumo'], mensagem: 'Olá a todos' }),
    })
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const router = createMemoryRouter([{ path: '/relatorio/:codigo', element: <RelatorioPublico /> }], {
      initialEntries: ['/relatorio/bom'],
    })
    render(
      <QueryClientProvider client={qc}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    )
    const folha = await screen.findByRole('article')
    expect(within(folha).getByText('Olá a todos')).toBeInTheDocument()
    expect(within(folha).getByText('dias no mercado')).toBeInTheDocument()
    expect(within(folha).queryByText('Contactos gerados')).not.toBeInTheDocument()
    await router.navigate('/relatorio/mau')
    expect(await screen.findByText(/Esta ligação já não está disponível/)).toBeInTheDocument()
  })
})
