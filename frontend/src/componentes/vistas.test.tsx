import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../test/utilitarios'

const todas = (a: string) =>
  Object.fromEntries(['consultar', 'criar', 'editar', 'eliminar', 'exportar'].map((o) => [o, a])) as Record<
    string,
    string
  >
const UTILIZADOR = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, oportunidades: todas('atribuidos') },
}
const OPORTUNIDADE = {
  id: 4,
  referencia: 'OPA-000004',
  entidade: 2,
  entidade_nome: 'Proprietária Ensaio',
  imovel: null,
  imovel_descricao: 'Moradia T3 · Lisboa',
  operacao_nome: 'Venda',
  estado_nome: 'Contacto',
  estado_categoria: 'aberta',
  preco_pretendido: '350000.00',
  prazo_vender: '',
}
const COLUNAS = [
  { id: 1, nome: 'Contacto', categoria: 'aberta' },
  { id: 2, nome: 'Pré-angariação', categoria: 'aberta' },
]
const OPCOES = { estados: COLUNAS, pode_criar: true }

afterEach(() => vi.restoreAllMocks())

describe('Vistas Cartões e Quadro (F2-04)', () => {
  it('Cartões mostram a mesma página da lista', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/oportunidades/opcoes/': () => json(OPCOES),
      '/api/oportunidades/': () => json({ count: 1, results: [OPORTUNIDADE] }),
    })
    desenhar('/oportunidades')
    fireEvent.click(await screen.findByRole('button', { name: 'Cartões' }))
    const titulo = await screen.findByRole('link', { name: 'Proprietária Ensaio' })
    expect(titulo).toHaveAttribute('href', '/oportunidades/4')
    expect(screen.getByText('Moradia T3 · Lisboa')).toBeInTheDocument()
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it('Quadro: colunas da lista configurável e mover grava com a versão', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/oportunidades/opcoes/': () => json(OPCOES),
      '/api/oportunidades/quadro/': () =>
        json({
          total: 1,
          limite: 300,
          campo: 'estado',
          editavel: true,
          colunas: COLUNAS,
          registos: [{ ...OPORTUNIDADE, quadro_coluna: 1, versao: 7, quadro_editavel: true }],
        }),
      'PATCH /api/oportunidades/4/': () => json({ estado: ['Transição não permitida.'] }, 400),
    })
    desenhar('/oportunidades?modo=quadro&categoria=aberta')
    const coluna = await screen.findByRole('listitem', { name: 'Contacto' })
    expect(within(coluna).getByText('Proprietária Ensaio')).toBeInTheDocument()
    expect(
      pedidos.find((p) => p.url.pathname === '/api/oportunidades/quadro/')!.url.searchParams.get('categoria'),
    ).toBe('aberta')
    fireEvent.change(screen.getByLabelText('Mover «Proprietária Ensaio» para'), { target: { value: '2' } })
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PATCH')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'PATCH')!.corpo).toEqual({ estado: 2, versao: 7 })
    // A validação do servidor aparece (o quadro não a contorna).
    expect(await screen.findByText('Transição não permitida.')).toBeInTheDocument()
  })

  it('Quadro só de leitura não deixa mover', async () => {
    simularApi({
      '/api/auth/eu/': () =>
        json({ ...UTILIZADOR, permissoes: { ...UTILIZADOR.permissoes, transacoes: todas('todos') } }),
      '/api/transacoes/opcoes/': () => json({ estados: COLUNAS, pode_criar: false }),
      '/api/transacoes/quadro/': () =>
        json({
          total: 1, limite: 300, campo: 'estado', editavel: false, colunas: COLUNAS,
          registos: [{ id: 9, referencia: 'TRA-000009', entidade_nome: 'Comprador Ensaio', imovel_descricao_completa: 'T2',
                       quadro_coluna: 1, versao: 1, quadro_editavel: false }],
        }), // prettier-ignore
    })
    desenhar('/transacoes?modo=quadro')
    expect(await screen.findByText('Comprador Ensaio')).toBeInTheDocument()
    expect(screen.queryByLabelText(/Mover/)).not.toBeInTheDocument()
    expect(screen.getByText(/use «Mudar estado»/)).toBeInTheDocument()
  })
})
