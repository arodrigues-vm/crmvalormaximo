import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { formatarEuros } from '../../componentes/formatar'
import { procurasApi, type ProcuraCompativel } from '../procuras/api'
import { ListaCriterios } from '../procuras/Correspondencias'

/** Procuras ativas com as quais este imóvel é compatível (motor de correspondências). */
export function ProcurasCompativeis({ imovelId, versao }: { imovelId: number; versao: number }) {
  return (
    <ListaProcurasCompativeis
      chave={['imoveis', imovelId, 'procuras', versao]}
      obter={() => procurasApi.doImovel(imovelId)}
      vazio="Nenhuma procura ativa é compatível com este imóvel."
    />
  )
}

/** Compradores/arrendatários (procuras ativas) compatíveis com uma oportunidade de angariação (D-83). */
export function CompradoresDaOportunidade({ oportunidadeId, versao }: { oportunidadeId: number; versao: number }) {
  return (
    <ListaProcurasCompativeis
      chave={['oportunidades', oportunidadeId, 'compradores', versao]}
      obter={() => procurasApi.daOportunidade(oportunidadeId)}
      vazio="Nenhuma procura ativa é compatível com esta oportunidade. Preencha o tipo, a tipologia, o concelho e o valor pretendido para melhorar o cruzamento."
    />
  )
}

function ListaProcurasCompativeis({
  chave,
  obter,
  vazio,
}: {
  chave: unknown[]
  obter: () => Promise<ProcuraCompativel[]>
  vazio: string
}) {
  const { data, isLoading, isError } = useQuery({ queryKey: chave, queryFn: obter })
  if (isLoading) return <p className="ajuda">A procurar…</p>
  if (isError) return <p className="erro">Não foi possível obter as procuras compatíveis.</p>
  if (!data?.length) return <p className="ajuda">{vazio}</p>
  return (
    <ol className="correspondencias">
      {data.map((r) => (
        <li key={r.procura.id}>
          <div className="correspondencia-corpo">
            <div className="correspondencia-titulo">
              <Link to={`/procuras/${r.procura.id}`}>
                <strong>{r.procura.referencia}</strong> · {r.procura.entidade ?? 'Interessado a que não tem acesso'}
              </Link>
              <span>{r.procura.orcamento_max ? `Orçamento ${formatarEuros(r.procura.orcamento_max)}` : ''}</span>
            </div>
            <ListaCriterios criterios={r.criterios} />
          </div>
        </li>
      ))}
    </ol>
  )
}
