import { Link } from 'react-router-dom'

/**
 * Cliente/comprador de uma visita, proposta ou transação. Da Equipa: ligação à ficha em Entidades (ou o aviso
 * de que não tem acesso). Da Rede ou externo (D-77): só o nome escrito, com a origem.
 */
export function ClienteNegocio({
  entidade,
  nome,
  origem,
}: {
  entidade: number | null
  nome: string | null
  origem?: string | null
}) {
  if (entidade === null)
    return (
      <>
        {nome || '—'} <small className="ajuda">({origem || 'de fora'} — sem ficha em Entidades)</small>
      </>
    )
  return nome ? <Link to={`/entidades/${entidade}`}>{nome}</Link> : <>Entidade a que não tem acesso</>
}
