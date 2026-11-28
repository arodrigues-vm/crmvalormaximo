import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const todas = { consultar: 'atribuidos', criar: 'atribuidos', editar: 'atribuidos', exportar: 'atribuidos' }
const UTIL = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, relatorios: todas, imoveis: todas, entidades: todas },
}

const CATALOGO = [
  {
    ecra: 'imoveis',
    nome: 'Imóveis',
    pode_exportar: true,
    colunas: [
      { chave: 'referencia', nome: 'Referência', tipo: 'texto', lista: null, ordenavel: true, periodo: false },
      { chave: 'preco', nome: 'Preço', tipo: 'moeda', lista: null, ordenavel: true, periodo: false },
      { chave: 'tipo', nome: 'Tipo de imóvel', tipo: 'texto', lista: 'tipos_imovel', ordenavel: true, periodo: false },
      { chave: 'criado_em', nome: 'Criado em', tipo: 'momento', lista: null, ordenavel: true, periodo: true },
    ],
    omissao: ['referencia', 'preco'],
    opcoes: { tipo: [{ id: 5, nome: 'Moradia' }] },
    tem_responsavel: false,
  },
]

afterEach(() => vi.restoreAllMocks())

describe('Relatórios (D-58)', () => {
  it('pré-visualiza com totais, muda colunas e filtros, exporta e guarda', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/relatorios/catalogo/': () => json(CATALOGO),
      'GET /api/relatorios/modelos/': () => json([]),
      'POST /api/relatorios/modelos/': () =>
        json({ id: 9, nome: 'Moradias', ecra: 'imoveis', colunas: [], filtros: {}, ordem: [], meu: true }, 201),
      '/api/relatorios/gerar/': () =>
        json({
          colunas: CATALOGO[0].colunas.slice(0, 2),
          linhas: [['IMO-000001', '250000.00']],
          total: 1,
          totais: [null, '250000.00'],
        }),
      '/api/relatorios/exportar/': () =>
        new Response('xlsx', { headers: { 'content-disposition': 'attachment; filename="r.xlsx"' } }),
    })
    URL.createObjectURL = vi.fn(() => 'blob:x')
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    URL.revokeObjectURL = vi.fn()
    desenhar('/relatorios')
    expect(await screen.findByText('IMO-000001')).toBeInTheDocument()
    expect(screen.getByTestId('total-relatorio')).toHaveTextContent('1 registo')
    expect(screen.getByText('Total')).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Acrescentar coluna'), { target: { value: 'tipo' } })
    fireEvent.change(screen.getByLabelText('Período pela data de'), { target: { value: 'criado_em' } })
    fireEvent.change(screen.getByLabelText('De'), { target: { value: '2026-01-01' } })
    fireEvent.change(screen.getByLabelText('Ordenar por'), { target: { value: 'preco:desc' } })
    await waitFor(() => {
      const ultimo = pedidos.filter((p) => p.url.pathname === '/api/relatorios/gerar/').at(-1)!
      expect(ultimo.corpo).toEqual({
        ecra: 'imoveis',
        colunas: ['referencia', 'preco', 'tipo'],
        filtros: { periodo: { campo: 'criado_em', de: '2026-01-01', ate: '' } },
        ordem: [{ coluna: 'preco', desc: true }],
      })
    })

    fireEvent.click(screen.getByRole('button', { name: 'Exportar Excel' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.url.pathname === '/api/relatorios/exportar/')
      expect(p?.corpo).toMatchObject({ formato: 'xlsx', ecra: 'imoveis' })
    })

    fireEvent.click(screen.getByRole('button', { name: 'Guardar como novo relatório' }))
    const dialogo = await screen.findByRole('dialog')
    fireEvent.change(within(dialogo).getByLabelText('Nome'), { target: { value: 'Moradias' } })
    fireEvent.change(within(dialogo).getByLabelText('Quem o pode usar'), { target: { value: 'sim' } })
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Guardar' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'POST' && x.url.pathname === '/api/relatorios/modelos/')
      expect(p?.corpo).toMatchObject({ nome: 'Moradias', todos: true, colunas: ['referencia', 'preco', 'tipo'] })
    })
  })

  it('Exportar numa lista envia os filtros atuais sem a página', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/imoveis/': () => json({ count: 0, results: [] }),
      '/api/imoveis/opcoes/': () => json({}),
      '/api/imoveis/exportar/': () =>
        new Response('csv', { headers: { 'content-disposition': 'attachment; filename="i.csv"' } }),
    })
    URL.createObjectURL = vi.fn(() => 'blob:x')
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    URL.revokeObjectURL = vi.fn()
    desenhar('/imoveis?pesquisa=Maia&page=2')
    fireEvent.click(await screen.findByText('Exportar'))
    fireEvent.click(screen.getByRole('menuitem', { name: 'CSV' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.url.pathname === '/api/imoveis/exportar/')!
      expect(p.url.searchParams.get('pesquisa')).toBe('Maia')
      expect(p.url.searchParams.get('formato')).toBe('csv')
      expect(p.url.searchParams.has('page')).toBe(false)
    })
  })
})
