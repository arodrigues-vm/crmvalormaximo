import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { useSessao } from '../../app/sessao'
import { Bloco } from '../../componentes/Bloco'
import { momentoPt } from '../../componentes/formatar'
import { enviosApi, ETIQUETA_ENVIO } from './api'

/** Bloco «Emails» na ficha da entidade: emails e campanhas que a incluem, e atalho para escrever. */
export function EmailsDaEntidade({ entidade, temEmail }: { entidade: number; temEmail: boolean }) {
  const { pode } = useSessao()
  const ativo = pode('comunicacao')
  const lista = useQuery({
    queryKey: ['envios-email', 'lista', { entidade: String(entidade) }],
    queryFn: () => enviosApi.listar({ entidade: String(entidade) }),
    enabled: ativo,
  })
  if (!ativo) return null
  const envios = lista.data?.results ?? []
  return (
    <Bloco titulo="Emails" abertoInicial={false}>
      {pode('comunicacao', 'criar') &&
        (temEmail ? (
          <Link className="botao-secundario" to={`/comunicacao/novo?tipo=individual&entidade=${entidade}`}>
            Escrever email
          </Link>
        ) : (
          <p className="ajuda">Esta entidade não tem email.</p>
        ))}
      {lista.data && envios.length === 0 && <p className="ajuda">Ainda não foram enviados emails pelo CRM.</p>}
      <ul className="lista-relacoes">
        {envios.map((x) => (
          <li key={x.id}>
            <Link to={`/comunicacao/${x.id}`}>{x.assunto}</Link>
            <span className="relacao-tipo">
              {x.tipo === 'campanha' ? `Campanha: ${x.plano_nome}` : 'Email'} ·{' '}
              {momentoPt(x.submetido_em ?? x.criado_em)}
            </span>
            <span className={`etiqueta etiqueta-${ETIQUETA_ENVIO[x.estado]}`}>{x.estado_nome}</span>
          </li>
        ))}
      </ul>
    </Bloco>
  )
}
