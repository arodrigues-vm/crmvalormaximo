import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { aplicarMenu, type EstruturaMenu } from '../../app/menu'
import { GRUPOS } from '../../app/modulos'
import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const ADMIN = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    configuracoes: Object.fromEntries(['consultar', 'editar', 'administrar'].map((o) => [o, 'todos'])),
  },
}

afterEach(() => vi.restoreAllMocks())

describe('aplicarMenu', () => {
  it('sem configuração devolve o menu de origem', () => {
    expect(aplicarMenu(null)).toBe(GRUPOS)
  })

  it('aplica grupos, ordem, nomes e escondidos; os módulos não referidos voltam ao grupo de origem', () => {
    const r = aplicarMenu({
      grupos: [{ nome: 'Diário', modulos: ['tarefas', 'dashboard', 'inexistente'] }],
      ocultos: ['agenda', 'configuracoes'],
      nomes: { tarefas: 'As minhas tarefas' },
    })
    expect(r[0].nome).toBe('Diário')
    expect(r[0].modulos.map((m) => m.chave)).toEqual(['tarefas', 'dashboard'])
    expect(r[0].modulos[0].nome).toBe('As minhas tarefas')
    const todas = r.flatMap((g) => g.modulos.map((m) => m.chave))
    expect(todas).not.toContain('agenda')
    expect(todas).toContain('configuracoes') // nunca se esconde
    expect(todas).toContain('entidades') // não referido → grupo de origem
    expect(new Set(todas).size).toBe(todas.length)
  })
})

describe('Menu lateral configurável', () => {
  it('o menu da aplicação segue a configuração gravada', async () => {
    simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/menu-lateral/': () =>
        json({
          estrutura: {
            grupos: [{ nome: 'Diário', modulos: ['entidades', 'manual'] }],
            ocultos: ['agenda'],
            nomes: { entidades: 'Clientes' },
          },
        }),
    })
    desenhar('/configuracoes/listas')
    const nav = await screen.findByRole('complementary', { name: 'Navegação principal' })
    expect(await within(nav).findByText('Diário')).toBeInTheDocument()
    expect(within(nav).getByRole('link', { name: 'Clientes' })).toHaveAttribute('href', '/entidades')
    expect(within(nav).getByRole('link', { name: 'Manual' })).toHaveAttribute('href', '/ajuda')
    expect(within(nav).queryByRole('link', { name: 'Agenda' })).toBeNull()
  })

  it('o Administrador muda nomes, grupos e esconde um módulo; grava e pode repor', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/menu-lateral/': () => json({ estrutura: null }),
      'PUT /api/menu-lateral/': (_u, init) => json({ estrutura: JSON.parse(String(init?.body)).estrutura }),
      'DELETE /api/menu-lateral/': () => json({ estrutura: null }),
    })
    desenhar('/configuracoes/menu')
    const primeiro = await screen.findByLabelText('Nome do grupo 1')
    fireEvent.change(primeiro, { target: { value: 'Início' } })
    fireEvent.change(screen.getByLabelText('Nome no menu de Tarefas'), { target: { value: 'A minha lista' } })
    const linhaPos = screen.getByLabelText('Nome no menu de Pós-Venda').closest('li')!
    fireEvent.click(within(linhaPos).getByRole('checkbox', { name: /Esconder/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Novo grupo' }))
    const ultimo = screen.getAllByLabelText(/^Nome do grupo \d+$/).length
    fireEvent.change(screen.getByLabelText('Grupo de Agenda'), { target: { value: String(ultimo - 1) } })
    fireEvent.click(screen.getByRole('button', { name: 'Gravar' }))
    await waitFor(() => expect(pedidos.some((p) => p.metodo === 'PUT')).toBe(true))
    const enviado = (pedidos.find((p) => p.metodo === 'PUT')!.corpo as { estrutura: EstruturaMenu }).estrutura
    expect(enviado.grupos[0].nome).toBe('Início')
    expect(enviado.nomes).toEqual({ tarefas: 'A minha lista' })
    expect(enviado.ocultos).toEqual(['pos-venda'])
    expect(enviado.grupos.at(-1)).toEqual({ nome: 'Novo grupo', modulos: ['agenda'] })
    expect(await screen.findByText('Menu gravado.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Repor de origem' }))
    expect(await screen.findByText('Menu reposto como de origem.')).toBeInTheDocument()
  })

  it('as Configurações não têm a opção de esconder', async () => {
    simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      'GET /api/menu-lateral/': () => json({ estrutura: null }),
    })
    desenhar('/configuracoes/menu')
    const campo = await screen.findByLabelText('Nome no menu de Configurações')
    expect(within(campo.closest('li')!).queryByRole('checkbox')).toBeNull()
  })
})
