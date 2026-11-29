import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'
import { preencher } from './api'

const NOMES = { proprietario: 'nome do proprietário', zona: 'zona', hora1: 'hora 1' }

describe('preencher (D-60 f)', () => {
  it('usa a forma de tratamento e assinala o que falta', () => {
    const v = { proprietario: 'Maria', tratamento: 'Senhora Dona', zona: 'Maia' }
    expect(preencher('Boa tarde, Sr. {proprietario}, na zona de {zona}, às {hora1}?', v, NOMES)).toBe(
      'Boa tarde, Senhora Dona Maria, na zona de Maia, às [hora 1]?',
    )
    expect(preencher('Senhor {proprietario}', { proprietario: 'Rui' }, NOMES)).toBe('Senhor Rui')
  })
})

afterEach(() => vi.restoreAllMocks())

const U = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    'apoio-angariacao': { consultar: 'todos' },
    oportunidades: { consultar: 'atribuidos', editar: 'atribuidos' },
  },
}

const GUIAO = (id: number, titulo: string, origem = 'formacao') => ({
  id,
  referencia: `GUI-${id}`,
  chave: null,
  ativo: true,
  ordem: 0,
  versao: 1,
  tem_original: false,
  acoes: { editar: false },
  titulo,
  categoria: 1,
  categoria_nome: 'Telefone',
  origem: 1,
  origem_nome: '',
  origem_categoria: origem,
  fontes: [],
  fontes_nomes: [],
  quando_usar: '',
  passos: [{ tipo: 'fala', texto: 'Muito boa tarde, Sr. {proprietario}.' }],
  texto_carta: '',
  se_recusar: '',
  pontos_chave: [],
  cuidado: 'Risco X',
  alternativa_honesta: '',
})

describe('Contactar (Fase B)', () => {
  it('mostra o guião sugerido preenchido, regista o resultado e pergunta antes de mudar o estado', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/angariacao/opcoes/': () =>
        json({
          campos_variaveis: NOMES,
          categorias: [],
          origens: [],
          fontes: [],
          momentos: [],
          grupos: [],
          guioes: [],
        }),
      '/api/angariacao/contactar/': () =>
        json({
          entidade: { id: 4, nome: 'Maria Silva', email: '', oposicao_marketing: false, telefones: [] },
          oportunidade: { id: 7, referencia: 'OPO-000007', estado: 1, estado_nome: 'Contacto' },
          valores: { proprietario: 'Maria', tratamento: 'Senhora Dona' },
          ultimo: null,
          sugeridos: [2],
          dias_recontacto: 30,
          resultados: [{ id: 50, nome: 'Reunião marcada', categoria: 'reuniao_marcada' }],
          canais: [{ id: 60, nome: 'Chamada telefónica' }],
        }),
      '/api/angariacao/guioes/': () =>
        json([GUIAO(1, 'Outro'), GUIAO(2, 'Primeiro contacto'), GUIAO(3, 'Investidor', 'nao_recomendado')]),
      '/api/angariacao/objecoes/': () => json([]),
      'POST /api/angariacao/contactos/': () => json({ id: 9, sugestao_estado: { id: 2, nome: 'Pré-angariação' } }, 201),
    })
    desenhar('/angariacao/contactar?oportunidade=7')
    expect(await screen.findByText('Muito boa tarde, Senhora Dona Maria.')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(/^Resultado/), { target: { value: '50' } })
    fireEvent.change(screen.getByLabelText(/Reunião marcada para/), { target: { value: '2030-01-10T10:00' } })
    fireEvent.click(screen.getByRole('button', { name: 'Registar contacto' }))
    await waitFor(() => {
      const p = pedidos.find((x) => x.metodo === 'POST')
      expect(p?.corpo).toMatchObject({ oportunidade: '7', guiao: 2, resultado: 50, canal: 60 })
    })
    const d = await screen.findByRole('dialog')
    expect(within(d).getByRole('button', { name: 'Sim, mudar para Pré-angariação' })).toBeInTheDocument()
  })

  it('um guião não recomendado só se regista com confirmação', async () => {
    simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/angariacao/opcoes/': () => json({ campos_variaveis: NOMES }),
      '/api/angariacao/contactar/': () =>
        json({
          entidade: { id: 4, nome: 'Maria', email: '', oposicao_marketing: false, telefones: [] },
          oportunidade: null,
          valores: {},
          ultimo: null,
          sugeridos: [],
          dias_recontacto: 30,
          resultados: [{ id: 51, nome: 'Sem resposta', categoria: 'sem_resposta' }],
          canais: [{ id: 60, nome: 'Chamada telefónica' }],
        }),
      '/api/angariacao/guioes/': () => json([GUIAO(3, 'Investidor', 'nao_recomendado')]),
      '/api/angariacao/objecoes/': () => json([]),
    })
    desenhar('/angariacao/contactar?entidade=4')
    fireEvent.change(await screen.findByLabelText('Guião'), { target: { value: '3' } })
    expect(await screen.findByText(/Risco X/)).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(/^Resultado/), { target: { value: '51' } })
    const botao = screen.getByRole('button', { name: 'Registar contacto' })
    expect(botao).toBeDisabled()
    fireEvent.click(screen.getByLabelText(/Decidi usar esta técnica/))
    expect(botao).toBeEnabled()
  })
})
