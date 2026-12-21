import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const todas = (a: string) =>
  Object.fromEntries(['consultar', 'criar', 'editar', 'eliminar', 'aprovar'].map((o) => [o, a])) as Record<
    string,
    string
  >

const ADMIN = {
  ...UTILIZADOR_CONSULTOR,
  id: 99,
  nome: 'Administrador Ensaio',
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, faturacao: todas('todos') },
}

const DOCUMENTO = {
  id: 3,
  referencia: 'DOC-000003',
  comissao: 4,
  comissao_referencia: 'COM-000004',
  transacao_referencia: 'TRA-000009',
  consultor: 5,
  consultor_nome: 'Ana Ensaio',
  tipo: 80,
  tipo_nome: 'Fatura',
  tipo_categoria: 'fatura',
  serie: 'A',
  numero: '12',
  data_emissao: '2026-11-20',
  base: '1250.00',
  iva: '287.50',
  retencao: '250.00',
  total: '1537.50',
  saldo: { a_pagar: '1287.50', pago: '1000.00', em_aberto: '287.50', estornos_pendentes: '0.00' },
  criado_em: '2026-11-20T10:00:00Z',
  prestacao: null,
  prestacao_descricao: null,
  taxa_iva: '23.00',
  documento_original: null,
  documento_original_referencia: null,
  movimentos: [
    {
      id: 21,
      tipo: 'pagamento',
      tipo_nome: 'Pagamento',
      estado: 'efetivo',
      estado_nome: 'Efetivo',
      data_efetiva: '2026-11-21',
      registado_em: '2026-11-21T10:00:00Z',
      valor: '1000.00',
      meio: null,
      meio_nome: 'Transferência bancária',
      referencia_pagamento: '',
      estorno_de: null,
      motivo: '',
      criado_por_nome: 'Administrador Ensaio',
      decidido_por_nome: null,
      decidido_em: null,
      motivo_decisao: '',
      estornavel: '1000.00',
    },
  ],
  responsavel: 5,
  observacoes: '',
  atualizado_em: '2026-11-21T10:00:00Z',
  versao: 2,
  acoes: { editar: true, eliminar: true, aprovar: true },
}

afterEach(() => vi.restoreAllMocks())

