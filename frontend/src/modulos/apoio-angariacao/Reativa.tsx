import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useSessao } from '../../app/sessao'
import { Bloco } from '../../componentes/Bloco'
import { formatarEuros } from '../../componentes/formatar'
import { ListaCriterios } from '../procuras/Correspondencias'
import { erroTexto, reativaApi } from './api'

/** Fase D (angariação reativa): na ficha da Procura, os proprietários que recusaram e têm imóvel compatível. Só
 * procura quando se carrega no botão (ação expressa). */
export function ProprietariosQueRecusaram({ procura }: { procura: number }) {
  const { pode } = useSessao()
  const [pedido, setPedido] = useState(false)
  const q = useQuery({
    queryKey: ['angariacao', 'reativa', procura],
    queryFn: () => reativaApi(procura),
    enabled: pedido,
  })
  if (!pode('apoio-angariacao')) return null
  const h = q.data?.procura.historia
  return (
    <Bloco
      titulo="Proprietários que recusaram"
      abertoInicial={false}
      resumo={q.data ? `${q.data.resultados.length}` : undefined}
    >
      <p className="ajuda">
        Oportunidades de angariação perdidas, ou em que o proprietário recusou no último contacto ou na última reunião,
        com imóvel compatível com esta procura. Dados provisórios da oportunidade aparecem como «por confirmar».
      </p>
      {!pedido && (
        <button type="button" className="botao-secundario" onClick={() => setPedido(true)}>
          Procurar proprietários que recusaram
        </button>
      )}
      {q.isLoading && <p className="a-carregar">A procurar…</p>}
      {erroTexto(q.error) && <p className="erro">{erroTexto(q.error)}</p>}
      {q.data && q.data.resultados.length === 0 && (
        <p className="ajuda">Nenhum proprietário que recusou é compatível.</p>
      )}
      {h && q.data!.resultados.length > 0 && (
        <p className="ajuda">
          No guião «Segundo telefonema» a história do comprador fica:{' '}
          {[h.tipologia, h.zona, h.preco && `até ${h.preco}`].filter(Boolean).join(', ')}. O comprador nunca é
          identificado.
        </p>
      )}
      <ol className="correspondencias">
        {(q.data?.resultados ?? []).map((r) => (
          <li key={r.oportunidade.id}>
            <div className="correspondencia-corpo">
              <div className="correspondencia-titulo">
                <Link to={`/oportunidades/${r.oportunidade.id}`}>
                  <strong>{r.oportunidade.referencia}</strong> · {r.oportunidade.entidade ?? '—'}
                  {r.descricao && ` · ${r.descricao}`}
                </Link>
                <span>{formatarEuros(r.preco) ?? 'Preço por indicar'}</span>
              </div>
              <div className="correspondencia-etiquetas">
                <span className="etiqueta etiqueta-neutra">{r.motivo}</span>
                {r.imovel && (
                  <Link className="etiqueta etiqueta-neutra" to={`/imoveis/${r.imovel.id}`}>
                    {r.imovel.referencia}
                  </Link>
                )}
                {r.obrigatorios_por_confirmar > 0 && (
                  <span className="etiqueta etiqueta-aviso">{r.obrigatorios_por_confirmar} por confirmar</span>
                )}
                <span className="ajuda">Responsável: {r.oportunidade.responsavel}</span>
              </div>
              <ListaCriterios criterios={r.criterios} />
              {r.pode_contactar && (
                <Link
                  className="botao-principal"
                  to={`/angariacao/contactar?oportunidade=${r.oportunidade.id}&procura=${procura}`}
                >
                  Contactar
                </Link>
              )}
            </div>
          </li>
        ))}
      </ol>
    </Bloco>
  )
}
