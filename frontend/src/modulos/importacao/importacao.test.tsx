import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

afterEach(() => vi.restoreAllMocks())

const U = {
  ...UTILIZADOR_CONSULTOR,
  perfil: 'administrador',
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    importacao: { consultar: 'todos', criar: 'todos' },
  },
}

const LOTE = {
  id: 1,
  referencia: 'IMP-000001',
  destino: 'entidades',
  destino_nome: 'Entidades',
  nome_ficheiro: 'contactos.csv',
  folhas: [],
  folha: '',
  origem_descricao: 'Outlook',
  cabecalhos: ['Nome', 'Email'],
  mapeamento: { '0': 'nome', '1': 'email' },
  fixos: {},
  filtros: {},
  estado: 'em_revisao',
  estado_nome: 'Em revisão (prévia)',
  total_linhas: 2,
  resumo: { valida: 1, duplicado: 1 },
  dados_limpos_em: null,
  responsavel_nome: 'Admin',
  criado_em: '2026-12-01T10:00:00Z',
  amostra: [['Ana', 'ana@exemplo.pt']],
  campos: [
    { campo: 'nome', nome: 'Nome', tipo: 'texto', obrigatorio: true },
    { campo: 'email', nome: 'Email', tipo: 'texto' },
  ],
  progresso: {
    total: 2,
    validadas: 2,
    executadas: 0,
    resumo: { valida: 1, duplicado: 1 },
    estado: 'em_revisao',
    por_decidir: 1,
  },
}

const LINHAS = [
  {
    id: 1,
    numero: 2,
    dados: ['Ana', 'ana@exemplo.pt'],
    chave_externa: '',
    estado: 'valida',
    estado_nome: 'Válida',
    erros: [],
    avisos: [],
    duplicados: [],
    decisao: '',
    existente_id: null,
    registo_id: null,
    registo_referencia: '',
  },
  {
    id: 2,
    numero: 3,
    dados: ['Rui', 'rui@exemplo.pt'],
    chave_externa: '',
    estado: 'duplicado',
    estado_nome: 'Possível duplicado',
    erros: [],
    avisos: [],
    duplicados: [{ id: 9, referencia: 'ENT-000009', nome: 'Rui Antigo', motivos: ['email'] }],
    decisao: '',
    existente_id: null,
    registo_id: null,
    registo_referencia: '',
  },
]

describe('Importação (F5-01)', () => {
  it('não deixa importar com duplicados por decidir e envia a decisão escolhida', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/importacao/lotes/1/': () => json(LOTE),
      '/api/importacao/lotes/1/linhas/': () => json({ count: 2, pagina: 1, results: LINHAS }),
      'POST /api/importacao/lotes/1/decidir/': () => json({}),
    })
    desenhar('/importacao/1')
    expect(await screen.findByText(/possível\(eis\) duplicado\(s\) por decidir/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Importar' })).toBeDisabled()
    const sel = await screen.findByLabelText('Decisão da linha 3')
    expect(within(sel).getByRole('option', { name: 'Completar ENT-000009 (só campos vazios)' })).toBeInTheDocument()
    fireEvent.change(sel, { target: { value: 'completar:9' } })
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'POST' && x.url.pathname.endsWith('/decidir/'))
      expect(p?.corpo).toEqual({ linha: 3, decisao: 'completar', existente_id: 9 })
    })
  })

  it('pede confirmação e importa bloco a bloco até concluir', async () => {
    let n = 0
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/importacao/lotes/1/': () =>
        json({
          ...LOTE,
          resumo: { valida: 2 },
          progresso: { ...LOTE.progresso, resumo: { valida: 2 }, por_decidir: 0 },
        }),
      '/api/importacao/lotes/1/linhas/': () => json({ count: 1, pagina: 1, results: [LINHAS[0]] }),
      'POST /api/importacao/lotes/1/executar/': () => {
        n += 1
        return json({
          ...LOTE.progresso,
          executadas: n,
          estado: n < 2 ? 'a_executar' : 'concluido',
          resumo: { criada: 2 },
        })
      },
    })
    desenhar('/importacao/1')
    fireEvent.click(await screen.findByRole('button', { name: 'Importar' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Sim, importar' }))
    await waitFor(() => expect(n).toBe(2))
    const execs = pedidos.filter((x) => x.url.pathname.endsWith('/executar/'))
    expect(execs[0].corpo).toEqual({ confirmar: true })
    expect(execs[1].corpo).toEqual({})
  })
})
