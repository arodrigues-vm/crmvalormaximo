import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { formatarEuros } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { ETIQUETA_CATEGORIA } from '../oportunidades/api'
import { procurasApi } from './api'
import { BotaoExportar } from '../../componentes/BotaoExportar'
import { modoVista } from '../../componentes/modoVista'
import { AlternarVista, QuadroRegistos, type DadosCartao } from '../../componentes/Vistas'
import { useNomesLista } from '../../componentes/disposicao'

const SEPARADORES: [string, string][] = [
  ['', 'Todas'],
  ['ativa', 'Ativas'],
  ['inativa', 'Inativas'],
]

export function ProcurasLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('procuras')
  const nomeCol = useNomesLista('procuras')
  const navegar = useNavigate()
  const opcoes = useQuery({ queryKey: ['procuras', 'opcoes'], queryFn: procurasApi.opcoes, staleTime: 60_000 })
  const modo = modoVista(params)
  const lista = useQuery({
    queryKey: ['procuras', 'lista', consulta],
    queryFn: () => procurasApi.listar(consulta),
    placeholderData: keepPreviousData,
    enabled: modo !== 'quadro',
  })
  type Linha = NonNullable<typeof lista.data>['results'][number]
  const cartao = (p: Linha): DadosCartao => ({
    caminho: `/procuras/${p.id}`,
    nome: p.entidade_nome ?? p.referencia,
    titulo: p.entidade_nome ?? p.referencia,
    linhas: [
      [p.pretende_nome, p.resumo].filter(Boolean).join(' · '),
      [p.referencia, formatarEuros(p.orcamento_max)].filter(Boolean).join(' · '),
    ],
    etiqueta: p.estado_nome
      ? { texto: p.estado_nome, tipo: ETIQUETA_CATEGORIA[p.estado_categoria ?? ''] ?? 'neutra' }
      : null,
  })
  const categoria = params.get('categoria') ?? ''
  const o = opcoes.data
  return (
    <div className="pagina-lista">
      <div className="separadores" role="tablist">
        {SEPARADORES.map(([v, n]) => (
          <button
            key={v}
            role="tab"
            aria-selected={categoria === v}
            className={categoria === v ? 'ativo' : ''}
            onClick={() => mudar({ categoria: v, page: '' })}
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
          aria-label="Pesquisar procuras"
          placeholder="Pesquisar por referência, interessado ou observações"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <select
          aria-label="O cliente pretende"
          value={params.get('pretende') ?? ''}
          onChange={(e) => mudar({ pretende: e.target.value, page: '' })}
        >
          <option value="">Comprar ou arrendar</option>
          {o?.pretende.map((x) => (
            <option key={x.valor} value={x.valor}>
              {x.nome}
            </option>
          ))}
        </select>
        <select
          aria-label="Urgência"
          value={params.get('urgencia') ?? ''}
          onChange={(e) => mudar({ urgencia: e.target.value, page: '' })}
        >
          <option value="">Todas as urgências</option>
          {o?.urgencias.map((x) => (
            <option key={x.id} value={x.id}>
              {x.nome}
            </option>
          ))}
        </select>
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {o?.pode_criar && (
          <Link to="/procuras/nova" className="botao-principal">
            + Nova procura
          </Link>
        )}
        <BotaoExportar caminho="/api/procuras/" consulta={consulta} modulo={'procuras'} />
      </div>
      {modo !== 'quadro' && lista.data?.count === 0 && <p className="vazio-lista">Nenhuma procura encontrada.</p>}
      {modo === 'lista' && lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>Referência</th>
              <th>{nomeCol('entidade', 'Interessado')}</th>
              <th>Procura</th>
              <th>{nomeCol('orcamento_max', 'Orçamento')}</th>
              <th>{nomeCol('urgencia', 'Urgência')}</th>
              <th>{nomeCol('estado', 'Estado')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((p) => (
              <tr key={p.id} onClick={() => navegar(`/procuras/${p.id}`)}>
                <td data-rotulo="Referência">
                  <Link to={`/procuras/${p.id}`} onClick={(e) => e.stopPropagation()}>
                    {p.referencia}
                  </Link>
                </td>
                <td data-rotulo="Interessado" className="celula-principal">
                  {p.entidade_nome ?? '—'}
                </td>
                <td data-rotulo="Procura">
                  {p.pretende_nome}
                  {p.resumo && <small className="ajuda"> · {p.resumo}</small>}
                </td>
                <td data-rotulo="Orçamento">
                  {formatarEuros(p.orcamento_max) ?? '—'}
                  {Number(p.tolerancia_pct) > 0 && <small className="ajuda"> (+{Number(p.tolerancia_pct)}%)</small>}
                </td>
                <td data-rotulo="Urgência">{p.urgencia_nome ?? '—'}</td>
                <td data-rotulo="Estado">
                  {p.estado_nome && (
                    <span className={`etiqueta etiqueta-${ETIQUETA_CATEGORIA[p.estado_categoria ?? ''] ?? 'neutra'}`}>
                      {p.estado_nome}
                    </span>
                  )}
                </td>
                <CelulasCp campos={cp.colunas} linha={p} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {modo === 'quadro' && (
        <QuadroRegistos<Linha> chave="procuras" base="/api/procuras/" consulta={consulta} cartao={cartao} />
      )}
      {modo !== 'quadro' && lista.data && (
        <Paginacao
          pagina={pagina}
          total={lista.data.count}
          porPagina={25}
          aoMudar={(x) => mudar({ page: x > 1 ? String(x) : '' })}
        />
      )}
    </div>
  )
}
