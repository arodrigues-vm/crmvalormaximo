import { useEffect, useState } from 'react'

import { textoCp } from './camposLista'
import type { CampoPersonalizadoDef } from './disposicao'

/*
 * Campos acrescentados pelo Administrador nas listas (D-67): colunas («Mostrar como coluna na lista») e filtros
 * («Usar nos filtros»). O servidor manda os valores já em texto (`campos_lista`) e aplica os filtros, com as
 * mesmas permissões da lista; aqui só se desenha.
 */

export function CabecalhosCp({ campos }: { campos: CampoPersonalizadoDef[] }) {
  return (
    <>
      {campos.map((c) => (
        <th key={c.chave}>{c.nome}</th>
      ))}
    </>
  )
}

export function CelulasCp({ campos, linha }: { campos: CampoPersonalizadoDef[]; linha: unknown }) {
  const valores = (linha as { campos_lista?: Record<string, string | null> }).campos_lista ?? {}
  return (
    <>
      {campos.map((c) => (
        <td key={c.chave} data-rotulo={c.nome}>
          {textoCp(c, valores[c.chave])}
        </td>
      ))}
    </>
  )
}

/** Caixa de texto que só atualiza o filtro quando se para de escrever. */
function FiltroTexto({ rotulo, valor, aoMudar }: { rotulo: string; valor: string; aoMudar: (v: string) => void }) {
  const [texto, setTexto] = useState(valor)
  useEffect(() => {
    const t = setTimeout(() => {
      if (texto !== valor) aoMudar(texto)
    }, 400)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [texto])
  return (
    <input
      type="search"
      aria-label={rotulo}
      placeholder={rotulo}
      value={texto}
      onChange={(e) => setTexto(e.target.value)}
      className="filtro-curto"
    />
  )
}

/** Filtros pelos campos acrescentados, para pôr na barra da lista. */
export function FiltrosCp({
  campos,
  params,
  mudar,
}: {
  campos: CampoPersonalizadoDef[]
  params: URLSearchParams
  mudar: (novos: Record<string, string>) => void
}) {
  if (campos.length === 0) return null
  const muda = (k: string, v: string) => mudar({ [k]: v, page: '' })
  return (
    <>
      {campos.map((c) => {
        const k = c.chave
        const valor = params.get(k) ?? ''
        if (c.tipo === 'lista' || c.tipo === 'lista_multipla')
          return (
            <select key={k} aria-label={c.nome} value={valor} onChange={(e) => muda(k, e.target.value)}>
              <option value="">{c.nome}: todos</option>
              {c.opcoes
                .filter((o) => o.ativo || String(o.id) === valor)
                .map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.nome}
                  </option>
                ))}
            </select>
          )
        if (c.tipo === 'sim_nao')
          return (
            <select key={k} aria-label={c.nome} value={valor} onChange={(e) => muda(k, e.target.value)}>
              <option value="">{c.nome}: todos</option>
              <option value="sim">{c.nome}: Sim</option>
              <option value="nao">{c.nome}: Não</option>
            </select>
          )
        if (['inteiro', 'decimal', 'moeda', 'data'].includes(c.tipo)) {
          const data = c.tipo === 'data'
          const sufixo = c.tipo === 'moeda' ? ' (€)' : ''
          return (
            <span key={k} className="filtro-intervalo">
              {(['de', 'ate'] as const).map((lim) => (
                <input
                  key={lim}
                  type={data ? 'date' : 'text'}
                  inputMode={data ? undefined : 'decimal'}
                  aria-label={`${c.nome} ${lim === 'de' ? 'desde' : 'até'}${sufixo}`}
                  placeholder={`${c.nome} ${lim === 'de' ? 'desde' : 'até'}${sufixo}`}
                  value={params.get(`${k}__${lim}`) ?? ''}
                  onChange={(e) => muda(`${k}__${lim}`, e.target.value)}
                  className="filtro-curto"
                />
              ))}
            </span>
          )
        }
        return <FiltroTexto key={k} rotulo={c.nome} valor={valor} aoMudar={(v) => muda(k, v)} />
      })}
    </>
  )
}

/**
 * Os mesmos campos «Mostrar como coluna na lista», para listas que não são tabelas (cartões dos guiões e
 * objeções, acontecimentos da Agenda, reuniões): uma linha «Nome: valor». Só aparecem os que têm valor.
 */
export function ValoresCp({ campos, linha }: { campos: CampoPersonalizadoDef[]; linha: unknown }) {
  const valores = (linha as { campos_lista?: Record<string, string | null> }).campos_lista ?? {}
  const com = campos.filter(
    (c) => valores[c.chave] !== null && valores[c.chave] !== undefined && valores[c.chave] !== '',
  )
  if (com.length === 0) return null
  return (
    <span className="valores-cp">
      {com.map((c) => (
        <span key={c.chave}>
          <span className="valores-cp-nome">{c.nome}:</span> {textoCp(c, valores[c.chave])}
        </span>
      ))}
    </span>
  )
}
