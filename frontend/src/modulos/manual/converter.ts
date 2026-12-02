import DOMPurify from 'dompurify'
import { marked } from 'marked'

/** Identificador de título ao estilo do GitHub (para as ligações «capítulo.md#secção» do manual). */
export function ancora(texto: string): string {
  return texto
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s_-]/gu, '')
    .replace(/\s/g, '-')
}

/** Converte o texto do manual em HTML seguro, com as ligações e imagens apontadas para dentro da aplicação. */
export function converterManual(md: string): string {
  const html = DOMPurify.sanitize(marked.parse(md, { async: false }))
  const doc = new DOMParser().parseFromString(`<div>${html}</div>`, 'text/html')
  const raiz = doc.body.firstElementChild!
  const usados = new Map<string, number>()
  raiz.querySelectorAll('h1, h2, h3, h4, h5, h6').forEach((h) => {
    const base = ancora(h.textContent ?? '')
    const n = usados.get(base) ?? 0
    usados.set(base, n + 1)
    h.id = n ? `${base}-${n}` : base
  })
  raiz.querySelectorAll('a[href]').forEach((a) => {
    const href = a.getAttribute('href')!
    const m = href.match(/^(?:\.\/)?([A-Za-z0-9-]+)\.md(#.*)?$/)
    if (m) a.setAttribute('href', m[1] === 'README' ? `/ajuda${m[2] ?? ''}` : `/ajuda/${m[1]}${m[2] ?? ''}`)
    else if (/^https?:/.test(href)) {
      a.setAttribute('target', '_blank')
      a.setAttribute('rel', 'noopener noreferrer')
    }
  })
  raiz.querySelectorAll('img[src]').forEach((img) => {
    const src = img.getAttribute('src')!
    if (!/^(https?:|\/)/.test(src)) img.setAttribute('src', `/manual/${src.replace(/^\.\//, '')}`)
    img.setAttribute('loading', 'lazy')
  })
  return raiz.innerHTML
}
