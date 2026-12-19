import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const todas = (a: string) =>
  Object.fromEntries(['consultar', 'criar', 'editar', 'eliminar'].map((o) => [o, a])) as Record<string, string>

const UTIL = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, visitas: todas('atribuidos'), imoveis: todas('atribuidos') },
}

const OPCOES = {
  estados: [
    { id: 1, nome: 'Agendada', categoria: 'agendada' },
    { id: 3, nome: 'Realizada', categoria: 'realizada' },
  ],
  avaliacoes: [
    { id: 10, nome: 'Mau' },
    { id: 11, nome: 'Muito bom' },
  ],
  sim_nao: [{ id: 20, nome: 'Sim' }],
  criterios: [
    { campo: 'av_localizacao', nome: 'Localização / zona' },
    { campo: 'av_preco', nome: 'Preço' },
  ],
  tipos_interacao: [],
  origens: [
    { id: 30, nome: 'Equipa', categoria: 'equipa' },
    { id: 31, nome: 'Rede', categoria: 'rede' },
    { id: 32, nome: 'Externo', categoria: 'externa' },
  ],
  pode_criar: true,
}

afterEach(() => vi.restoreAllMocks())

describe('Visitas', () => {
  it('imóvel não registado e agentes vão no pedido; «Compraria» fica no fim da avaliação', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/visitas/opcoes/': () => json(OPCOES),
      'GET /api/agentes/': () =>
        json({ count: 1, results: [{ id: 4, nome: 'Rita Externa', agencia_nome: 'Outra Agência', tipo_nome: null }] }),
      'POST /api/visitas/': () => json({ campos: {} }, 400),
    })
    desenhar('/visitas/nova')
    fireEvent.change(await screen.findByLabelText('O imóvel está registado no CRM?'), { target: { value: 'nao' } })
    fireEvent.change(screen.getByLabelText('Descrição do imóvel'), { target: { value: 'Moradia T4' } })
    fireEvent.change(screen.getByLabelText('Localização (breve)'), { target: { value: 'Matosinhos' } })
    // D-77: primeiro diz-se se o imóvel é da Rede ou Externo; só depois se procura o agente (dessa categoria).
    expect(screen.getByLabelText('Responsável pelo imóvel')).toHaveValue('Indique primeiro se é da Rede ou Externo.')
    const origem = screen.getByLabelText('Angariação')
    expect([...origem.querySelectorAll('option')].map((x) => x.textContent)).toEqual([
      '— escolher —',
      'Rede',
      'Externo',
    ])
    fireEvent.change(origem, { target: { value: '32' } })
    fireEvent.change(screen.getByRole('combobox', { name: 'Responsável pelo imóvel' }), {
      target: { value: 'rita' },
    })
    fireEvent.mouseDown(await screen.findByRole('option', { name: /Rita Externa/ }))
    const pesquisa = pedidos.find((p) => p.url.pathname === '/api/agentes/')!
    expect(pesquisa.url.searchParams.get('categoria_tipo')).toBe('externa')
    fireEvent.change(screen.getByLabelText(/Data da visita/), { target: { value: '2026-12-01' } })
    fireEvent.click(screen.getByRole('button', { name: /Avaliação do cliente/ }))
    const rotulos = [...document.querySelectorAll('label')].map((l) => l.textContent)
    expect(rotulos.indexOf('Compraria este imóvel?')).toBeGreaterThan(rotulos.indexOf('O que menos gostou?'))
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({
      imovel: null,
      imovel_descricao_livre: 'Moradia T4',
      imovel_localizacao: 'Matosinhos',
      imovel_origem: 32,
      cliente_origem: null,
      agente_imovel: 4,
      agente_comprador: null,
    })
  })

  it('cliente da Rede: só o nome, em texto, e o agente da Rede (D-77)', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/visitas/opcoes/': () => json(OPCOES),
      'GET /api/agentes/': () =>
        json({ count: 1, results: [{ id: 7, nome: 'Rui da Rede', tipo_nome: 'Agente da rede' }] }),
      'POST /api/visitas/': () => json({ campos: {} }, 400),
    })
    desenhar('/visitas/nova')
    const origem = await screen.findByLabelText('O cliente é')
    expect(screen.getByRole('combobox', { name: 'Cliente' })).toBeInTheDocument() // da Equipa: pesquisa nas Entidades
    fireEvent.change(origem, { target: { value: '31' } })
    fireEvent.change(screen.getByLabelText('Cliente'), { target: { value: 'Sr. Silva' } })
    fireEvent.change(screen.getByRole('combobox', { name: 'Responsável pelo cliente' }), { target: { value: 'rui' } })
    fireEvent.mouseDown(await screen.findByRole('option', { name: /Rui da Rede/ }))
    expect(pedidos.find((p) => p.url.pathname === '/api/agentes/')!.url.searchParams.get('categoria_tipo')).toBe('rede')
    fireEvent.change(screen.getByLabelText(/Data da visita/), { target: { value: '2026-12-01' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({
      entidade: null,
      cliente_origem: 31,
      cliente_nome: 'Sr. Silva',
      agente_comprador: 7,
    })
  })

  it('formulário envia data, horas e a avaliação da ficha de visita', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/visitas/opcoes/': () => json(OPCOES),
      'GET /api/imoveis/5/': () =>
        json({
          id: 5,
          referencia: 'IMO-000005',
          localidade: 'Maia',
          nomes: {},
          responsavel_imovel_nome: 'Consultor Ensaio',
        }),
      'POST /api/visitas/': () => json({ campos: {} }, 400),
    })
    desenhar('/visitas/nova?imovel=5')
    // D-46: o responsável pelo imóvel vem da ficha do imóvel (não se escolhe).
    await waitFor(() => expect(screen.getByLabelText('Responsável pelo imóvel')).toHaveValue('Consultor Ensaio'))
    expect(screen.getByLabelText('Responsável pelo imóvel')).toBeDisabled()
    fireEvent.change(await screen.findByLabelText(/Data da visita/), { target: { value: '2026-12-01' } })
    fireEvent.change(screen.getByLabelText('Hora de entrada'), { target: { value: '10:00' } })
    fireEvent.click(screen.getByRole('button', { name: /Avaliação do cliente/ }))
    await waitFor(() => expect(screen.getByLabelText('Preço').querySelectorAll('option').length).toBe(3))
    fireEvent.change(screen.getByLabelText('Preço'), { target: { value: '10' } })
    fireEvent.change(screen.getByLabelText('Compraria este imóvel?'), { target: { value: '20' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'POST')).toBe(true))
    expect(pedidos.find((p) => p.metodo === 'POST')!.corpo).toMatchObject({
      imovel: 5,
      data: '2026-12-01',
      hora_entrada: '10:00',
      av_preco: 10,
      av_localizacao: null,
      compraria: 20,
    })
  })

  it('lista mostra as próximas visitas a partir de hoje', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/visitas/opcoes/': () => json(OPCOES),
      'GET /api/visitas/': () =>
        json({
          count: 1,
          results: [
            {
              id: 1,
              referencia: 'VIS-000001',
              data: '2026-12-01',
              hora_entrada: '10:00:00',
              hora_saida: null,
              entidade: 7,
              entidade_nome: 'Bruno Ensaio',
              imovel: 5,
              imovel_descricao: 'IMO-000005 · T3 · Maia',
              estado_nome: 'Agendada',
              estado_categoria: 'agendada',
              responsavel_nome: 'Consultor Demo',
            },
          ],
        }),
    })
    desenhar('/visitas')
    expect(await screen.findByText('Bruno Ensaio')).toBeInTheDocument()
    expect(screen.getByText('10:00')).toBeInTheDocument()
    const lista = pedidos.find((p) => p.url.pathname === '/api/visitas/' && p.metodo === 'GET')!
    expect(lista.url.searchParams.get('ordem')).toBe('proximas')
    expect(lista.url.searchParams.get('desde')).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  })

  it('os interesses estão no menu como «Seguimento Compradores» (D-45)', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/interesses/': () => json({ count: 0, results: [] }),
    })
    desenhar('/visitas/interesses')
    const ligacao = await screen.findByRole('link', { name: 'Seguimento Compradores' })
    expect(ligacao).toHaveAttribute('href', '/visitas/interesses')
    expect(ligacao).toHaveClass('active')
    expect(screen.getByRole('link', { name: 'Visitas' })).not.toHaveClass('active')
    expect(screen.getByRole('heading', { level: 1, name: 'Seguimento Compradores' })).toBeInTheDocument()
  })

  it('visita com proposta mostra «Abrir proposta» em vez de «Gerar Proposta» (incidente 14)', async () => {
    const util = { ...UTIL, permissoes: { ...UTIL.permissoes, propostas: todas('atribuidos') } }
    const visita = (proposta: { id: number; referencia: string } | null) => ({
      id: 4,
      referencia: 'VIS-000004',
      imovel: 5,
      imovel_descricao: 'IMO-000005 · T3 · Maia',
      imovel_descricao_livre: '',
      imovel_localizacao: '',
      entidade: 7,
      entidade_nome: 'Bruno Ensaio',
      data: '2026-12-17',
      hora_entrada: '09:00:00',
      hora_saida: null,
      estado: 3,
      estado_nome: 'Realizada',
      estado_categoria: 'realizada',
      acompanhantes: [],
      acompanhantes_detalhe: [],
      nomes: {},
      responsavel: 1,
      responsavel_nome: 'Consultor Demo',
      observacoes: '',
      versao: 1,
      acoes: { editar: true, eliminar: false },
      proposta,
    })
    let comProposta = true
    simularApi({
      '/api/auth/eu/': () => json(util),
      '/api/visitas/opcoes/': () => json(OPCOES),
      'GET /api/visitas/4/': () => json(visita(comProposta ? { id: 2, referencia: 'PRP-000002' } : null)),
    })
    const { unmount } = desenhar('/visitas/4')
    const ligacao = await screen.findByRole('link', { name: 'Abrir proposta PRP-000002' })
    expect(ligacao).toHaveAttribute('href', '/propostas/2')
    expect(screen.queryByRole('link', { name: 'Gerar Proposta' })).not.toBeInTheDocument()
    unmount()
    comProposta = false
    desenhar('/visitas/4')
    expect(await screen.findByRole('link', { name: 'Gerar Proposta' })).toHaveAttribute(
      'href',
      '/propostas/nova?visita=4',
    )
  })

  it('avisa quando o imóvel tem proposta aceite antes da data da visita; «Mantém interesse» só se realizada (D-89)', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTIL),
      '/api/visitas/opcoes/': () => json(OPCOES),
      'GET /api/imoveis/5/': () =>
        json({ id: 5, referencia: 'IMO-000005', localidade: 'Maia', nomes: {}, responsavel_imovel_nome: 'Consultor' }),
      'GET /api/visitas/proposta-aceite/': () => json({ referencia: 'PRP-000004', data_aceitacao: '2026-12-10' }),
    })
    desenhar('/visitas/nova?imovel=5')
    const data = await screen.findByLabelText(/Data da visita/)
    fireEvent.change(data, { target: { value: '2026-12-10' } })
    expect(screen.queryByText(/proposta PRP-000004 aceite/)).not.toBeInTheDocument()
    fireEvent.change(data, { target: { value: '2026-12-11' } })
    expect(await screen.findByText(/proposta PRP-000004 aceite desde 10\/12\/2026/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Avaliação do cliente/ }))
    expect(screen.queryByLabelText('Mantém interesse no imóvel?')).not.toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Estado'), { target: { value: '3' } })
    expect(await screen.findByLabelText('Mantém interesse no imóvel?')).toBeInTheDocument()
  })
})
