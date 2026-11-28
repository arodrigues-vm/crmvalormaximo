import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

const perm = (editar: boolean) => ({
  ...UTILIZADOR_CONSULTOR,
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    'apoio-angariacao': { consultar: 'todos', criar: editar ? 'todos' : 'nenhum', editar: editar ? 'todos' : 'nenhum' },
  },
})

const OPCOES = (editar: boolean) => ({
  categorias: [{ id: 1, nome: 'Telefone' }],
  origens: [
    { id: 5, nome: 'Formação', categoria: 'formacao' },
    { id: 6, nome: 'Não recomendado', categoria: 'nao_recomendado' },
  ],
  fontes: [{ id: 9, nome: 'Gravação 1.1' }],
  momentos: [],
  grupos: [],
  campos_variaveis: { proprietario: 'nome do proprietário', meuNome: 'o seu nome' },
  guioes: [],
  pode_criar: editar,
  pode_editar: editar,
})

const GUIAO = {
  id: 3,
  referencia: 'GUI-000003',
  chave: 'frio',
  ativo: true,
  ordem: 0,
  versao: 2,
  tem_original: true,
  acoes: { editar: true },
  titulo: 'Primeiro contacto',
  categoria: 1,
  categoria_nome: 'Telefone',
  origem: 5,
  origem_nome: 'Formação',
  origem_categoria: 'formacao',
  fontes: [9],
  fontes_nomes: ['Gravação 1.1'],
  quando_usar: 'Primeira chamada',
  passos: [
    { tipo: 'fala', texto: 'Boa tarde, Senhor {proprietario}.' },
    { tipo: 'nota', texto: 'Sorria.' },
  ],
  texto_carta: '',
  se_recusar: '',
  pontos_chave: [],
  cuidado: '',
  alternativa_honesta: '',
}

afterEach(() => vi.restoreAllMocks())

describe('Apoio à Angariação — Fase A (D-60)', () => {
  it('mostra o guião com os campos variáveis e o histórico de versões', async () => {
    simularApi({
      '/api/auth/eu/': () => json(perm(false)),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/angariacao/opcoes/': () => json(OPCOES(false)),
      '/api/angariacao/guioes/3/': () => json({ ...GUIAO, acoes: { editar: false } }),
      '/api/angariacao/guioes/3/historico/': () =>
        json([
          {
            id: 11,
            versao: 2,
            momento: '2026-11-28T10:00:00Z',
            tipo: 'alteração',
            utilizador: 'Ana',
            campos: ['passos'],
          },
          { id: 10, versao: 1, momento: '2026-11-27T10:00:00Z', tipo: 'criação', utilizador: 'Importação', campos: [] },
        ]),
    })
    desenhar('/angariacao/guioes/3')
    expect(await screen.findByText('[nome do proprietário]')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Editar' })).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Versões/ }))
    expect(await screen.findByText(/Versão 2 · /)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Ver esta versão' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Repor original' })).not.toBeInTheDocument()
  })

  it('edita os passos no ecrã e envia a versão', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(perm(true)),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/angariacao/opcoes/': () => json(OPCOES(true)),
      'GET /api/angariacao/guioes/3/': () => json(GUIAO),
      'PATCH /api/angariacao/guioes/3/': () => json({ ...GUIAO, versao: 3 }),
      '/api/disposicoes/guioes/': () => json({ modulo: 'guioes', blocos: null, rotulos: {} }),
      '/api/campos-personalizados/': () => json({ campos: [] }),
    })
    desenhar('/angariacao/guioes/3/editar')
    const texto = await screen.findByLabelText('Texto do passo 1')
    fireEvent.change(texto, { target: { value: 'Muito boa tarde, Senhor {proprietario}.' } })
    fireEvent.click(screen.getByRole('button', { name: 'Descer passo 1' }))
    fireEvent.click(screen.getByRole('button', { name: '+ Acrescentar passo' }))
    fireEvent.change(screen.getByLabelText('Texto do passo 3'), { target: { value: 'Quando lhe dá jeito?' } })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'PATCH')
      expect(p?.corpo).toMatchObject({
        versao: 2,
        passos: [
          { tipo: 'nota', texto: 'Sorria.' },
          { tipo: 'fala', texto: 'Muito boa tarde, Senhor {proprietario}.' },
          { tipo: 'fala', texto: 'Quando lhe dá jeito?' },
        ],
      })
    })
  })

  it('treino: responde a uma pergunta e mostra a explicação', async () => {
    simularApi({
      '/api/auth/eu/': () => json(perm(false)),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/angariacao/opcoes/': () => json(OPCOES(false)),
      '/api/angariacao/perguntas/': () =>
        json([
          {
            ...GUIAO,
            id: 1,
            situacao: 'O proprietário diz que não quer imobiliárias.',
            opcoes: ['Insistir', 'Desejar sucesso e pedir para ligar em 30 dias'],
            certa: 1,
            explicacao: 'Deixa a porta aberta.',
            fonte: '1.1',
          },
        ]),
    })
    desenhar('/angariacao/treino')
    fireEvent.click(await screen.findByRole('button', { name: 'Insistir' }))
    expect(await screen.findByText(/Não é a melhor opção/)).toBeInTheDocument()
    expect(screen.getByText(/Deixa a porta aberta/)).toBeInTheDocument()
  })
})
