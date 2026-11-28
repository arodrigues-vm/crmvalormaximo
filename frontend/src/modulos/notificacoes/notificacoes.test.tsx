import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const todas = Object.fromEntries(['consultar', 'criar', 'editar', 'administrar'].map((o) => [o, 'todos']))
const ADMIN = {
  ...UTILIZADOR_CONSULTOR,
  perfil: 'administrador',
  permissoes: { ...UTILIZADOR_CONSULTOR.permissoes, configuracoes: todas, automacoes: todas },
}

const tipo = (t: string, nome: string, obrigatorio = false) => ({
  tipo: t,
  nome,
  descricao: '',
  ativo: true,
  sino: true,
  email: true,
  push: false,
  obrigatorio,
  canais: { sino: true, email: true, push: false },
})

afterEach(() => vi.restoreAllMocks())

describe('Notificações e automações (D-59)', () => {
  it('a pessoa muda as suas preferências; as obrigatórias ficam bloqueadas', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR_CONSULTOR),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      'GET /api/notificacoes/preferencias/': () =>
        json({
          tipos: [tipo('tarefa_atrasada', 'Tarefa atrasada'), tipo('aprovacao_pendente', 'Pedido à espera', true)],
          tem_email: true,
          aparelhos: [],
        }),
      'PUT /api/notificacoes/preferencias/': () => json({ tipos: [], tem_email: true, aparelhos: [] }),
    })
    desenhar('/conta')
    const caixa = await screen.findByRole('checkbox', { name: 'Tarefa atrasada: Email' })
    expect(screen.getByRole('checkbox', { name: 'Pedido à espera: Email' })).toBeDisabled()
    fireEvent.click(caixa)
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'PUT')
      expect(p?.corpo).toEqual({ preferencias: { tarefa_atrasada: { email: false } } })
    })
  })

  it('o Administrador liga uma automação e cria outra', async () => {
    const auto = {
      id: 1,
      nome: 'Ligar a uma lead nova',
      descricao: '',
      gatilho: 'oportunidade_criada',
      gatilho_nome: 'Oportunidade de angariação criada',
      condicoes: { listas: {} },
      acao: 'criar_tarefa',
      acao_nome: 'Criar tarefa',
      parametros: { titulo: 'Ligar à lead {nome}', destinatario: 'responsavel', prazo_dias: 1 },
      ativo: false,
      ativada_em: null,
      resumo: { feita: 0, ignorada: 0, falhou: 0 },
    }
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(ADMIN),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      'GET /api/automacoes/': () => json([auto]),
      'PATCH /api/automacoes/1/': () => json({ ...auto, ativo: true }),
      'POST /api/automacoes/': () => json({ ...auto, id: 2 }, 201),
      '/api/automacoes/opcoes/': () =>
        json({
          gatilhos: [
            {
              valor: 'cmi_a_expirar',
              nome: 'CMI perto do fim',
              modulo: 'Angariações',
              dias: 'dias antes do fim',
              pode_criar_tarefa: true,
              listas: [],
            },
          ],
          acoes: [
            { valor: 'criar_tarefa', nome: 'Criar tarefa' },
            { valor: 'notificar', nome: 'Avisar' },
          ],
          pessoas: [],
        }),
    })
    desenhar('/configuracoes/automacoes')
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Ligar Ligar a uma lead nova' }))
    await waitFor(() => expect(pedidos.find((p) => p.metodo === 'PATCH')?.corpo).toEqual({ ativo: true }))

    fireEvent.click(screen.getByRole('button', { name: 'Nova automação' }))
    const d = await screen.findByRole('dialog')
    await within(d).findByRole('option', { name: 'CMI perto do fim (Angariações)' })
    fireEvent.change(within(d).getByLabelText('Nome'), { target: { value: 'CMI a 60 dias' } })
    fireEvent.change(within(d).getByLabelText('Quando'), { target: { value: 'cmi_a_expirar' } })
    fireEvent.change(within(d).getByLabelText('Dias: dias antes do fim'), { target: { value: '60' } })
    fireEvent.change(within(d).getByLabelText('Título do aviso'), { target: { value: 'CMI {referencia}' } })
    fireEvent.click(within(d).getByRole('button', { name: 'Guardar' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'POST' && x.url.pathname === '/api/automacoes/')
      expect(p?.corpo).toMatchObject({
        nome: 'CMI a 60 dias',
        gatilho: 'cmi_a_expirar',
        acao: 'notificar',
        condicoes: { listas: {}, dias: 60 },
        parametros: { titulo: 'CMI {referencia}', destinatario: 'responsavel' },
      })
    })
  })
})
