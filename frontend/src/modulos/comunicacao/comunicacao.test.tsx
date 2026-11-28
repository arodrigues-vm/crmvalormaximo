import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const acesso = { consultar: 'atribuidos', criar: 'atribuidos', editar: 'atribuidos' }
const UTIL = { ...UTILIZADOR_CONSULTOR, permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, comunicacao: acesso } }

const uso = (usado: number, limite: number | null) => ({ usado, limite })
const CONSUMO = {
  utilizador: { nome: 'Os seus envios', dia: uso(1, 2), mes: uso(1, 1000) },
  empresa: { nome: 'Empresa', dia: uso(1, 300), mes: uso(1, 9000) },
  fornecedor: { nome: 'Brevo (limite real do plano)', dia: uso(1, 300), mes: uso(1, null) },
  alerta_percentagem: 80,
  modo: 'simulacao',
}

const ENVIO = {
  id: 7,
  referencia: 'EML-000007',
  tipo: 'campanha',
  tipo_nome: 'Campanha',
  estado: 'preparado',
  estado_nome: 'Preparado (ainda não enviado)',
  remetente: 1,
  remetente_nome: 'Valor Máximo <geral@exemplo.pt>',
  assunto: 'Novidades de dezembro',
  corpo: 'Olá {nome}',
  entidade: null,
  entidade_nome: null,
  plano: 3,
  plano_nome: 'Compradores',
  fundamento: 'consentimento',
  modo: '',
  motivo_pedido: '',
  pedido_por_nome: null,
  pedido_em: null,
  autorizado_por_nome: null,
  autorizado_em: null,
  autorizado_n: null,
  motivo_decisao: '',
  submetido_em: null,
  motivo_cancelamento: '',
  responsavel: 1,
  responsavel_nome: 'Consultor Demo',
  resumo: {
    total: 3,
    por_enviar: 2,
    excluidos: 1,
    motivos_exclusao: [{ motivo: 'Sem email.', n: 1 }],
    estados: { preparado: 2, excluido: 1, submetido: 0, aceite: 0, entregue: 0, falhou: 0 },
    avisos: [],
  },
  criado_em: '2026-11-28T10:00:00Z',
  versao: 1,
  acoes: { editar: true, aprovar: false },
}

afterEach(() => vi.restoreAllMocks())

describe('Comunicação (AT-14)', () => {
  it('pré-visualiza os destinatários, confirma o número e pede autorização acima do limite', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/comunicacao/envios/7/': () => json(ENVIO),
      '/api/comunicacao/envios/7/destinatarios/': () => json([]),
      '/api/comunicacao/envios/opcoes/': () =>
        json({ remetentes: [], planos: [], consumo: CONSUMO, modo: 'simulacao' }),
      'POST /api/comunicacao/envios/7/enviar/': () =>
        json(
          {
            detail: 'Este envio ultrapassa um limite interno e precisa de autorização.',
            codigo: 'limite_interno',
            pode_exceder: false,
            excessos: [{ limite: 'Limite diário do utilizador', valor: 2, usado: 1, pedido: 2 }],
          },
          409,
        ),
      'POST /api/comunicacao/envios/7/pedir-autorizacao/': () =>
        json({ ...ENVIO, estado: 'aguarda_autorizacao', estado_nome: 'À espera de autorização' }),
    })
    desenhar('/comunicacao/7')
    expect(await screen.findByText(/Preparado não é enviado/)).toBeInTheDocument()
    const resumo = screen.getByTestId('resumo-destinatarios')
    expect(within(resumo).getByText('2')).toBeInTheDocument()
    expect(within(resumo).getByText('Sem email. — 1')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Enviar…' }))
    const dialogo = await screen.findByRole('dialog')
    expect(await within(dialogo).findByText(/Modo de ensaio/)).toBeInTheDocument()
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Enviar 2 emails' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.url.pathname.endsWith('/enviar/'))
      expect(p?.corpo).toEqual({ confirmar_n: 2, exceder: false, motivo: '' })
    })
    expect(await within(dialogo).findByText(/Limite diário do utilizador: 2/)).toBeInTheDocument()
    expect(within(dialogo).queryByRole('button', { name: /Exceder/ })).not.toBeInTheDocument()
    fireEvent.change(within(dialogo).getByLabelText('Motivo do pedido de autorização'), {
      target: { value: 'Campanha de Natal' },
    })
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Pedir autorização' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.url.pathname.endsWith('/pedir-autorizacao/'))
      expect(p?.corpo).toEqual({ motivo: 'Campanha de Natal' })
    })
  })
})