describe('Faturação dos consultores (D-49)', () => {
  it('documento novo: base proposta, IVA, retenção na fonte e Segurança Social calculados (D-91, D-92)', async () => {
    const comissao = {
      id: 4,
      referencia: 'COM-000004',
      transacao_referencia: 'TRA-000009',
      beneficiarios: [{ id: 1, lado: 'angariacao', utilizador: 5, utilizador_nome: 'Ana Ensaio' }],
      prestacoes: [{ id: 8, utilizador: 5, momento: 'cpcv', momento_nome: 'CPCV', valor: '1000.00' }],
      pagamentos_consultores: [
        {
          utilizador: 5,
          utilizador_nome: 'Ana Ensaio',
          a_receber: '2500.00',
          faturado: '0.00',
          pago: '0.00',
          por_pagar: '0.00',
          base_por_faturar: '2500.00',
        },
      ],
    }
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/comissoes/4/': () => json(comissao),
      'GET /api/documentos-consultor/opcoes/': () =>
        json({ tipos: [{ id: 1, nome: 'Fatura', categoria: '' }], meios: [], pode_criar: true }),
      'GET /api/documentos-consultor/': () => json({ count: 0, results: [] }),
      'POST /api/documentos-consultor/': () => json(DOCUMENTO, 201),
      'GET /api/documentos-consultor/3/': () => json(DOCUMENTO),
    })
    desenhar('/faturacao/documentos/novo?comissao=4&consultor=5')
    const base = await screen.findByLabelText(/^Base, sem IVA/)
    await waitFor(() => expect(base).toHaveValue('2500')) // o que falta faturar à Ana
    fireEvent.change(screen.getByLabelText('Prestação'), { target: { value: '8' } })
    expect(base).toHaveValue('1000') // o valor da prestação
    fireEvent.change(base, { target: { value: '1250' } }) // pode alterar
    fireEvent.change(screen.getByLabelText('Taxa de retenção na fonte (%)'), { target: { value: '25' } })
    // Os três valores têm o mesmo aspeto do IVA: o valor calculado aparece no próprio campo (D-92).
    fireEvent.change(screen.getByLabelText('Taxa de IVA (%)'), { target: { value: '23' } })
    expect(screen.getByLabelText('IVA (€)')).toHaveValue('287,50')
    expect(screen.getByLabelText('Total do documento (€)')).toHaveValue('1537,50')
    expect(screen.getByLabelText('Retenção na fonte (€)')).toHaveValue('312,50')
    fireEvent.change(screen.getByLabelText('Taxa de Segurança Social (%)'), { target: { value: '21,4' } })
    expect(screen.getByLabelText('Retenção Segurança Social (€)')).toHaveValue('267,50')
    // Escrever outro valor fica esse valor (o documento tem outro valor) e é enviado.
    fireEvent.change(screen.getByLabelText('Retenção Segurança Social (€)'), { target: { value: '260' } })
    expect(screen.getByLabelText('Retenção Segurança Social (€)')).toHaveValue('260')
    fireEvent.change(screen.getByLabelText(/^Tipo de documento/), { target: { value: '1' } })
    fireEvent.change(screen.getByLabelText(/^Número/), { target: { value: '7' } })
    fireEvent.change(screen.getByLabelText(/^Data de emissão/), { target: { value: '2026-12-20' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() =>
      expect(pedidos.some((p) => p.metodo === 'POST' && p.url.pathname.endsWith('consultor/'))).toBe(true),
    )
    const corpo = pedidos.find((p) => p.metodo === 'POST' && p.url.pathname.endsWith('consultor/'))!.corpo
    expect(corpo).toMatchObject({
      base: '1250',
      taxa_iva: '23',
      taxa_retencao: '25',
      taxa_seguranca_social: '21.4',
      seguranca_social: '260',
      prestacao: 8,
    })
    expect(corpo).not.toHaveProperty('retencao') // o servidor calcula-a
    expect(corpo).not.toHaveProperty('iva')
  })

  it('a ficha mostra o que falta pagar e regista um pagamento parcial', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/documentos-consultor/3/': () => json(DOCUMENTO),
      '/api/documentos-consultor/opcoes/': () =>
        json({ tipos: [], meios: [{ id: 90, nome: 'Transferência bancária' }], pode_criar: true }),
      'POST /api/documentos-consultor/3/pagamento/': () => json(DOCUMENTO, 201),
    })
    desenhar('/faturacao/documentos/3')
    expect(await screen.findByText(/^287,50\s€$/, { selector: 'strong' })).toBeInTheDocument() // em falta
    expect(screen.getByRole('button', { name: 'Estornar' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Registar pagamento' }))
    const dialogo = within(await screen.findByRole('dialog'))
    expect(dialogo.getByLabelText('Valor (€)')).toHaveValue('287.5')
    fireEvent.change(dialogo.getByLabelText('Valor (€)'), { target: { value: '100,5' } })
    fireEvent.change(dialogo.getByLabelText('Meio de pagamento'), { target: { value: '90' } })
    fireEvent.click(dialogo.getByRole('button', { name: 'Registar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({ valor: '100.5', meio: 90 })
  })

  it('pedir estorno envia o pagamento, o valor e o motivo', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/documentos-consultor/3/': () => json(DOCUMENTO),
      'POST /api/documentos-consultor/3/estorno/': () => json(DOCUMENTO, 201),
    })
    desenhar('/faturacao/documentos/3')
    fireEvent.click(await screen.findByRole('button', { name: 'Estornar' }))
    const dialogo = within(await screen.findByRole('dialog'))
    fireEvent.change(dialogo.getByLabelText('Valor a estornar (€)'), { target: { value: '300' } })
    fireEvent.change(dialogo.getByLabelText('Motivo'), { target: { value: 'Pago a mais' } })
    fireEvent.click(dialogo.getByRole('button', { name: 'Pedir estorno' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({
      pagamento: 21,
      valor: '300',
      motivo: 'Pago a mais',
    })
  })
})
