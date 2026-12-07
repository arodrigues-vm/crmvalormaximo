import { formatarEuros } from '../../../componentes/formatar'

const NOME_MES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']

/** «2026-11» → «nov 26». */
export const nomeMes = (m: string) => `${NOME_MES[Number(m.slice(5, 7)) - 1]} ${m.slice(2, 4)}`

export const euros = (v: string | null | undefined) => (v ? (formatarEuros(v) ?? '—') : '—')

export const numero = (v: number | string | null | undefined) =>
  v === null || v === undefined || v === '' ? '—' : Number(v).toLocaleString('pt-PT')

/** Euros sem cêntimos (preço por m²): «2533» → «2 533 €». */
export const eurosInteiros = (v: string | null | undefined) =>
  v ? `${Math.round(Number(v)).toLocaleString('pt-PT')} €` : '—'
