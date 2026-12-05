import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type DragEvent, type ReactNode } from 'react'
import { Link } from 'react-router-dom'

import { ErroApi, pedido } from '../api/cliente'
import type { Modo } from './modoVista'

/**
 * Vistas Lista e Quadro (F2-04, Q11, D-66, D-68: sem Cartões), iguais em todos os módulos com etapas.
 * O Quadro pede ao servidor os mesmos registos (mesmos filtros e
 * permissões) e mudar de coluna grava o registo normalmente (com a versão), passando pelas mesmas validações.
 */
export type { Modo }

export function AlternarVista({
  modo,
  aoMudar,
  comQuadro = true,
}: {
  modo: Modo
  aoMudar: (m: Modo) => void
  comQuadro?: boolean
}) {
  const vistas: [Modo, string][] = [
    ['lista', 'Lista'],
    ...(comQuadro ? ([['quadro', 'Quadro']] as [Modo, string][]) : []),
  ]
  return (
    <div className="alternar-vista" role="group" aria-label="Vista">
      {vistas.map(([v, n]) => (
        <button
          key={v}
          type="button"
          aria-pressed={modo === v}
          className={modo === v ? 'botao-principal' : 'botao-secundario'}
          onClick={() => aoMudar(v)}
        >
          {n}
        </button>
      ))}
    </div>
  )
}

export interface DadosCartao {
  caminho: string
  titulo: ReactNode
  /** Texto do título para leitores de ecrã e para o «Mover para». */
  nome: string
  linhas?: ReactNode[]
  etiqueta?: { texto: string; tipo: string } | null
}

function Cartao({ c, extra }: { c: DadosCartao; extra?: ReactNode }) {
  return (
    <article className="cartao-tarefa">
      <Link to={c.caminho} className="cartao-titulo">
        {c.titulo}
      </Link>
      {c.linhas
        ?.filter((l) => l !== null && l !== undefined && l !== '' && l !== false)
        .map((l, i) => (
          <p key={i} className={i === 0 ? '' : 'ajuda'}>
            {l}
          </p>
        ))}
      {c.etiqueta && (
        <p className="cartao-rodape">
          <span className={`etiqueta etiqueta-${c.etiqueta.tipo}`}>{c.etiqueta.texto}</span>
        </p>
      )}
      {extra}
    </article>
  )
}

type Coluna = { id: number; nome: string; categoria?: string }
type ExtraQuadro = { id: number; quadro_coluna: number | null; versao: number; quadro_editavel: boolean }
interface RespostaQuadro<T> {
  total: number
  limite: number
  campo: string
  editavel: boolean
  /** D-68: campos por que se pode agrupar (mais de um = escolha no quadro). */
  agrupamentos?: { valor: string; nome: string }[]
  /** D-68: quando definida, mover não grava logo: abre a ação própria do módulo (ex.: «Mudar estado»). */
  acao?: string | null
  colunas: Coluna[]
  registos: (T & ExtraQuadro)[]
}

