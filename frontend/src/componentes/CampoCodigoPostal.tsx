import { useQuery } from '@tanstack/react-query'
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react'

import { codigosPostaisApi, procurarCodigosPostais, type CodigoPostalCtt } from './codigosPostais'
import { useRotulo } from './rotulo'

export type { CodigoPostalCtt }

/** O termo dá para pesquisar? Início de código («4000», «4000-1») ou 3+ letras (localidade, rua). */
const pesquisavel = (t: string) => /^\d{4}(-\d{0,3})?$|^\d{5,7}$/.test(t) || (/\D/.test(t) && t.length >= 3)

/**
 * Campo «Código postal» com sugestões dos CTT (D-82): escreve-se o código (ou a rua/localidade) e escolhe-se da
 * lista; ao escolher, o formulário recebe o código, a localidade e o concelho/distrito. Também aceita texto livre
 * (moradas no estrangeiro, ou enquanto a lista dos CTT não estiver carregada).
 */
export function CampoCodigoPostal({
  valor,
  aoMudar,
  aoEscolher,
  erro,
  rotulo = 'Código postal',
}: {
  valor: string
  aoMudar: (v: string) => void
  /** `outroCodigo`: o campo tinha um código completo diferente do escolhido — a rua antiga deixa de valer. */
  aoEscolher: (cp: CodigoPostalCtt, outroCodigo: boolean) => void
  erro?: string[] | string
  rotulo?: string
}) {
  rotulo = useRotulo(rotulo)
  const id = useId()
  const [aberto, setAberto] = useState(false)
  const [ativo, setAtivo] = useState(0)
  const [atrasado, setAtrasado] = useState('')
  const caixa = useRef<HTMLDivElement>(null)
  // Código que estava no campo antes de começar a escrever (o gravado ou o último escolhido).
  const anterior = useRef(valor)
  const lista = useRef<HTMLUListElement>(null)

  useEffect(() => {
    const t = setTimeout(() => setAtrasado(valor.trim()), 250)
    return () => clearTimeout(t)
  }, [valor])
  useEffect(() => {
    const fora = (e: MouseEvent) => {
      if (caixa.current && !caixa.current.contains(e.target as Node)) setAberto(false)
    }
    document.addEventListener('mousedown', fora)
    return () => document.removeEventListener('mousedown', fora)
  }, [])

  const procurar = aberto && pesquisavel(atrasado)
  const { data = [], isFetching } = useQuery({
    queryKey: ['codigos-postais', 'pesquisa', atrasado],
    queryFn: () => procurarCodigosPostais(atrasado),
    enabled: procurar,
    staleTime: 60_000,
  })
  // Sem resultados: a lista dos CTT foi carregada nesta instalação? (D-82: o Administrador carrega-a.)
  const semResultados = procurar && !isFetching && data.length === 0
  const estado = useQuery({
    queryKey: ['codigos-postais', 'estado'],
    queryFn: codigosPostaisApi.estado,
    enabled: semResultados,
    staleTime: 60_000,
  })
  const listaVazia = estado.data?.total === 0

  // A lista abre por baixo do campo: se o campo estiver no fundo do ecrã (atrás da barra «Guardar»), a página
  // desliza para a mostrar.
  useEffect(() => {
    if (procurar && data.length) lista.current?.scrollIntoView?.({ block: 'nearest' })
  }, [procurar, data.length])

  function escolher(cp: CodigoPostalCtt) {
    const antes = anterior.current.trim()
    aoEscolher(cp, /^\d{4}-\d{3}$/.test(antes) && antes !== cp.codigo)
    anterior.current = cp.codigo
    setAberto(false)
  }
  function teclas(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setAberto(true)
      setAtivo((a) => Math.min(a + 1, data.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setAtivo((a) => Math.max(a - 1, 0))
    } else if (e.key === 'Enter' && aberto && data[ativo]) {
      e.preventDefault()
      escolher(data[ativo])
    } else if (e.key === 'Escape') {
      setAberto(false)
    }
  }
  const erros = erro ? (Array.isArray(erro) ? erro : [erro]) : []

  return (
    <div className={`campo seletor ${erros.length ? 'com-erro' : ''}`} ref={caixa}>
      <label htmlFor={id}>{rotulo}</label>
      <input
        id={id}
        role="combobox"
        aria-expanded={aberto && procurar}
        aria-controls={`${id}-lista`}
        aria-autocomplete="list"
        autoComplete="off"
        inputMode="text"
        placeholder="0000-000, rua ou localidade"
        value={valor}
        onChange={(e) => {
          aoMudar(e.target.value)
          setAberto(true)
          setAtivo(0)
        }}
        onFocus={() => {
          anterior.current = valor
          setAberto(true)
        }}
        onKeyDown={teclas}
      />
      {procurar && (
        <ul id={`${id}-lista`} ref={lista} role="listbox" className="seletor-lista">
          {data.map((cp, i) => (
            <li
              key={`${cp.codigo}|${cp.rua}`}
              role="option"
              aria-selected={i === ativo}
              className={i === ativo ? 'ativa' : ''}
              onMouseDown={(e) => {
                e.preventDefault()
                escolher(cp)
              }}
            >
              <strong>
                {cp.codigo} {cp.designacao}
              </strong>
              <small>
                {' '}
                {[cp.rua || cp.arruamentos, cp.localidade, `${cp.concelho.nome} (${cp.distrito.nome})`]
                  .filter(Boolean)
                  .join(' · ')}
              </small>
            </li>
          ))}
          {semResultados && listaVazia && (
            <li className="sem-resultados">
              A lista de códigos postais dos CTT ainda não foi carregada neste CRM.{' '}
              {estado.data?.pode_importar
                ? 'Carregue-a em Configurações → Códigos postais.'
                : 'Peça ao Administrador para a carregar.'}{' '}
              Entretanto, escreva o código e escolha o distrito e o concelho à mão.
            </li>
          )}
          {semResultados && !listaVazia && (
            <li className="sem-resultados">Sem resultados. Confirme o código ou escreva a rua ou a localidade.</li>
          )}
          {isFetching && data.length === 0 && <li className="sem-resultados">A procurar…</li>}
        </ul>
      )}
      {erros.length > 0 ? (
        <small className="campo-erro" role="alert">
          {erros.join(' ')}
        </small>
      ) : (
        <small className="campo-ajuda">Escreva o código, a rua ou a localidade e escolha da lista.</small>
      )}
    </div>
  )
}
