import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const todas = (a: string) =>
  Object.fromEntries(['consultar', 'criar', 'editar', 'eliminar'].map((o) => [o, a])) as Record<string, string>

const UTILIZADOR = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, glossario: todas('todos'), documentos: todas('atribuidos') },
}

const TERMO = {
  id: 3,
  referencia: 'GLO-000003',
  termo: 'CPCV',
  categoria: 7,
  categoria_nome: 'Geral',
  descricao: 'Contrato-promessa de compra e venda.',
  observacoes: '',
  responsavel: 1,
  criado_em: '2026-12-01T10:00:00Z',
  atualizado_em: '2026-12-01T10:00:00Z',
  versao: 1,
  acoes: { editar: true, eliminar: false },
}

const DOCUMENTO = {
  id: 9,
  titulo: 'Fotografias da sala',
  url: 'https://exemplo.pt/fotos',
  tipo: 1,
  tipo_nome: 'Fotografias',
  tipo_documento: null,
  tipo_documento_nome: null,
  ecra: 'imoveis',
  ecra_nome: 'Imóveis',
  registo_id: 4,
  registo_titulo: 'IMO-000004 · Lisboa',
  criado_em: '2026-12-01T10:00:00Z',
  criado_por_nome: 'Consultor Demo',
  pode_editar: true,
}

afterEach(() => vi.restoreAllMocks())

describe('Glossário', () => {
  it('lista os termos e filtra por categoria', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/glossario/opcoes/': () => json({ categorias: [{ id: 7, nome: 'Geral' }], pode_criar: true }),
      '/api/glossario/': () => json({ count: 1, results: [TERMO] }),
    })
    desenhar('/glossario')
    expect(await screen.findByRole('link', { name: 'CPCV' })).toHaveAttribute('href', '/glossario/3')
    expect(screen.getByText('Contrato-promessa de compra e venda.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: '+ Novo termo' })).toBeInTheDocument()
    await screen.findByRole('option', { name: 'Geral' })
    fireEvent.change(screen.getByLabelText('Categoria'), { target: { value: '7' } })
    await waitFor(() => expect(pedidos.some((p) => p.url.searchParams.get('categoria') === '7')).toBe(true))
  })

  it('novo termo envia o termo, a categoria e a descrição', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/glossario/opcoes/': () => json({ categorias: [{ id: 7, nome: 'Geral' }], pode_criar: true }),
      'POST /api/glossario/': () => json({ termo: ['Este termo já existe no glossário.'] }, 400),
    })
    desenhar('/glossario/novo')
    fireEvent.change(await screen.findByLabelText(/^Termo/), { target: { value: 'IMT' } })
    await screen.findByRole('option', { name: 'Geral' })
    fireEvent.change(screen.getByLabelText(/^Categoria/), { target: { value: '7' } })
    fireEvent.change(screen.getByLabelText(/^Descrição/), { target: { value: 'Imposto municipal' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    expect(await screen.findByText('Este termo já existe no glossário.')).toBeInTheDocument()
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({
      termo: 'IMT',
      categoria: 7,
      descricao: 'Imposto municipal',
    })
  })
})

describe('Documentos', () => {
  it('mostra as ligações com a ficha de origem e permite corrigir', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR),
      '/api/documentos/opcoes/': () =>
        json({
          tipos: [{ id: 1, nome: 'Fotografias' }],
          tipos_documento: [],
          ecras: [{ id: 'imoveis', nome: 'Imóveis' }],
        }),
      '/api/documentos/': () => json({ count: 1, results: [DOCUMENTO] }),
      'PATCH /api/documentos/9/': () => json({ ...DOCUMENTO, titulo: 'Fotos da sala' }),
    })
    desenhar('/documentos')
    expect(await screen.findByRole('link', { name: 'Fotografias da sala ↗' })).toHaveAttribute(
      'href',
      'https://exemplo.pt/fotos',
    )
    expect(screen.getByRole('link', { name: 'IMO-000004 · Lisboa' })).toHaveAttribute('href', '/imoveis/4')
    fireEvent.click(screen.getByRole('button', { name: 'Corrigir Fotografias da sala' }))
    fireEvent.change(await screen.findByLabelText(/^Título/), { target: { value: 'Fotos da sala' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PATCH')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'PATCH')!.corpo).toMatchObject({ titulo: 'Fotos da sala', tipo: 1 })
  })
})
