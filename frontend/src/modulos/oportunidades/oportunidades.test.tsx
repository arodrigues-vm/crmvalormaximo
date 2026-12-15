import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'

afterEach(() => vi.restoreAllMocks())

const U = {
  ...UTILIZADOR_CONSULTOR,
  permissoes: {
    ...UTILIZADOR_CONSULTOR.permissoes,
    oportunidades: { consultar: 'atribuidos', editar: 'atribuidos' },
    procuras: { consultar: 'todos' },
  },
}

// Dados FICTÍCIOS.
const OP = {
  id: 7,
  referencia: 'OPA-000007',
  entidade: 4,
  entidade_nome: 'Maria Ensaio',
  imovel: null,
  imovel_descricao: 'Apartamento T2 · Ensaio',
  operacao_nome: 'Venda',
  estado_nome: 'Contacto',
  estado_categoria: 'aberta',
  preco_pretendido: '280000.00',
  prazo_vender: '',
  responsavel_nome: 'Consultor Ensaio',
  criado_em: '2026-12-01T10:00:00Z',
  tipo_imovel: 1,
  tipologia: 2,
  codigo_postal: '4999-001',
  localidade: 'Ensaio',
  concelho: 190,
  freguesia: null,
  localizacao: {
    distrito: 'Distrito Ensaio',
    distrito_id: 13,
    concelho: 'Concelho Ensaio',
    concelho_id: 190,
    freguesia: null,
    freguesia_id: null,
    codigo: '1312',
  },
  descricao_imovel: '',
  url_anuncio: '',
  operacao: 1,
  estado: 1,
  origem: null,
  angariacao_gerada: null,
  angariacao_gerada_referencia: null,
  responsavel: 1,
  observacoes: '',
  nomes: { tipo_imovel: 'Apartamento', tipologia: 'T2', operacao: 'Venda', estado: 'Contacto', origem: null },
  atualizado_em: '2026-12-01T10:00:00Z',
  versao: 1,
  acoes: { editar: true, eliminar: false, transferir: false },
}

describe('Oportunidades de Angariação (D-83)', () => {
  it('mostra a localização sem freguesia e os compradores compatíveis', async () => {
    const pedidos = simularApi({
      '/api/auth/eu/': () => json(U),
      '/api/notificacoes/': () => json({ por_ler: 0, itens: [] }),
      '/api/oportunidades/7/': () => json(OP),
      '/api/oportunidades/7/compradores-compativeis/': () =>
        json([
          {
            procura: { id: 3, referencia: 'PRC-000003', entidade: 'Comprador Ensaio', orcamento_max: '300000.00' },
            criterios: [
              { criterio: 'localizacao', estado: 'desconhecido', obrigatorio: true, detalhe: 'Concelho Ensaio' },
            ],
            obrigatorios_por_confirmar: 1,
            preferencias_cumpridas: 0,
            preferencias_total: 0,
            grupo_preco: 0,
          },
        ]),
    })
    desenhar('/oportunidades/7')
    expect(await screen.findByText('Concelho Ensaio, Distrito Ensaio')).toBeInTheDocument()
    expect(screen.getByText('4999-001')).toBeInTheDocument()
    expect(await screen.findByRole('link', { name: /PRC-000003/ })).toHaveAttribute('href', '/procuras/3')
    expect(pedidos.some((p) => p.url.pathname === '/api/oportunidades/7/compradores-compativeis/')).toBe(true)
  })
})
