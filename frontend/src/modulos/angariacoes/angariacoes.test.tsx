import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const todas = (a: string) =>
  Object.fromEntries(['consultar', 'criar', 'editar', 'eliminar', 'aprovar'].map((o) => [o, a])) as Record<
    string,
    string
  >

const OPCOES = {
  operacoes: [
    { id: 40, nome: 'Venda', categoria: 'venda' },
    { id: 41, nome: 'Arrendamento', categoria: 'arrendamento' },
  ],
  regimes: [{ id: 70, nome: 'Exclusivo', categoria: 'exclusivo' }],
  momentos_pagamento: [{ id: 90, nome: '100% no CPCV' }],
  papeis: [{ id: 80, nome: 'Proprietário' }],
  modalidades: [
    { valor: 'percentagem', nome: 'Percentagem sobre o valor do negócio' },
    { valor: 'valor_fixo', nome: 'Valor fixo' },
    { valor: 'numero_rendas', nome: 'Número de rendas' },
    { valor: 'percentagem_base', nome: 'Percentagem sobre base contratual' },
  ],
  modalidades_por_operacao: {
    venda: ['percentagem', 'valor_fixo'],
    arrendamento: ['numero_rendas', 'percentagem_base', 'valor_fixo'],
  },
  formas_renovacao: [{ valor: 'documento', nome: 'Formalizada por documento' }],
  situacoes: [],
  estados: {},
  alertas_dias: [120, 60, 30],
  taxa_iva_omissao: 23,
  pode_criar: true,
  pode_transferir: false,
  pode_restaurar: false,
}

const CMI = {
  id: 3,
  referencia: 'CMI-000003',
  numero_contrato: '12/2026',
  imovel: 5,
  imovel_referencia: 'IMO-000005',
  imovel_descricao: 'Apartamento T2 Ensaio',
  imovel_fotografia: { imovel: 5, versao: 9 },
  operacao: 40,
  regime: 70,
  data_assinatura: '2026-06-01',
  data_inicio: '2026-06-01',
  prazo_meses: 6,
  data_fim: '2026-11-30',
  data_fim_vigente: '2026-11-30',
  situacao: 'em_curso',
  situacao_motivo: '',
  estado: 'ativa',
  estado_nome: 'Ativa',
  alerta: { dias: 16, limiar: 30 },
  assinado: true,
  modalidade_remuneracao: 'percentagem',
  valor_remuneracao: '5.0000',
  base_contratual: '',
  valor_minimo_remuneracao: null,
  taxa_iva: '23.00',
  remuneracao_inclui_iva: false,
  condicoes_pagamento: '',
  intervenientes_detalhe: [
    {
      entidade: 7,
      acessivel: true,
      nome_completo: 'Ana Ensaio',
      referencia: 'ENT-000007',
      papel: 80,
      papel_nome: 'Proprietário',
      quota: '100.0000',
    },
  ],
  renovacoes: [],
  correcoes: [],
  responsavel: 1,
  responsavel_nome: 'Consultor Demo',
  observacoes: '',
  nomes: {
    operacao: 'Venda',
    operacao_categoria: 'venda',
    regime: 'Exclusivo',
    regime_categoria: 'exclusivo',
    modalidade: 'Percentagem sobre o valor do negócio',
    situacao: 'Em curso',
  },
  criado_em: '2026-06-01T10:00:00Z',
  atualizado_em: '2026-06-01T10:00:00Z',
  versao: 2,
  acoes: { editar: true, eliminar: true, transferir: false },
}

const base = {
  '/api/auth/eu/': () =>
    json({
      ...UTILIZADOR_CONSULTOR,
      permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, angariacoes: todas('atribuidos') },
    }),
  '/api/angariacoes/opcoes/': () => json(OPCOES),
  'GET /api/angariacoes/3/': () => json(CMI),
  'GET /api/angariacoes/3/ligacoes/': () => json([]),
  'GET /api/listas/': () => json([]),
}

afterEach(() => vi.restoreAllMocks())

