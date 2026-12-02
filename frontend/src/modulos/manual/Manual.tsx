import { useQuery } from '@tanstack/react-query'
import { useEffect, type MouseEvent } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'

import { converterManual } from './converter'

const CAPITULO_VALIDO = /^[A-Za-z0-9-]+$/

async function lerCapitulo(capitulo: string): Promise<string> {
  const r = await fetch(`/manual/${capitulo}.md`)
  const texto = r.ok ? await r.text() : ''
  // Sem o ficheiro, o servidor devolve a página da aplicação (HTML) em vez do capítulo.
  if (!r.ok || /^\s*<!doctype html/i.test(texto)) throw new Error('em falta')
  return texto
}

/** Manual de utilizador dentro da aplicação (/ajuda e /ajuda/<capítulo>), lido de documentacao/manual. */
export function Manual() {
  const { capitulo = 'README' } = useParams()
  const { hash } = useLocation()
  const navegar = useNavigate()
  const valido = CAPITULO_VALIDO.test(capitulo)
  const { data, isLoading, isError } = useQuery({
    queryKey: ['manual', capitulo],
    queryFn: () => lerCapitulo(capitulo),
    enabled: valido,
    staleTime: 600_000,
    retry: false,
  })

  useEffect(() => {
    if (!data) return
    const alvo = hash ? document.getElementById(decodeURIComponent(hash.slice(1))) : null
    if (alvo) alvo.scrollIntoView?.()
    else document.documentElement.scrollTop = 0
  }, [data, hash])

  // As ligações entre capítulos navegam dentro da aplicação, sem recarregar a página.
  const aoClicar = (ev: MouseEvent<HTMLElement>) => {
    const a = (ev.target as HTMLElement).closest('a')
    const href = a?.getAttribute('href')
    if (!href) return
    if (href.startsWith('/ajuda')) {
      ev.preventDefault()
      navegar(href)
    } else if (href.startsWith('#')) {
      ev.preventDefault()
      navegar({ hash: href })
    }
  }

  return (
    <div className="pagina-lista">
      {capitulo !== 'README' && (
        <p>
          <Link to="/ajuda">← Índice do manual</Link>
        </p>
      )}
      {!valido || isError ? (
        <p role="alert">Este capítulo do manual não está disponível.</p>
      ) : isLoading || !data ? (
        <p className="a-carregar">A carregar…</p>
      ) : (
        <article
          className="bloco manual"
          onClick={aoClicar}
          dangerouslySetInnerHTML={{ __html: converterManual(data) }}
        />
      )}
    </div>
  )
}
