import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import { useSessao } from '../../app/sessao'
import { Bloco } from '../../componentes/Bloco'
import { CampoTexto } from '../../componentes/campos'
import { formatarEuros } from '../../componentes/formatar'
import { erroTexto, precoApi } from './api'

/** Fase D (ferramentas de preço) na ficha do CMI: só indicações, calculadas no servidor; nunca mudam o preço. */
export function FerramentasPrecoBloco({ cmi }: { cmi: number }) {
  const { pode } = useSessao()
  const [q, setQ] = useState<Record<string, string>>({})
  const [f, setF] = useState<{ mercado?: string; pedido?: string; taxa?: string }>({})
  const r = useQuery({
    queryKey: ['angariacao', 'preco', cmi, q],
    queryFn: () => precoApi(cmi, q),
    enabled: pode('apoio-angariacao'),
  })
  if (!pode('apoio-angariacao')) return null
  const d = r.data
  const t = d?.tempo
  const valor = (k: 'mercado' | 'pedido' | 'taxa') => f[k] ?? t?.[k] ?? ''

  function calcular(e: FormEvent) {
    e.preventDefault()
    setQ({ mercado: valor('mercado'), pedido: valor('pedido'), taxa: valor('taxa') })
  }

  return (
    <Bloco titulo="Ferramentas de preço" abertoInicial={false}>
      {erroTexto(r.error) && <p className="erro">{erroTexto(r.error)}</p>}
      {d && (
        <>
          <h3>Alvo de ajuste de preço</h3>
          {d.alvo.visitas !== undefined && (
            <p>
              Desde o início do CMI ({d.alvo.dias} dias): <strong>{d.alvo.visitas}</strong> visita(s) realizada(s) e{' '}
              <strong>{d.alvo.propostas}</strong> proposta(s).
            </p>
          )}
          <p className={d.alvo.pct_min ? 'aviso' : 'ajuda'}>{d.alvo.texto}</p>
          {d.alvo.preco_alvo && (
            <p>
              Preço atual {formatarEuros(d.alvo.preco)} → entre {formatarEuros(d.alvo.preco_alvo[0])} e{' '}
              {formatarEuros(d.alvo.preco_alvo[1])}.
            </p>
          )}
          <h3>Tempo até ao valor pedido</h3>
          <p className="ajuda">
            Quanto tempo o mercado levaria a chegar ao preço pedido, se valorizar à taxa indicada. Por omissão usa o
            valor ACM do CMI e o preço do imóvel; pode mudar os números para simular (não grava nada).
          </p>
          <form className="grelha-campos" onSubmit={calcular}>
            <CampoTexto
              rotulo="Valor de mercado (€)"
              inputMode="decimal"
              value={valor('mercado')}
              onChange={(e) => setF({ ...f, mercado: e.target.value })}
            />
            <CampoTexto
              rotulo="Preço pedido (€)"
              inputMode="decimal"
              value={valor('pedido')}
              onChange={(e) => setF({ ...f, pedido: e.target.value })}
            />
            <CampoTexto
              rotulo="Valorização anual (%)"
              inputMode="decimal"
              value={valor('taxa')}
              onChange={(e) => setF({ ...f, taxa: e.target.value })}
              ajuda={t?.fonte ? `Fonte: ${t.fonte}` : 'Indique a taxa e confirme a fonte (ex.: INE).'}
            />
            <div className="campo">
              <button type="submit" className="botao-secundario">
                Calcular
              </button>
            </div>
          </form>
          {t && <p className={t.meses ? 'aviso' : 'ajuda'}>{t.texto}</p>}
        </>
      )}
    </Bloco>
  )
}
