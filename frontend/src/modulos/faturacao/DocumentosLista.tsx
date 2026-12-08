import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { dataPt, formatarEuros } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { documentosApi } from './api'
import { NavegacaoFaturacao } from './NavegacaoFaturacao'
import { useNomesLista } from '../../componentes/disposicao'

/** Documentos que os consultores emitem à agência e o que falta pagar (D-49). */
export function DocumentosLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('documentos_consultor')
  const nomeCol = useNomesLista('documentos_consultor')
  const navegar = useNavigate()
  const lista = useQuery({
    queryKey: ['documentos-consultor', 'lista', consulta],
    queryFn: () => documentosApi.listar(consulta),
    placeholderData: keepPreviousData,
  })
  return (
    <div className="pagina-lista">
      <NavegacaoFaturacao />
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar documentos"
          placeholder="Pesquisar por referência, número, consultor, comissão ou transação"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
      </div>
      <p className="ajuda">
        Os documentos registam-se a partir da comissão: abra a comissão e, em «Pagamentos aos consultores», carregue em
        «Registar documento».
      </p>
      {lista.data?.count === 0 && <p className="vazio-lista">Nenhum documento registado.</p>}
      {lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>Documento</th>
              <th>{nomeCol('consultor', 'Consultor')}</th>
              <th>{nomeCol('comissao', 'Comissão')}</th>
              <th>{nomeCol('data_emissao', 'Data')}</th>
              <th>A pagar</th>
              <th>Em falta</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((d) => (
              <tr key={d.id} onClick={() => navegar(`/faturacao/documentos/${d.id}`)}>
                <td data-rotulo="Documento">
                  <Link to={`/faturacao/documentos/${d.id}`} onClick={(e) => e.stopPropagation()}>
                    {d.tipo_nome} {[d.serie, d.numero].filter(Boolean).join('/')}
                  </Link>
                </td>
                <td data-rotulo="Consultor" className="celula-principal">
                  {d.consultor_nome}
                </td>
                <td data-rotulo="Comissão">
                  {d.comissao_referencia} <small className="ajuda">· {d.transacao_referencia}</small>
                </td>
                <td data-rotulo="Data">{dataPt(d.data_emissao)}</td>
                <td data-rotulo="A pagar">{formatarEuros(d.saldo.a_pagar)}</td>
                <td data-rotulo="Em falta">
                  {d.tipo_categoria === 'credito' ? '—' : formatarEuros(d.saldo.em_aberto)}
                </td>
                <CelulasCp campos={cp.colunas} linha={d} />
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
    </div>
  )
}
