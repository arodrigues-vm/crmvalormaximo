import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { dataPt } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { ETIQUETA_VISITA, hora, visitasApi } from './api'
import { BotaoExportar } from '../../componentes/BotaoExportar'
import { modoVista } from '../../componentes/modoVista'
import { AlternarVista, QuadroRegistos, type DadosCartao } from '../../componentes/Vistas'
import { useNomesLista } from '../../componentes/disposicao'

const hojeIso = () => new Date().toLocaleDateString('sv-SE')

// Separadores: próximas (a partir de hoje, por ordem), realizadas e todas.
const SEPARADORES: [string, string][] = [
  ['proximas', 'Próximas'],
  ['realizada', 'Realizadas'],
  ['todas', 'Todas'],
]

export function VisitasLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('visitas')
  const nomeCol = useNomesLista('visitas')
  const navegar = useNavigate()
  const vista = params.get('vista') ?? 'proximas'
  const pedidoLista: Record<string, string> = { ...consulta }
  delete pedidoLista.vista
  if (vista === 'proximas') Object.assign(pedidoLista, { desde: hojeIso(), ordem: 'proximas' })
  if (vista === 'realizada') pedidoLista.categoria = 'realizada'
  const opcoes = useQuery({ queryKey: ['visitas', 'opcoes'], queryFn: visitasApi.opcoes, staleTime: 60_000 })
  const modo = modoVista(params)
  const lista = useQuery({
    queryKey: ['visitas', 'lista', pedidoLista],
    queryFn: () => visitasApi.listar(pedidoLista),
    placeholderData: keepPreviousData,
    enabled: modo !== 'quadro',
  })
  type Linha = NonNullable<typeof lista.data>['results'][number]
  const cartao = (x: Linha): DadosCartao => ({
    caminho: `/visitas/${x.id}`,
    nome: `${x.entidade_nome ?? 'Visita'} ${dataPt(x.data) ?? ''}`,
    titulo: x.entidade_nome ?? 'Visita',
    linhas: [
      x.imovel_descricao,
      `${dataPt(x.data) ?? ''}${x.hora_entrada ? ` ${hora(x.hora_entrada)}` : ''} · ${x.responsavel_nome ?? ''}`,
    ],
    etiqueta: x.estado_nome
      ? { texto: x.estado_nome, tipo: ETIQUETA_VISITA[x.estado_categoria ?? ''] ?? 'neutra' }
      : null,
  })

  return (
    <div className="pagina-lista">
      <div className="separadores" role="tablist">
        {SEPARADORES.map(([v, n]) => (
          <button
            key={v}
            role="tab"
            aria-selected={vista === v}
            className={vista === v ? 'ativo' : ''}
            onClick={() => mudar({ vista: v === 'proximas' ? '' : v, page: '' })}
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
          aria-label="Pesquisar visitas"
          placeholder="Pesquisar por referência, cliente, imóvel ou localidade"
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
          <Link to="/visitas/nova" className="botao-principal">
            + Nova visita
          </Link>
        )}
        <BotaoExportar caminho="/api/visitas/" consulta={pedidoLista} modulo={'visitas'} />
      </div>
      {modo !== 'quadro' && lista.data?.count === 0 && <p className="vazio-lista">Nenhuma visita encontrada.</p>}
      {modo === 'lista' && lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>{nomeCol('data', 'Data')}</th>
              <th>{nomeCol('entidade', 'Cliente')}</th>
              <th>Imóvel</th>
              <th>{nomeCol('responsavel', 'Consultor')}</th>
              <th>{nomeCol('estado', 'Estado')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((x) => (
              <tr key={x.id} onClick={() => navegar(`/visitas/${x.id}`)}>
                <td data-rotulo="Data">
                  <Link to={`/visitas/${x.id}`} onClick={(e) => e.stopPropagation()}>
                    {dataPt(x.data)}
                  </Link>
                  {x.hora_entrada && <small className="ajuda"> {hora(x.hora_entrada)}</small>}
                </td>
                <td data-rotulo="Cliente" className="celula-principal">
                  {x.entidade_nome ?? '—'}
                </td>
                <td data-rotulo="Imóvel">{x.imovel_descricao}</td>
                <td data-rotulo="Consultor">{x.responsavel_nome}</td>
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
        <QuadroRegistos<Linha> chave="visitas" base="/api/visitas/" consulta={pedidoLista} cartao={cartao} />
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
