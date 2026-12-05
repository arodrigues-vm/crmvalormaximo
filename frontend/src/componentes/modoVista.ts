export type Modo = 'lista' | 'quadro'

/** Vista escolhida (parâmetro «modo» do endereço); sem quadro, «quadro» volta a «lista». */
export function modoVista(params: URLSearchParams, comQuadro = true): Modo {
  const m = params.get('modo')
  return m === 'quadro' && comQuadro ? m : 'lista'
}