/** Quadro (Kanban): uma coluna por valor da lista configurável; arrasta-se o cartão ou usa-se «Mover para». */
export function QuadroRegistos<T extends { id: number }>({
  chave,
  base,
  consulta,
  cartao,
  soLeitura,
  aoPedirMover,
}: {
  /** Primeira chave das consultas do módulo (ex.: 'oportunidades'), para recarregar depois de mover. */
  chave: string
  /** Ex.: /api/oportunidades/ */
  base: string
  consulta: Record<string, string>
  cartao: (x: T) => DadosCartao
  /** Explicação mostrada quando o estado não se muda no quadro. */
  soLeitura?: string
  /** Mover por uma ação própria (o servidor indica `acao`): o módulo abre a confirmação. */
  aoPedirMover?: (r: T & ExtraQuadro, para: Coluna) => void
}) {
  const qc = useQueryClient()
  const [agrupar, setAgrupar] = useState(consulta.agrupar ?? '')
  const filtro: Record<string, string> = { ...consulta, ...(agrupar ? { agrupar } : {}) }
  delete filtro.page
  delete filtro.modo
  if (!agrupar) delete filtro.agrupar
  const quadro = useQuery({
    queryKey: [chave, 'quadro', filtro],
    queryFn: () => pedido<RespostaQuadro<T>>(`${base}quadro/?${new URLSearchParams(filtro)}`),
  })
  const [sobre, setSobre] = useState<number | null>(null)
  const mover = useMutation({
    mutationFn: ({ r, para }: { r: T & ExtraQuadro; para: Coluna }) =>
      pedido(`${base}${r.id}/`, {
        method: 'PATCH',
        json: { [quadro.data?.campo ?? 'estado']: para.id, versao: r.versao },
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: [chave] }),
    onError: () => qc.invalidateQueries({ queryKey: [chave, 'quadro'] }),
  })
  if (quadro.isLoading) return <p className="a-carregar">A carregar…</p>
  if (!quadro.data) return <p className="erro">Não foi possível carregar o quadro.</p>
  const d = quadro.data
  const conhecidas = new Set(d.colunas.map((c) => c.id))
  const outros = d.registos.filter((r) => r.quadro_coluna === null || !conhecidas.has(r.quadro_coluna))
  const colunas: (Coluna & { fixa?: boolean })[] = [
    ...d.colunas,
    ...(outros.length ? [{ id: -1, nome: 'Sem valor ou valor desativado', fixa: true }] : []),
  ]
  const porAcao = !!d.acao
  const podeMover = (r: T & ExtraQuadro) =>
    d.editavel && r.quadro_editavel && !mover.isPending && (!porAcao || !!aoPedirMover)
  const pedir = (r: T & ExtraQuadro, para: Coluna & { fixa?: boolean }) => {
    if (para.fixa || r.quadro_coluna === para.id || !podeMover(r)) return
    if (porAcao) aoPedirMover?.(r, para)
    else mover.mutate({ r, para })
  }
  const largar = (e: DragEvent, para: Coluna & { fixa?: boolean }) => {
    e.preventDefault()
    setSobre(null)
    const r = d.registos.find((x) => String(x.id) === e.dataTransfer.getData('text/plain'))
    if (r) pedir(r, para)
  }
  const erro =
    mover.error instanceof ErroApi
      ? Object.values(mover.error.campos).flat().join(' ') || mover.error.message
      : mover.error
        ? 'Não foi possível mudar.'
        : null
  return (
    <>
      {erro && (
        <p className="erro" role="alert">
          {erro}
        </p>
      )}
      {(d.agrupamentos?.length ?? 0) > 1 && (
        <div className="barra-lista">
          <label className="agrupar-por">
            Agrupar por{' '}
            <select value={d.campo} onChange={(e) => setAgrupar(e.target.value)}>
              {d.agrupamentos!.map((a) => (
                <option key={a.valor} value={a.valor}>
                  {a.nome}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {(soLeitura || !d.editavel) && <p className="ajuda">{soLeitura}</p>}
      {porAcao && aoPedirMover && (
        <p className="ajuda">Ao mudar um cartão de coluna, abre-se a confirmação com as datas e os efeitos.</p>
      )}
      {d.total > d.registos.length && (
        <p className="aviso">
          O quadro mostra {d.registos.length} de {d.total} registos. Use a pesquisa e os filtros para ver os restantes.
        </p>
      )}
      <div className="quadro" role="list" aria-label="Quadro">
        {colunas.map((col) => {
          const lista = col.fixa ? outros : d.registos.filter((r) => r.quadro_coluna === col.id)
          return (
            <section
              key={col.id}
              role="listitem"
              aria-label={col.nome}
              className={`quadro-coluna${sobre === col.id ? ' sobre' : ''}`}
              onDragOver={(e) => {
                if (col.fixa || !d.editavel) return
                e.preventDefault()
                setSobre(col.id)
              }}
              onDragLeave={() => setSobre(null)}
              onDrop={(e) => largar(e, col)}
            >
              <h3>
                {col.nome} <span className="ajuda">({lista.length})</span>
              </h3>
              {lista.map((r) => {
                const c = cartao(r)
                return (
                  <div
                    key={r.id}
                    draggable={podeMover(r)}
                    onDragStart={(e) => e.dataTransfer.setData('text/plain', String(r.id))}
                  >
                    <Cartao
                      c={{ ...c, etiqueta: null }}
                      extra={
                        podeMover(r) && (
                          <select
                            className="mover-para"
                            aria-label={`Mover «${c.nome}» para`}
                            value=""
                            onChange={(e) => {
                              const para = d.colunas.find((x) => String(x.id) === e.target.value)
                              if (para) pedir(r, para)
                            }}
                          >
                            <option value="">Mover para…</option>
                            {d.colunas
                              .filter((x) => x.id !== r.quadro_coluna)
                              .map((x) => (
                                <option key={x.id} value={x.id}>
                                  {x.nome}
                                </option>
                              ))}
                          </select>
                        )
                      }
                    />
                  </div>
                )
              })}
            </section>
          )
        })}
      </div>
      <p className="ajuda">
        As colunas são os valores da lista configurável (Configurações → Listas de valores): mude aí os nomes, a ordem
        ou desative valores.
      </p>
    </>
  )
}
