import { useRef, useState } from 'react'

import { descarregar, ErroApi } from '../api/cliente'
import { useSessao } from '../app/sessao'

export const FORMATOS = [
  ['xlsx', 'Excel'],
  ['csv', 'CSV'],
  ['pdf', 'PDF'],
] as const

/** «Exportar» de uma lista, com os filtros que estão escolhidos (D-58). O servidor volta a verificar a permissão
 * de exportar e só inclui os registos a que a pessoa tem acesso. */
export function BotaoExportar({
  caminho,
  consulta,
  modulo,
}: {
  /** Base da API da lista, ex.: «/api/imoveis/». */
  caminho: string
  consulta: Record<string, string>
  /** Módulo de permissões (para mostrar o botão só a quem pode exportar). */
  modulo: string | string[]
}) {
  const { pode } = useSessao()
  const menu = useRef<HTMLDetailsElement>(null)
  const [aDescarregar, setADescarregar] = useState(false)
  const [erro, setErro] = useState('')
  const modulos = Array.isArray(modulo) ? modulo : [modulo]
  if (!modulos.some((m) => pode(m, 'exportar'))) return null
  async function exportar(formato: string) {
    menu.current?.removeAttribute('open')
    setErro('')
    setADescarregar(true)
    const p = new URLSearchParams({ ...consulta, formato })
    p.delete('page')
    try {
      await descarregar(`${caminho}exportar/?${p}`)
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não foi possível exportar.')
    } finally {
      setADescarregar(false)
    }
  }
  return (
    <span className="exportar">
      <details ref={menu} className="menu-exportar">
        <summary className="botao-secundario" aria-busy={aDescarregar}>
          {aDescarregar ? 'A preparar…' : 'Exportar'}
        </summary>
        <div className="menu-exportar-opcoes" role="menu">
          {FORMATOS.map(([f, n]) => (
            <button key={f} type="button" role="menuitem" onClick={() => exportar(f)}>
              {n}
            </button>
          ))}
        </div>
      </details>
      {erro && (
        <span className="erro" role="alert">
          {erro}
        </span>
      )}
    </span>
  )
}
