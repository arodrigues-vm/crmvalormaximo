import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { formatarEuros } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { ETIQUETA_CATEGORIA, oportunidadesApi } from './api'
import { BotaoExportar } from '../../componentes/BotaoExportar'
import { modoVista } from '../../componentes/modoVista'
import { AlternarVista, QuadroRegistos, type DadosCartao } from '../../componentes/Vistas'
import { useNomesLista } from '../../componentes/disposicao'

const SEPARADORES: [string, string][] = [
  ['', 'Todas'],
  ['aberta', 'Em curso'],
  ['ganha', 'Angariadas'],
  ['perdida', 'Perdidas'],
]

export function OportunidadesLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('oportunidades')
  const nomeCol = useNomesLista('oportunidades')
  const navegar = useNavigate()
  const opcoes = useQuery({
    queryKey: ['oportunidades', 'opcoes'],
    queryFn: oportunidadesApi.opcoes,
    staleTime: 60_000,
  })
  const modo = modoVista(params)
  const lista = useQuery({
    queryKey: ['oportunidades', 'lista', consulta],
    queryFn: () => oportunidadesApi.listar(consulta),
    placeholderData: keepPreviousData,
    enabled: modo !== 'quadro',
  })
  type Linha = NonNullable<typeof lista.data>['results'][number]
  const cartao = (o: Linha): DadosCartao => ({
    caminho: `/oportunidades/${o.id}`,
    nome: o.entidade_nome ?? o.referencia,
    titulo: o.entidade_nome ?? o.referencia,
    linhas: [o.imovel_descricao, [o.referencia, formatarEuros(o.preco_pretendido)].filter(Boolean).join(' · ')],
    etiqueta: o.estado_nome
      ? { texto: o.estado_nome, tipo: ETIQUETA_CATEGORIA[o.estado_categoria ?? ''] ?? 'neutra' }
      : null,
  })
  const categoria = params.get('categoria') ?? ''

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
          aria-label="Pesquisar oportunidades"
          placeholder="Pesquisar por referência, proprietário, localidade ou imóvel"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <select
          aria-label="Estado"
          value={params.get('estado') ?? ''}
          onChange={(e) => mudar({ estado: e.target.value, page: '' })}
        >
          <option value="">Todos os estados</option>
          {opcoes.data?.estados.map((x) => (
            <option key={x.id} value={x.id}>
              {x.nome}
            </option>
          ))}
        </select>
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {opcoes.data?.pode_criar && (
          <Link to="/oportunidades/nova" className="botao-principal">
            + Nova oportunidade
          </Link>
        )}
        <BotaoExportar caminho="/api/oportunidades/" consulta={consulta} modulo={'oportunidades'} />
      </div>
      {modo !== 'quadro' && lista.data?.count === 0 && <p className="vazio-lista">Nenhuma oportunidade encontrada.</p>}
      {modo === 'lista' && lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>Referência</th>
              <th>{nomeCol('entidade', 'Proprietário')}</th>
              <th>Imóvel</th>
              <th>{nomeCol('preco_pretendido', 'Valor pretendido')}</th>
              <th>{nomeCol('prazo_vender', 'Prazo para vender')}</th>
              <th>{nomeCol('estado', 'Estado')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((o) => (
              <tr key={o.id} onClick={() => navegar(`/oportunidades/${o.id}`)}>
                <td data-rotulo="Referência">
                  <Link to={`/oportunidades/${o.id}`} onClick={(e) => e.stopPropagation()}>
                    {o.referencia}
                  </Link>
                </td>
                <td data-rotulo="Proprietário" className="celula-principal">
                  {o.entidade_nome ?? '—'}
                </td>
                <td data-rotulo="Imóvel">
                  {o.imovel_descricao}
                  {o.operacao_nome && <small className="ajuda"> · {o.operacao_nome}</small>}
                </td>
                <td data-rotulo="Valor pretendido">{formatarEuros(o.preco_pretendido) ?? '—'}</td>
                <td data-rotulo="Prazo para vender">{o.prazo_vender || '—'}</td>
                <td data-rotulo="Estado">
                  {o.estado_nome && (
                    <span className={`etiqueta etiqueta-${ETIQUETA_CATEGORIA[o.estado_categoria ?? ''] ?? 'neutra'}`}>
                      {o.estado_nome}
                    </span>
                  )}
                </td>
                <CelulasCp campos={cp.colunas} linha={o} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {modo === 'quadro' && (
        <QuadroRegistos<Linha> chave="oportunidades" base="/api/oportunidades/" consulta={consulta} cartao={cartao} />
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
