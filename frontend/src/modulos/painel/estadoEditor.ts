import { useState } from 'react'

import type { Disposicao, EscolhaPainel, WidgetPref } from './api'

/** Só o que se grava de cada quadro (sem o nome e a descrição do catálogo). */
export function preferencia({
  chave,
  ativo,
  titulo,
  largura,
  altura,
  fundo,
  fundo_campos,
  fundos,
}: WidgetPref): WidgetPref {
  return { chave, ativo, titulo, largura, altura, fundo, fundo_campos, fundos }
}

export function mover<T>(lista: T[], de: number, para: number): T[] {
  if (para < 0 || para >= lista.length) return lista
  const nova = [...lista]
  const [x] = nova.splice(de, 1)
  nova.splice(para, 0, x)
  return nova
}

function listaContadores(d: Disposicao): { chave: string; ativo: boolean }[] {
  return [
    ...d.contadores.map((chave) => ({ chave, ativo: true })),
    ...d.contadores_disponiveis
      .filter((c) => !d.contadores.includes(c.chave))
      .map((c) => ({ chave: c.chave, ativo: false })),
  ]
}

/** Estado do editor (quadros e contadores), partilhado pelo «Personalizar» e pelo Dashboard por perfil. */
export function useEditorPainel(d: Disposicao) {
  const [widgets, setWidgets] = useState<WidgetPref[]>(d.widgets)
  const [contadores, setContadores] = useState(() => listaContadores(d))
  /** Volta a partir de outra disposição (ex.: depois de «Repor de origem»). */
  const reiniciar = (n: Disposicao) => {
    setWidgets(n.widgets)
    setContadores(listaContadores(n))
  }
  const escolha = (): EscolhaPainel => ({
    widgets: widgets.map(preferencia),
    contadores: contadores.filter((c) => c.ativo).map((c) => c.chave),
  })
  return { widgets, setWidgets, contadores, setContadores, escolha, reiniciar }
}
