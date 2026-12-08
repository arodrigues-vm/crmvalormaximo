import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { useSessao } from '../../app/sessao'
import { momentoPt } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { enviosApi, ETIQUETA_ENVIO } from './api'
import { AvisoModo, Consumo } from './Consumo'
import { useNomesLista } from '../../componentes/disposicao'

const SEPARADORES = [
  ['', 'Todos'],
  ['preparado', 'Preparados'],
  ['aguarda_autorizacao', 'À espera de autorização'],
  ['submetido', 'Enviados'],
  ['cancelado', 'Cancelados'],
] as const

/** Comunicação (F4-07, D-57): emails individuais e campanhas, com o estado de cada um. */
export function EnviosLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('comunicacao')
  const nomeCol = useNomesLista('comunicacao')
  const navegar = useNavigate()
  const { pode } = useSessao()
  const estado = params.get('estado') ?? ''
  const lista = useQuery({
    queryKey: ['envios-email', 'lista', consulta],
    queryFn: () => enviosApi.listar(consulta),
    placeholderData: keepPreviousData,
  })
  const opcoes = useQuery({ queryKey: ['envios-email', 'opcoes'], queryFn: enviosApi.opcoes })
  return (
    <div className="pagina-lista">
      {opcoes.data && <AvisoModo modo={opcoes.data.modo} />}
      <div className="separadores" role="tablist">
        {SEPARADORES.map(([v, n]) => (
          <button
            key={v}
            role="tab"
            aria-selected={estado === v}
            className={estado === v ? 'ativo' : ''}
            onClick={() => mudar({ estado: v, page: '' })}
          >
            {n}
          </button>
        ))}
      </div>
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar pelo assunto"
          placeholder="Pesquisar pelo assunto"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        {pode('comunicacao', 'criar') && (
          <>
            <Link className="botao-principal" to="/comunicacao/novo?tipo=individual">
              Novo email
            </Link>
            {pode('marketing-entidades') && (
              <Link className="botao-secundario" to="/comunicacao/novo?tipo=campanha">
                Nova campanha
              </Link>
            )}
          </>
        )}
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
      </div>
      {lista.data?.count === 0 && <p className="vazio-lista">Nenhum envio encontrado.</p>}
      {lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>Referência</th>
              <th>{nomeCol('assunto', 'Assunto')}</th>
              <th>Para</th>
              <th>Destinatários</th>
              <th>Data</th>
              <th>{nomeCol('estado', 'Estado')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((x) => (
              <tr key={x.id} onClick={() => navegar(`/comunicacao/${x.id}`)}>
                <td data-rotulo="Referência">
                  <Link to={`/comunicacao/${x.id}`} onClick={(e) => e.stopPropagation()}>
                    {x.referencia}
                  </Link>
                </td>
                <td data-rotulo="Assunto" className="celula-principal">
                  {x.assunto}
                </td>
                <td data-rotulo="Para">{x.tipo === 'campanha' ? `Campanha: ${x.plano_nome}` : x.entidade_nome}</td>
                <td data-rotulo="Destinatários">
                  {x.estado === 'submetido'
                    ? `${x.resumo.estados.aceite + x.resumo.estados.entregue} aceites · ${x.resumo.estados.falhou} falhados`
                    : `${x.resumo.por_enviar} por enviar`}
                </td>
                <td data-rotulo="Data">{momentoPt(x.submetido_em ?? x.criado_em)}</td>
                <td data-rotulo="Estado">
                  <span className={`etiqueta etiqueta-${ETIQUETA_ENVIO[x.estado]}`}>{x.estado_nome}</span>
                </td>
                <CelulasCp campos={cp.colunas} linha={x} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {lista.data && (
        <Paginacao
          pagina={pagina}
          total={lista.data.count}
          porPagina={25}
          aoMudar={(p) => mudar({ page: p > 1 ? String(p) : '' })}
        />
      )}
      {opcoes.data && (
        <section className="quadro-painel">
          <h2>Limites de envio</h2>
          <Consumo c={opcoes.data.consumo} />
        </section>
      )}
    </div>
  )
}