describe('Angariações', () => {
  it('ficha mostra aviso de expiração, ciclos e remuneração', async () => {
    simularApi(base)
    desenhar('/angariacoes/3')
    expect(await screen.findByText('Termina dentro de 16 dias')).toBeInTheDocument()
    expect(screen.getByText('Ciclo 1 — contrato inicial')).toBeInTheDocument()
    expect(screen.getByText(/5 % do valor do negócio/)).toBeInTheDocument()
    expect(screen.getByAltText('Fotografia do imóvel IMO-000005')).toHaveAttribute(
      'src',
      '/api/imoveis/5/fotografia/?v=9',
    )
  })

  it('lista mostra a miniatura da fotografia do imóvel', async () => {
    simularApi({
      ...base,
      'GET /api/angariacoes/': () =>
        json({
          count: 1,
          results: [
            {
              id: 3,
              referencia: 'CMI-000003',
              numero_contrato: '',
              imovel: 5,
              imovel_referencia: 'IMO-000005',
              imovel_descricao: 'Apartamento T2',
              imovel_fotografia: { imovel: 5, versao: 9 },
              operacao_nome: 'Venda',
              regime_nome: 'Exclusivo',
              data_inicio: null,
              data_fim_vigente: null,
              estado: 'por_assinar',
              estado_nome: 'Por assinar',
              alerta: null,
              tempo_restante: { dias: 45, cor: 'laranja' },
              partes: [],
              responsavel_nome: 'Consultor Demo',
            },
          ],
        }),
    })
    const { container } = desenhar('/angariacoes')
    await screen.findByText('IMO-000005')
    expect(screen.getByText('Faltam 45 dias')).toHaveClass('etiqueta-tempo-laranja')
    expect(container.querySelector('.celula-miniatura img')).toHaveAttribute(
      'src',
      '/api/imoveis/5/fotografia/?tamanho=miniatura&v=9',
    )
  })

  it('renovação propõe o dia seguinte ao fim e envia o pedido', async () => {
    const pedidos = simularApi({
      ...base,
      'POST /api/angariacoes/3/renovar/': () => json({ ...CMI, versao: 3 }, 201),
    })
    desenhar('/angariacoes/3')
    fireEvent.click(await screen.findByRole('button', { name: 'Registar renovação' }))
    const dialogo = await screen.findByRole('dialog', { hidden: true, name: 'Registar renovação' })
    expect(within(dialogo).getByLabelText('Início da renovação')).toHaveValue('2026-12-01')
    expect(within(dialogo).getByLabelText('Prazo (meses)')).toHaveValue('6')
    fireEvent.change(within(dialogo).getByLabelText('Forma'), { target: { value: 'documento' } })
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Registar renovação', hidden: true }))
    await waitFor(() => expect(pedidos.some((p) => p.url.pathname.endsWith('/renovar/'))).toBe(true))
    expect(pedidos.find((p) => p.url.pathname.endsWith('/renovar/'))!.corpo).toEqual({
      forma: 'documento',
      data_inicio: '2026-12-01',
      prazo_meses: 6,
      observacoes: '',
    })
  })

  it('CMI assinado: edição não mostra datas e não as envia', async () => {
    const pedidos = simularApi({ ...base, 'PATCH /api/angariacoes/3/': () => json(CMI) })
    desenhar('/angariacoes/3/editar')
    expect(await screen.findByText(/só podem ser alterados por/)).toBeInTheDocument()
    expect(screen.queryByLabelText('Data de início')).not.toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('N.º do contrato'), { target: { value: '13/2026' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PATCH')).toBe(true))
    const corpo = pedidos.find((p) => p.metodo === 'PATCH')!.corpo as Record<string, unknown>
    expect(corpo).not.toHaveProperty('data_inicio')
    expect(corpo.versao).toBe(2)
  })

  it('modalidades de remuneração dependem da operação', async () => {
    simularApi({
      ...base,
      'GET /api/angariacoes/': () => json({ count: 0, results: [] }),
      'GET /api/imoveis/5/': () =>
        json({
          id: 5,
          referencia: 'IMO-000005',
          localidade: 'Ensaio',
          nomes: { tipo: 'Apartamento', tipologia: 'T2' },
        }),
    })
    desenhar('/angariacoes/nova?imovel=5')
    const operacao = await screen.findByLabelText('Tipo (operação)')
    await waitFor(() => expect(operacao.querySelectorAll('option').length).toBe(3))
    fireEvent.change(operacao, { target: { value: '41' } })
    const nomes = [...screen.getByLabelText('Modalidade').querySelectorAll('option')].map((o) => o.textContent)
    expect(nomes).toEqual(['—', 'Valor fixo', 'Número de rendas', 'Percentagem sobre base contratual'])
  })

  it('mostra a data fim calculada e envia o sinal e o momento do pagamento', async () => {
    const pedidos = simularApi({
      ...base,
      'GET /api/angariacoes/': () => json({ count: 0, results: [] }),
      'POST /api/angariacoes/': () => json({ campos: {} }, 400),
      'GET /api/imoveis/5/': () =>
        json({
          id: 5,
          referencia: 'IMO-000005',
          localidade: 'Ensaio',
          nomes: { tipo: 'Apartamento', tipologia: 'T2' },
        }),
    })
    desenhar('/angariacoes/nova?imovel=5')
    expect(screen.queryByLabelText('Data de assinatura')).not.toBeInTheDocument()
    fireEvent.change(await screen.findByLabelText('Data de início'), { target: { value: '2026-01-31' } })
    fireEvent.change(screen.getByLabelText('Prazo (meses)'), { target: { value: '1' } })
    expect(screen.getByText('27/02/2026')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Prazo (meses)'), { target: { value: '6' } })
    expect(screen.getByText('30/07/2026')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Momento do pagamento').querySelectorAll('option').length).toBe(2))
    fireEvent.change(screen.getByLabelText('Momento do pagamento'), { target: { value: '90' } })
    fireEvent.change(screen.getByLabelText('Sinal mínimo do comprador'), { target: { value: '15' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({
      momento_pagamento: 90,
      sinal_valor: '15',
      sinal_unidade: 'percentagem',
      taxa_iva: '23', // D-80: preenchida com a taxa por omissão
    })
  })

  it('sem imóvel não se cria angariação: indica o caminho pelo imóvel', async () => {
    simularApi({ ...base })
    desenhar('/angariacoes/nova')
    expect(await screen.findByText(/criam-se a partir da ficha do imóvel/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Guardar' })).not.toBeInTheDocument()
  })
})
