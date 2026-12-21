import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { dataPt, formatarEuros } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { ETIQUETA_TRANSACAO, transacoesApi } from './api'
import { MoverTransacao } from './TransacaoConsulta'
import { BotaoExportar } from '../../componentes/BotaoExportar'
import { modoVista } from '../../componentes/modoVista'
import { AlternarVista, QuadroRegistos, type DadosCartao } from '../../componentes/Vistas'
import { useNomesLista } from '../../componentes/disposicao'

const SEPARADORES: [string, string][] = [
  ['em_curso', 'Em curso'],
  ['concluida', 'Concluídas'],
  ['cancelada', 'Canceladas'],
  ['', 'Todas'],
]

export function TransacoesLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const qc = useQueryClient()
  const [mover, setMover] = useState<{ id: number; estado: number } | null>(null)
  const cp = useCamposLista('transacoes')
  const nomeCol = useNomesLista('transacoes')
  const navegar = useNavigate()
  const categoria = params.get('categoria') ?? 'em_curso'
  const pedidoLista: Record<string, string> = { ...consulta, categoria }
  if (categoria === 'todas') delete pedidoLista.categoria
  const modo = modoVista(params)
  const lista = useQuery({
    queryKey: ['transacoes', 'lista', pedidoLista],
    queryFn: () => transacoesApi.listar(pedidoLista),
    placeholderData: keepPreviousData,
    enabled: modo !== 'quadro',
  })
  type Linha = NonNullable<typeof lista.data>['results'][number]
  const cartao = (x: Linha): DadosCartao => ({
    caminho: `/transacoes/${x.id}`,
    nome: x.entidade_nome ?? x.referencia,
    titulo: x.entidade_nome ?? x.referencia,
    linhas: [
      x.imovel_descricao_completa,
      [
        x.referencia,
        x.data_escritura
          ? `Escritura: ${dataPt(x.data_escritura)}`
          : x.data_escritura_prevista
            ? `Escritura prevista: ${dataPt(x.data_escritura_prevista)}`
            : '',
      ]
        .filter(Boolean)
        .join(' · '),
    ],
    etiqueta: x.estado_nome
      ? { texto: x.estado_nome, tipo: ETIQUETA_TRANSACAO[x.estado_categoria ?? ''] ?? 'neutra' }
      : null,
  })
  return (
    <div className="pagina-lista">
      <div className="separadores" role="tablist">
        {SEPARADORES.map(([v, n]) => (
          <button
            key={n}
            role="tab"
            aria-selected={categoria === (v || 'todas')}
            className={categoria === (v || 'todas') ? 'ativo' : ''}
            onClick={() => mudar({ categoria: v === 'em_curso' ? '' : v || 'todas', page: '' })}
          >
            {n}
          </button>
        ))}
      </div>
      <div className="barra-lista">
        <AlternarVista modo={modo} aoMudar={(m) => mudar({ modo: m === 'lista' ? '' : m, page: '' })} />
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar transações"
          placeholder="Pesquisar por referência, comprador, imóvel, localidade ou proposta"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        <BotaoExportar caminho="/api/transacoes/" consulta={pedidoLista} modulo={'transacoes'} />
      </div>
      <p className="ajuda">
        Uma transação gera-se a partir de uma proposta aceite: abra a proposta e carregue em «Gerar Transação».
      </p>
      {modo !== 'quadro' && lista.data?.count === 0 && <p className="vazio-lista">Nenhuma transação encontrada.</p>}
      {modo === 'lista' && lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>Referência</th>
              <th>{nomeCol('entidade', 'Comprador')}</th>
              <th>{nomeCol('imovel', 'Imóvel')}</th>
              <th>{nomeCol('valor', 'Valor')}</th>
              <th>Escritura / contrato</th>
              <th>Negócio</th>
              <th>{nomeCol('estado', 'Estado')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((x) => (
              <tr key={x.id} onClick={() => navegar(`/transacoes/${x.id}`)}>
                <td data-rotulo="Referência">
                  <Link to={`/transacoes/${x.id}`} onClick={(e) => e.stopPropagation()}>
                    {x.referencia}
                  </Link>
                </td>
                <td data-rotulo="Comprador" className="celula-principal">
                  {x.entidade_nome ?? '—'}
                </td>
                <td data-rotulo="Imóvel">
                  {x.imovel_descricao_completa}
                  {x.operacao_nome && <small className="ajuda"> · {x.operacao_nome}</small>}
                </td>
                <td data-rotulo="Valor">{formatarEuros(x.valor)}</td>
                <td data-rotulo="Escritura / contrato">
                  {x.data_escritura
                    ? dataPt(x.data_escritura)
                    : x.data_escritura_prevista
                      ? `Prevista: ${dataPt(x.data_escritura_prevista)}`
                      : '—'}
                </td>
                <td data-rotulo="Negócio">
                  {x.regime_negocio.nome}{' '}
                  {x.regime_negocio.n_transacoes > 0 && (
                    <small className="ajuda">({x.regime_negocio.componentes.map((c) => c.nome).join(' + ')})</small>
                  )}
                </td>
                <td data-rotulo="Estado">
                  {x.estado_nome && (
                    <span className={`etiqueta etiqueta-${ETIQUETA_TRANSACAO[x.estado_categoria ?? ''] ?? 'neutra'}`}>
                      {x.estado_nome}
                    </span>
                  )}
                </td>
                <CelulasCp campos={cp.colunas} linha={x} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {modo === 'quadro' && (
        <QuadroRegistos<Linha>
          chave="transacoes"
          base="/api/transacoes/"
          consulta={pedidoLista}
          cartao={cartao}
          aoPedirMover={(r, para) => setMover({ id: r.id, estado: para.id })}
        />
      )}
      {mover && (
        <MoverTransacao
          id={mover.id}
          estado={mover.estado}
          aoFechar={() => setMover(null)}
          aoGravar={() => {
            setMover(null)
            void qc.invalidateQueries({ queryKey: ['transacoes'] })
          }}
        />
      )}
      {modo !== 'quadro' && lista.data && (
        <Paginacao
          pagina={pagina}
          total={lista.data.count}
          porPagina={25}
          aoMudar={(p) => mudar({ page: p > 1 ? String(p) : '' })}
        />
      )}
    </div>
  )
}
