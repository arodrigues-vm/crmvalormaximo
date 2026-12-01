import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

afterEach(() => vi.restoreAllMocks())

const U = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    'apoio-angariacao': { consultar: 'todos' },
    oportunidades: { consultar: 'atribuidos', editar: 'atribuidos' },
  },
}

const REUNIAO = {
  id: 5,
  referencia: 'REU-000005',
  oportunidade: 7,
  oportunidade_referencia: 'OPO-000007',
  entidade_nome: 'Maria Silva',
  imovel: 3,
  imovel_referencia: 'IMO-000003',
  data: '2030-01-10T10:00:00Z',
  participantes: [4],
  participantes_nomes: ['Maria Silva'],
  checklist: [
    {
      fase: 'Antes da reunião',
      descricao: '',
      itens: [
        { texto: 'Estudar o imóvel', detalhe: '', feito: true },
        { texto: 'Preparar a análise da concorrência', detalhe: '', feito: false },
      ],
    },
  ],
  progresso: { feitos: 1, total: 2 },
  servicos: [],
  servicos_nomes: [],
  regime_pretendido: null,
  regime_nome: null,
  objecoes: [],
  objecoes_nomes: [],
  causa: '',
  resultado: 80,
  resultado_nome: 'Acordo com exclusividade',
  resultado_categoria: 'acordo_exclusivo',
  angariacao: null,
  angariacao_referencia: null,
  compromisso: null,
  tarefa_confirmacao: 12,
  tarefa_confirmacao_prazo: '2030-01-09',
  tarefa_confirmacao_feita: false,
  observacoes: '',
  responsavel_nome: 'Consultor',
  versao: 2,
  acoes: { editar: true },
}

const BASE = {
  '/api/auth/eu/': () => json(U),
  '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
}

describe('Reunião de angariação (Fase C)', () => {
  it('marca um item da checklist com a versão e lembra o CMI quando há acordo', async () => {
    const pedidos = simularApi({
      ...BASE,
      '/api/angariacao/reunioes/5/': () => json(REUNIAO),
      'PATCH /api/angariacao/reunioes/5/': () => json({ ...REUNIAO, versao: 3 }),
    })
    desenhar('/angariacao/reunioes/5')
    expect(await screen.findByText(/crie o CMI/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'tarefa para 09/01/2030' })).toHaveAttribute('href', '/tarefas/12')
    fireEvent.click(await screen.findByLabelText(/Preparar a análise da concorrência/))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'PATCH')
      expect(p?.corpo).toMatchObject({ versao: 2 })
      const ck = (p?.corpo as { checklist: typeof REUNIAO.checklist }).checklist
      expect(ck[0].itens.map((i) => i.feito)).toEqual([true, true])
    })
  })

  it('cria a reunião a partir da oportunidade, só com os serviços disponíveis', async () => {
    const pedidos = simularApi({
      ...BASE,
      '/api/angariacao/reunioes/opcoes/': () =>
        json({
          servicos: [{ id: 30, nome: 'Fotografia profissional' }],
          regimes: [],
          resultados: [],
          objecoes: [],
          angariacoes: [],
        }),
      'POST /api/angariacao/reunioes/': () => json({ ...REUNIAO, id: 6 }, 201),
      '/api/angariacao/reunioes/6/': () => json({ ...REUNIAO, id: 6 }),
    })
    desenhar('/angariacao/reunioes/nova?oportunidade=7')
    fireEvent.change(await screen.findByLabelText(/Data e hora/), { target: { value: '2030-01-10T10:00' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'POST' && x.url.pathname === '/api/angariacao/reunioes/')
      expect(p?.corpo).toMatchObject({ oportunidade: 7, resultado: null })
    })
  })
})

describe('Reunião: editar participantes (D-42)', () => {
  it('retira um participante e envia a lista com a versão', async () => {
    const pedidos = simularApi({
      ...BASE,
      '/api/angariacao/reunioes/5/': () =>
        json({ ...REUNIAO, participantes: [4, 9], participantes_nomes: ['Maria Silva', 'João Silva'] }),
      '/api/angariacao/reunioes/opcoes/': () =>
        json({ servicos: [], regimes: [], resultados: [], objecoes: [], angariacoes: [] }),
      'PATCH /api/angariacao/reunioes/5/': () => json(REUNIAO),
    })
    desenhar('/angariacao/reunioes/5/editar')
    expect(await screen.findByText('João Silva')).toBeInTheDocument()
    fireEvent.click(screen.getAllByRole('button', { name: 'Retirar' })[1])
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'PATCH')
      expect(p?.corpo).toMatchObject({ participantes: [4], versao: 2 })
    })
  })
})
