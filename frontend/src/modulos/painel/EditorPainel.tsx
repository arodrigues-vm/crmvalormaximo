import { useState } from 'react'

import type { Disposicao, WidgetPref } from './api'
import { mover, type useEditorPainel } from './estadoEditor'

type Editor = ReturnType<typeof useEditorPainel>

/** Lista dos quadros (ligar, nome, largura, altura, ordem) e dos contadores. */
export function EditorPainel({ d, editor }: { d: Disposicao; editor: Editor }) {
  const { widgets, setWidgets, contadores, setContadores } = editor
  const [arrastar, setArrastar] = useState<number | null>(null)
  const nomes = Object.fromEntries(d.contadores_disponiveis.map((c) => [c.chave, c.nome]))
  const mudar = (i: number, novo: Partial<WidgetPref>) =>
    setWidgets(widgets.map((x, j) => (j === i ? { ...x, ...novo } : x)))
  // As cores de cada contador guardam-se no quadro «Contadores».
  const fundosContadores = widgets.find((w) => w.chave === 'contadores')?.fundos ?? {}
  const mudarFundoContador = (chave: string, fundo: string) =>
    setWidgets(
      widgets.map((w) => {
        if (w.chave !== 'contadores') return w
        const fundos = { ...(w.fundos ?? {}) }
        if (fundo === 'normal') delete fundos[chave]
        else fundos[chave] = fundo
        return { ...w, fundos }
      }),
    )
  return (
    <>
      <h3>Quadros</h3>
      <ol className="lista-ordenavel">
        {widgets.map((w, i) => (
          <li
            key={w.chave}
            draggable
            onDragStart={() => setArrastar(i)}
            onDragOver={(e) => e.preventDefault()}
            onDrop={() => {
              if (arrastar !== null) setWidgets(mover(widgets, arrastar, i))
              setArrastar(null)
            }}
          >
            <label className="caixa">
              <input type="checkbox" checked={w.ativo} onChange={(e) => mudar(i, { ativo: e.target.checked })} />
              {w.nome}
            </label>
            <input
              aria-label={`Nome do quadro ${w.nome}`}
              placeholder={w.nome}
              maxLength={60}
              value={w.titulo}
              onChange={(e) => mudar(i, { titulo: e.target.value })}
            />
            <select
              aria-label={`Largura de ${w.nome}`}
              value={w.largura ?? '1/3'}
              onChange={(e) => mudar(i, { largura: e.target.value })}
            >
              {d.larguras.map((o) => (
                <option key={o.valor} value={o.valor}>
                  {o.nome}
                </option>
              ))}
            </select>
            <select
              aria-label={`Altura de ${w.nome}`}
              value={w.altura ?? 'auto'}
              onChange={(e) => mudar(i, { altura: e.target.value })}
            >
              {d.alturas.map((o) => (
                <option key={o.valor} value={o.valor}>
                  Altura: {o.nome.toLowerCase()}
                </option>
              ))}
            </select>
            <select
              aria-label={`Fundo de ${w.nome}`}
              value={w.fundo ?? 'normal'}
              onChange={(e) => mudar(i, { fundo: e.target.value })}
            >
              <OpcoesFundo fundos={d.fundos} prefixo="Fundo" />
            </select>
            <select
              aria-label={`Fundo dos campos de ${w.nome}`}
              value={w.fundo_campos ?? 'normal'}
              onChange={(e) => mudar(i, { fundo_campos: e.target.value })}
            >
              <OpcoesFundo fundos={d.fundos} prefixo="Campos" />
            </select>
            <span className="botoes-ordem">
              <button type="button" aria-label={`Subir ${w.nome}`} onClick={() => setWidgets(mover(widgets, i, i - 1))}>
                ↑
              </button>
              <button
                type="button"
                aria-label={`Descer ${w.nome}`}
                onClick={() => setWidgets(mover(widgets, i, i + 1))}
              >
                ↓
              </button>
            </span>
          </li>
        ))}
      </ol>
      <h3>Contadores</h3>
      <ol className="lista-ordenavel">
        {contadores.map((c, i) => (
          <li key={c.chave}>
            <label className="caixa">
              <input
                type="checkbox"
                checked={c.ativo}
                onChange={(e) =>
                  setContadores(contadores.map((x, j) => (j === i ? { ...x, ativo: e.target.checked } : x)))
                }
              />
              {nomes[c.chave]}
            </label>
            <select
              aria-label={`Fundo do contador ${nomes[c.chave]}`}
              value={fundosContadores[c.chave] ?? 'normal'}
              onChange={(e) => mudarFundoContador(c.chave, e.target.value)}
            >
              <OpcoesFundo fundos={d.fundos} prefixo="Fundo" />
            </select>
            <span className="botoes-ordem">
              <button
                type="button"
                aria-label={`Subir ${nomes[c.chave]}`}
                onClick={() => setContadores(mover(contadores, i, i - 1))}
              >
                ↑
              </button>
              <button
                type="button"
                aria-label={`Descer ${nomes[c.chave]}`}
                onClick={() => setContadores(mover(contadores, i, i + 1))}
              >
                ↓
              </button>
            </span>
          </li>
        ))}
      </ol>
    </>
  )
}

/** As cores em dois grupos (tons suaves e tons fortes) para a lista longa se ler bem (D-75). */
function OpcoesFundo({ fundos, prefixo }: { fundos: Disposicao['fundos']; prefixo: string }) {
  const opcao = (o: Disposicao['fundos'][number]) => (
    <option key={o.valor} value={o.valor}>
      {prefixo}: {o.nome.toLowerCase()}
    </option>
  )
  const normal = fundos.filter((o) => o.valor === 'normal')
  const suaves = fundos.filter((o) => o.valor !== 'normal' && !o.forte)
  const fortes = fundos.filter((o) => o.forte)
  return (
    <>
      {normal.map(opcao)}
      {suaves.length > 0 && <optgroup label="Tons suaves">{suaves.map(opcao)}</optgroup>}
      {fortes.length > 0 && <optgroup label="Tons fortes">{fortes.map(opcao)}</optgroup>}
    </>
  )
}
