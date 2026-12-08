import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { formatarArea, formatarEuros } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { etiquetaStatus, imoveisApi, urlFotografia } from './api'
import { BotaoExportar } from '../../componentes/BotaoExportar'
import { modoVista } from '../../componentes/modoVista'
import { AlternarVista, QuadroRegistos, type DadosCartao } from '../../componentes/Vistas'
import { useNomesLista } from '../../componentes/disposicao'

export function ImoveisLista() {
  const [params, setParams] = useSearchParams()
  const navegar = useNavigate()
  const [termo, setTermo] = useState(params.get('pesquisa') ?? '')
  const pagina = Number(params.get('page') ?? '1')
  const cp = useCamposLista('imoveis')
  const nomeCol = useNomesLista('imoveis')

  function mudar(novos: Record<string, string>) {
    const p = new URLSearchParams(params)
    for (const [k, v] of Object.entries(novos)) {
      if (v) p.set(k, v)
      else p.delete(k)
    }
    setParams(p, { replace: true })
  }

  useEffect(() => {
    const t = setTimeout(() => {
      if ((params.get('pesquisa') ?? '') !== termo) mudar({ pesquisa: termo, page: '' })
    }, 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [termo])

  const opcoes = useQuery({ queryKey: ['imoveis', 'opcoes'], queryFn: imoveisApi.opcoes, staleTime: 60_000 })
  const consulta = Object.fromEntries(params.entries())
  const modo = modoVista(params)
  const lista = useQuery({
    queryKey: ['imoveis', 'lista', consulta],
    queryFn: () => imoveisApi.listar(consulta),
    placeholderData: keepPreviousData,
    enabled: modo !== 'quadro',
  })
  type Linha = NonNullable<typeof lista.data>['results'][number]
  const cartao = (i: Linha): DadosCartao => ({
    caminho: `/imoveis/${i.id}`,
    nome: `${i.referencia} ${[i.tipo_nome, i.tipologia_nome].filter(Boolean).join(' ')}`,
    titulo: [i.tipo_nome, i.tipologia_nome].filter(Boolean).join(' ') || i.referencia,
    linhas: [
      [i.localidade, i.concelho].filter(Boolean).join(', '),
      [i.referencia, formatarEuros(i.preco), i.estado_comercializacao_nome].filter(Boolean).join(' · '),
    ],
    etiqueta: i.status_nome ? { texto: i.status_nome, tipo: etiquetaStatus(i.status_categoria) } : null,
  })
  const o = opcoes.data
  const filtro = (nome: string, rotulo: string, itens: { valor: string | number; nome: string }[], todos: string) => (
    <select
      aria-label={rotulo}
      value={params.get(nome) ?? ''}
      onChange={(e) => mudar({ [nome]: e.target.value, page: '' })}
    >
      <option value="">{todos}</option>
      {itens.map((i) => (
        <option key={i.valor} value={i.valor}>
          {i.nome}
        </option>
      ))}
    </select>
  )

  return (
    <div className="pagina-lista">
      <div className="barra-lista">
        <AlternarVista modo={modo} aoMudar={(m) => mudar({ modo: m === 'lista' ? '' : m, page: '' })} />
        <input
          type="search"
          className="pesquisa"
          placeholder="Pesquisar por referência, morada, localidade ou proprietário"
          aria-label="Pesquisar imóveis"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        {filtro(
          'operacao',
          'Operação',
          (o?.operacoes ?? []).map((x) => ({ valor: x.id, nome: x.nome })),
          'Todas as operações',
        )}
        {filtro(
          'tipo',
          'Tipo',
          (o?.tipos ?? []).map((x) => ({ valor: x.id, nome: x.nome })),
          'Todos os tipos',
        )}
        {filtro(
          'tipologia',
          'Tipologia',
          (o?.tipologias ?? []).map((x) => ({ valor: x.id, nome: x.nome })),
          'Todas as tipologias',
        )}
        {filtro(
          'estado_comercializacao',
          'Estado de comercialização',
          (o?.estados_comercializacao ?? []).map((x) => ({ valor: x.id, nome: x.nome })),
          'Todos os estados',
        )}
        {filtro(
          'status',
          'Status',
          (o?.status ?? []).map((x) => ({ valor: x.id, nome: x.nome })),
          'Todos exceto arquivados',
        )}
        <input
          type="number"
          min={0}
          step={1000}
          aria-label="Preço máximo"
          placeholder="Preço máx. (€)"
          value={params.get('preco_max') ?? ''}
          onChange={(e) => mudar({ preco_max: e.target.value, page: '' })}
          className="filtro-curto"
        />
        <select
          aria-label="Ordenar"
          value={params.get('ordenar') ?? 'recentes'}
          onChange={(e) => mudar({ ordenar: e.target.value === 'recentes' ? '' : e.target.value })}
        >
          <option value="recentes">Mais recentes</option>
          <option value="preco">Preço (crescente)</option>
          <option value="-preco">Preço (decrescente)</option>
          <option value="referencia">Referência</option>
        </select>
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {o?.pode_criar && (
          <Link to="/imoveis/novo" className="botao-principal">
            + Novo imóvel
          </Link>
        )}
        <BotaoExportar caminho="/api/imoveis/" consulta={consulta} modulo={'imoveis'} />
      </div>

      {lista.isError && <p className="erro">Não foi possível carregar os imóveis.</p>}
      {modo !== 'quadro' && lista.data?.count === 0 && (
        <p className="vazio-lista">
          {params.toString() ? 'Nenhum imóvel corresponde à pesquisa.' : 'Ainda não há imóveis.'}
        </p>
      )}
      {modo === 'lista' && lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th aria-label="Fotografia" />
              <th>Referência</th>
              <th>Imóvel</th>
              <th>Localização</th>
              <th>{nomeCol('preco', 'Preço')}</th>
              <th>{nomeCol('estado_comercializacao', 'Estado')}</th>
              <th>{nomeCol('proprietarios', 'Proprietários')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((i) => (
              <tr key={i.id} onClick={() => navegar(`/imoveis/${i.id}`)}>
                <td className="celula-miniatura">
                  {i.tem_fotografia ? (
                    <img src={urlFotografia(i.id, i.versao, true)} alt="" loading="lazy" />
                  ) : (
                    <span className="miniatura-vazia" aria-hidden="true" />
                  )}
                </td>
                <td data-rotulo="Referência">
                  <Link to={`/imoveis/${i.id}`} onClick={(ev) => ev.stopPropagation()}>
                    {i.referencia}
                  </Link>
                </td>
                <td data-rotulo="Imóvel" className="celula-principal">
                  {[i.tipo_nome, i.tipologia_nome].filter(Boolean).join(' ') || '—'}
                  <small className="ajuda">
                    {' '}
                    {i.operacao_nome}
                    {i.area_bruta_privativa && ` · ${formatarArea(i.area_bruta_privativa)}`}
                  </small>
                </td>
                <td data-rotulo="Localização">{[i.localidade, i.concelho].filter(Boolean).join(', ') || '—'}</td>
                <td data-rotulo="Preço">{formatarEuros(i.preco) ?? '—'}</td>
                <td data-rotulo="Estado">
                  {i.estado_comercializacao_nome ?? '—'}
                  {i.status_categoria !== 'ativo' && i.status_nome && (
                    <span className={`etiqueta etiqueta-${etiquetaStatus(i.status_categoria)}`}>{i.status_nome}</span>
                  )}
                </td>
                <td data-rotulo="Proprietários">{i.proprietarios_nomes.join(', ') || '—'}</td>
                <CelulasCp campos={cp.colunas} linha={i} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {modo === 'quadro' && (
        <QuadroRegistos<Linha> chave="imoveis" base="/api/imoveis/" consulta={consulta} cartao={cartao} />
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
