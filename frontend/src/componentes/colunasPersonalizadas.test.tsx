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
const base = { id: 0, ecra: 'oportunidades', tipo_nome: '', obrigatorio: false, ajuda: '', ativo: true, lista: null }
const CAMPOS = {
  campos: [
    { ...base, id: 1, chave: 'cp_origem', nome: 'Origem', tipo: 'lista', nos_filtros: true, na_lista: false,
      opcoes: [{ id: 5, nome: 'Feira', ativo: true }], modulo_relacao: '' }, // prettier-ignore
    { ...base, id: 2, chave: 'cp_obras', nome: 'Obras', tipo: 'moeda', nos_filtros: true, na_lista: true,
      opcoes: [], modulo_relacao: '' }, // prettier-ignore
    { ...base, id: 3, chave: 'cp_total', nome: 'Total com obras', tipo: 'calculado', formato: 'moeda',
      formula: '[preco_pretendido] + [cp_obras]', formula_legivel: '[Preço] + [Obras]', na_lista: true,
      opcoes: [], modulo_relacao: '' }, // prettier-ignore
  ],
  tipos: [],
  modulos: [],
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
  campos_lista: { cp_obras: '15000.00', cp_total: null },
}

afterEach(() => vi.restoreAllMocks())

describe('Campos acrescentados nas listas (D-67)', () => {
  it('mostra as colunas marcadas e envia os filtros ao servidor', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/oportunidades/opcoes/': () => json({ estados: [], pode_criar: false }),
      '/api/campos-personalizados/': () => json(CAMPOS),
      '/api/oportunidades/': () => json({ count: 1, results: [OPORTUNIDADE] }),
    })
    desenhar('/oportunidades')
    const tabela = await screen.findByRole('table')
    expect(await within(tabela).findByRole('columnheader', { name: 'Total com obras' })).toBeInTheDocument()
    expect(within(tabela).queryByRole('columnheader', { name: 'Origem' })).not.toBeInTheDocument()
    const linha = within(tabela).getAllByRole('row')[1]
    expect(within(linha).getByText(/15\s?000,00/)).toBeInTheDocument()
    // Valor desconhecido aparece como «—», nunca como zero.
    expect(within(linha).getAllByText('—').length).toBeGreaterThan(0)

    fireEvent.change(screen.getByLabelText('Origem'), { target: { value: '5' } })
    fireEvent.change(screen.getByLabelText('Obras desde (€)'), { target: { value: '1000' } })
    await waitFor(() => {
      const ultimo = pedidos.filter((p) => p.url.pathname === '/api/oportunidades/').at(-1)!
      expect(ultimo.url.searchParams.get('cp_origem')).toBe('5')
      expect(ultimo.url.searchParams.get('cp_obras__de')).toBe('1000')
    })
    // Os calculados não são filtro.
    expect(screen.queryByLabelText(/Total com obras/)).not.toBeInTheDocument()
  })
})
