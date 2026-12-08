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

const campo = (ecra: string, extra: Record<string, unknown>) => ({
  ...base,
  ecra,
  opcoes: [],
  modulo_relacao: '',
  nos_filtros: true,
  na_lista: true,
  ...extra,
})
const comModulos = (...mods: string[]) => ({
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, ...Object.fromEntries(mods.map((m) => [m, todas('atribuidos')])) },
})

describe('Campos acrescentados noutros módulos (D-69)', () => {
  it('Agentes: coluna na tabela e filtro enviado ao servidor', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(comModulos('agentes')),
      '/api/agentes/opcoes/': () => json({ tipos: [], status: [], pode_criar: false }),
      '/api/campos-personalizados/': () =>
        json({
          campos: [campo('agentes', { id: 7, chave: 'cp_zona', nome: 'Zona', tipo: 'texto' })],
          tipos: [],
          modulos: [],
        }),
      '/api/agentes/': () =>
        json({
          count: 1,
          results: [{ id: 3, nome: 'Agente Ensaio', tipo_nome: 'Externo', campos_lista: { cp_zona: 'Cascais' } }],
        }),
    })
    desenhar('/agentes')
    const tabela = await screen.findByRole('table')
    expect(await within(tabela).findByRole('columnheader', { name: 'Zona' })).toBeInTheDocument()
    expect(within(tabela).getByText('Cascais')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Zona'), { target: { value: 'casc' } })
    await waitFor(
      () => {
        const ultimo = pedidos.filter((p) => p.url.pathname === '/api/agentes/').at(-1)!
        expect(ultimo.url.searchParams.get('cp_zona')).toBe('casc')
      },
      { timeout: 2000 },
    )
  })

  it('Guiões: valores nos cartões e filtro', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(comModulos('apoio-angariacao')),
      '/api/angariacao/opcoes/': () => json({ categorias: [], pode_criar: false, pode_editar: false }),
      '/api/campos-personalizados/': () =>
        json({
          campos: [campo('guioes', { id: 8, chave: 'cp_nivel', nome: 'Nível', tipo: 'sim_nao' })],
          tipos: [],
          modulos: [],
        }),
      '/api/angariacao/guioes/': () =>
        json([
          { id: 1, titulo: 'Primeiro contacto', categoria_nome: 'Frio', quando_usar: '', ativo: true,
            origem_categoria: null, campos_lista: { cp_nivel: 'Sim' } }, // prettier-ignore
        ]),
    })
    desenhar('/angariacao/guioes')
    expect(await screen.findByText('Primeiro contacto')).toBeInTheDocument()
    expect(await screen.findByText('Nível:')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Nível'), { target: { value: 'sim' } })
    await waitFor(() => {
      const ultimo = pedidos.filter((p) => p.url.pathname === '/api/angariacao/guioes/').at(-1)!
      expect(ultimo.url.searchParams.get('cp_nivel')).toBe('sim')
    })
  })

  it('Agenda: valores nos compromissos; o filtro segue para os acontecimentos e avisa', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(comModulos('agenda')),
      '/api/agenda/compromissos/opcoes/': () =>
        json({ tipos: [], estados: [], tipos_interacao: [], pessoas: [], pode_criar: false }),
      '/api/agenda/compromissos/avisos/': () => json([]),
      '/api/notificacoes/': () => json({ count: 0, results: [] }),
      '/api/campos-personalizados/': () =>
        json({
          campos: [
            campo('agenda', { id: 9, chave: 'cp_sala', nome: 'Sala', tipo: 'lista',
              opcoes: [{ id: 51, nome: 'Sala 1', ativo: true }] }), // prettier-ignore
          ],
          tipos: [],
          modulos: [],
        }),
      '/api/agenda/compromissos/eventos/': () =>
        json([
          { chave: 'compromisso-5', origem: 'compromisso', titulo: 'Reunião de equipa', data: '2026-12-07',
            inicio: '2026-12-07T10:00:00+00:00', fim: null, dia_inteiro: false, estado_nome: 'Agendado',
            estado_categoria: 'agendado', caminho: '/agenda/compromissos/5', responsavel: 1,
            responsavel_nome: 'Consultor Demo', detalhe: '', campos_lista: { cp_sala: 'Sala 1' } }, // prettier-ignore
        ]),
    })
    desenhar('/agenda?vista=dia&data=2026-12-07')
    expect(await screen.findByText('Reunião de equipa')).toBeInTheDocument()
    expect(await screen.findByText('Sala:')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Sala'), { target: { value: '51' } })
    await waitFor(() => {
      const ultimo = pedidos.filter((p) => p.url.pathname === '/api/agenda/compromissos/eventos/').at(-1)!
      expect(ultimo.url.searchParams.get('cp_sala')).toBe('51')
    })
    expect(screen.getByText(/mostra só os compromissos/)).toBeInTheDocument()
  })
})

describe('Nomes alterados nas listas e no histórico (D-76)', () => {
  it('os títulos das colunas usam o nome escolhido pelo Administrador', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/oportunidades/opcoes/': () => json({ estados: [], pode_criar: false }),
      '/api/campos-personalizados/': () => json({ campos: [], tipos: [], modulos: [] }),
      '/api/disposicoes/oportunidades/': () =>
        json({ modulo: 'oportunidades', blocos: null, rotulos: { preco_pretendido: 'Preço pedido' } }),
      '/api/oportunidades/': () => json({ count: 1, results: [OPORTUNIDADE] }),
    })
    desenhar('/oportunidades')
    const tabela = await screen.findByRole('table')
    expect(await within(tabela).findByRole('columnheader', { name: 'Preço pedido' })).toBeInTheDocument()
    expect(within(tabela).queryByRole('columnheader', { name: 'Valor pretendido' })).not.toBeInTheDocument()
    expect(within(tabela).getByRole('columnheader', { name: 'Proprietário' })).toBeInTheDocument()
  })

  it('o histórico mostra o nome alterado que vem do servidor', async () => {
    const { render } = await import('@testing-library/react')
    const { QueryClient, QueryClientProvider } = await import('@tanstack/react-query')
    const { HistoricoRegisto } = await import('./Ficha')
    const qc = new QueryClient()
    render(
      <QueryClientProvider client={qc}>
        <HistoricoRegisto
          chave={['h']}
          nomesCampos={{ localidade: 'Localidade' }}
          obter={async () => [
            {
              momento: '2026-12-08T10:00:00Z',
              tipo: 'alteração',
              utilizador: 'Ana',
              alteracoes: [
                { campo: 'localidade', nome: 'Terra', antes: 'Ensaio', depois: 'Outra' },
                { campo: 'rua', antes: null, depois: 'Rua 1' },
              ],
            },
          ]}
        />
      </QueryClientProvider>,
    )
    expect(await screen.findByText(/^Terra:/)).toBeInTheDocument()
    expect(screen.getByText(/^rua:/)).toBeInTheDocument()
  })
})
