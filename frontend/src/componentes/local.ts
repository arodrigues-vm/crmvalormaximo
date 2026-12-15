import type { CodigoPostalCtt } from './codigosPostais'

/** Localização administrativa (D-83): o concelho é o que conta; a freguesia é opcional. */
export interface Local {
  distrito: number | null
  concelho: number | null
  freguesia: number | null
}

/** Como o servidor devolve a localização de um registo (`localizacao`). */
export interface LocalizacaoServidor {
  distrito: string
  distrito_id: number
  concelho: string
  concelho_id: number
  freguesia: string | null
  freguesia_id: number | null
  codigo: string
}

export const localVazio: Local = { distrito: null, concelho: null, freguesia: null }

export const localDoRegisto = (l?: LocalizacaoServidor | null): Local =>
  l ? { distrito: l.distrito_id, concelho: l.concelho_id, freguesia: l.freguesia_id } : localVazio

/** «Freguesia, Concelho, Distrito» (sem a freguesia, se não estiver indicada). */
export const textoLocalizacao = (l?: LocalizacaoServidor | null) =>
  l ? [l.freguesia, l.concelho, l.distrito].filter(Boolean).join(', ') : ''

/** Ao escolher um código postal dos CTT: distrito e concelho ficam escolhidos; a freguesia só fica se for do mesmo concelho. */
export function localDoCodigoPostal(atual: Local, cp: CodigoPostalCtt): Local {
  return {
    distrito: cp.distrito.id,
    concelho: cp.concelho.id,
    freguesia: cp.concelho.id === atual.concelho ? atual.freguesia : null,
  }
}
