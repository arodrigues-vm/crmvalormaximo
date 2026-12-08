import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { dataPt } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { ETIQUETA_VISITA, interessesApi } from './api'
import { modoVista } from '../../componentes/modoVista'
import { AlternarVista, QuadroRegistos, type DadosCartao } from '../../componentes/Vistas'
import { useNomesLista } from '../../componentes/disposicao'

const SEPARADORES: [string, string][] = [
  ['ativo', 'Em acompanhamento'],
  ['inativo', 'Encerrados'],
  ['', 'Todos'],
]

export function InteressesLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('interesses')
  const nomeCol = useNomesLista('interesses')
  const navegar = useNavigate()
  const categoria = params.get('categoria') ?? 'ativo'
  const pedidoLista: Record<string, string> = { ...consulta, categoria }
  if (categoria === 'todos') delete pedidoLista.categoria
  const opcoes = useQuery({ queryKey: ['interesses', 'opcoes'], queryFn: interessesApi.opcoes, staleTime: 60_000 })
  const modo = modoVista(params)
  const lista = useQuery({
    queryKey: ['interesses', 'lista', pedidoLista],
    queryFn: () => interessesApi.listar(pedidoLista),
    placeholderData: keepPreviousData,
    enabled: modo !== 'quadro',
  })
  type Linha = NonNullable<typeof lista.data>['results'][number]
  const cartao = (x: Linha): DadosCartao => ({
    caminho: `/visitas/interesses/${x.id}`,
    nome: x.entidade_nome ?? 'Interesse',
    titulo: x.entidade_nome ?? 'Entidade a que não tem acesso',
    linhas: [x.imovel_descricao, x.grau_nome ? `Grau: ${x.grau_nome}` : ''],
    etiqueta: x.estado_nome
      ? { texto: x.estado_nome, tipo: ETIQUETA_VISITA[x.estado_categoria ?? ''] ?? 'neutra' }
      : null,
  })

  return (
    <div className="pagina-lista">
      <div className="separadores" role="tablist">
        {SEPARADORES.map(([v, n]) => (
          <button
            key={n}
            role="tab"
            aria-selected={categoria === (v || 'todos')}
            className={categoria === (v || 'todos') ? 'ativo' : ''}
            onClick={() => mudar({ categoria: v === 'ativo' ? '' : v || 'todos', page: '' })}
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
          aria-label="Pesquisar interesses"
          placeholder="Pesquisar por referência, cliente, imóvel ou localidade"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {opcoes.data?.pode_criar && (
          <Link to="/visitas/interesses/novo" className="botao-principal">
            + Novo interesse
          </Link>
        )}
      </div>
      {modo !== 'quadro' && lista.data?.count === 0 && <p className="vazio-lista">Nenhum interesse encontrado.</p>}
      {modo === 'lista' && lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>{nomeCol('entidade', 'Cliente')}</th>
              <th>{nomeCol('imovel', 'Imóvel')}</th>
              <th>{nomeCol('grau', 'Grau')}</th>
              <th>Última visita</th>
              <th>{nomeCol('estado', 'Estado')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((x) => (
              <tr key={x.id} onClick={() => navegar(`/visitas/interesses/${x.id}`)}>
                <td data-rotulo="Cliente" className="celula-principal">
                  <Link to={`/visitas/interesses/${x.id}`} onClick={(e) => e.stopPropagation()}>
                    {x.entidade_nome ?? 'Entidade a que não tem acesso'}
                  </Link>
                </td>
                <td data-rotulo="Imóvel">{x.imovel_descricao}</td>
                <td data-rotulo="Grau">{x.grau_nome ?? '—'}</td>
                <td data-rotulo="Última visita">{dataPt(x.ultima_visita) ?? '—'}</td>
                <td data-rotulo="Estado">
                  {x.estado_nome && (
                    <span className={`etiqueta etiqueta-${ETIQUETA_VISITA[x.estado_categoria ?? ''] ?? 'neutra'}`}>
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
        <QuadroRegistos<Linha> chave="interesses" base="/api/interesses/" consulta={pedidoLista} cartao={cartao} />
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
