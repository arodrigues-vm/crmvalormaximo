import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Fragment, useState, type ReactNode } from 'react'

import type { ErroApi } from '../../api/cliente'
import { Bloco } from '../../componentes/Bloco'
import { Dialogo } from '../../componentes/Dialogo'
import { momentoPt } from '../../componentes/formatar'
import { NOMES_CAMPOS, opcoesAngariacao, type Base, type Passo, type Recurso } from './api'

/** Texto com os campos variáveis ({proprietario}, {zona}…) destacados (preenchidos na Fase B, no Contactar). */
export function TextoCampos({ texto }: { texto: string }) {
  const { data } = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 300_000 })
  const partes = texto.split(/(\{[a-zA-Z0-9]+\})/g)
  return (
    <>
      {partes.map((p, i) => {
        const m = /^\{([a-zA-Z0-9]+)\}$/.exec(p)
        if (!m) return <Fragment key={i}>{p}</Fragment>
        const nome = data?.campos_variaveis[m[1]] ?? m[1]
        return (
          <span key={i} className="campo-variavel" title={`Preenchido com: ${nome}`}>
            [{nome}]
          </span>
        )
      })}
    </>
  )
}

/** Aviso das técnicas «não recomendadas» (D-60 h): à vista, com riscos e alternativa; o uso decide-se caso a caso. */
export function AvisoNaoRecomendado({ cuidado, alternativa }: { cuidado?: string; alternativa?: string }) {
  return (
    <div className="aviso-perigo" role="note">
      <p>
        <strong>Não recomendado — use só caso a caso, com consciência dos riscos.</strong> O CRM nunca o sugere sozinho.
      </p>
      {cuidado && (
        <p>
          <strong>Riscos:</strong> {cuidado}
        </p>
      )}
      {alternativa && (
        <p>
          <strong>Alternativa honesta:</strong> {alternativa}
        </p>
      )}
    </div>
  )
}

function mover<T>(l: T[], i: number, j: number): T[] {
  if (j < 0 || j >= l.length) return l
  const n = [...l]
  ;[n[i], n[j]] = [n[j], n[i]]
  return n
}

function BotoesLinha({
  lista,
  i,
  aoMudar,
  nome,
}: {
  lista: unknown[]
  i: number
  aoMudar: (l: never[]) => void
  nome: string
}) {
  return (
    <span className="botoes-ordem">
      <button
        type="button"
        aria-label={`Subir ${nome} ${i + 1}`}
        onClick={() => aoMudar(mover(lista, i, i - 1) as never[])}
      >
        ↑
      </button>
      <button
        type="button"
        aria-label={`Descer ${nome} ${i + 1}`}
        onClick={() => aoMudar(mover(lista, i, i + 1) as never[])}
      >
        ↓
      </button>
      <button
        type="button"
        aria-label={`Tirar ${nome} ${i + 1}`}
        onClick={() => aoMudar(lista.filter((_, j) => j !== i) as never[])}
      >
        ✕
      </button>
    </span>
  )
}

/** Lista de textos editável (passos, pontos-chave, opções…): acrescentar, tirar e mudar a ordem. */
export function EditorTextos({
  rotulo,
  valores,
  aoMudar,
  nome = 'linha',
  linhas = 2,
}: {
  rotulo: string
  valores: string[]
  aoMudar: (v: string[]) => void
  nome?: string
  linhas?: number
}) {
  return (
    <fieldset className="editor-lista largo">
      <legend>{rotulo}</legend>
      <ol>
        {valores.map((t, i) => (
          <li key={i}>
            <textarea
              aria-label={`${rotulo} ${i + 1}`}
              rows={linhas}
              value={t}
              onChange={(e) => aoMudar(valores.map((x, j) => (j === i ? e.target.value : x)))}
            />
            <BotoesLinha lista={valores} i={i} aoMudar={aoMudar} nome={nome} />
          </li>
        ))}
      </ol>
      <button type="button" className="botao-secundario" onClick={() => aoMudar([...valores, ''])}>
        + Acrescentar {nome}
      </button>
    </fieldset>
  )
}

/** Passos de um guião: falas (o que diz) e notas (orientações). */
export function EditorPassos({ valores, aoMudar }: { valores: Passo[]; aoMudar: (v: Passo[]) => void }) {
  return (
    <fieldset className="editor-lista largo">
      <legend>Passos da conversa</legend>
      <p className="ajuda">
        Use {'{proprietario}'}, {'{zona}'}, {'{meuNome}'}… para o CRM preencher com os dados.
      </p>
      <ol>
        {valores.map((p, i) => (
          <li key={i} className={`passo-${p.tipo}`}>
            <select
              aria-label={`Tipo do passo ${i + 1}`}
              value={p.tipo}
              onChange={(e) =>
                aoMudar(valores.map((x, j) => (j === i ? { ...x, tipo: e.target.value as Passo['tipo'] } : x)))
              }
            >
              <option value="fala">Fala</option>
              <option value="nota">Nota</option>
            </select>
            <textarea
              aria-label={`Texto do passo ${i + 1}`}
              rows={3}
              value={p.texto}
              onChange={(e) => aoMudar(valores.map((x, j) => (j === i ? { ...x, texto: e.target.value } : x)))}
            />
            <BotoesLinha lista={valores} i={i} aoMudar={aoMudar} nome="passo" />
          </li>
        ))}
      </ol>
      <button
        type="button"
        className="botao-secundario"
        onClick={() => aoMudar([...valores, { tipo: 'fala', texto: '' }])}
      >
        + Acrescentar passo
      </button>
    </fieldset>
  )
}

/** Versões anteriores: ver quem mudou o quê, ver o texto de uma versão e voltar a ela; repor o original. */
export function HistoricoConteudo<T extends Base>({
  api,
  obj,
  chave,
  mostrar,
}: {
  api: Recurso<T>
  obj: T
  chave: string
  mostrar: (v: T) => ReactNode
}) {
  const qc = useQueryClient()
  const [ver, setVer] = useState<number | null>(null)
  const hist = useQuery({
    queryKey: ['angariacao', chave, obj.id, 'historico', obj.versao],
    queryFn: () => api.historico(obj.id),
  })
  const versao = useQuery({
    queryKey: ['angariacao', chave, obj.id, 'versao', ver],
    queryFn: () => api.versao(obj.id, ver!),
    enabled: ver !== null,
  })
  const depois = () => {
    qc.invalidateQueries({ queryKey: ['angariacao', chave] })
    setVer(null)
  }
  const reporVersao = useMutation({ mutationFn: (hid: number) => api.reporVersao(obj.id, hid), onSuccess: depois })
  const reporOriginal = useMutation({ mutationFn: () => api.reporOriginal(obj.id), onSuccess: depois })
  const erro = (reporVersao.error ?? reporOriginal.error) as ErroApi | null
  return (
    <Bloco titulo="Versões" abertoInicial={false}>
      {() => (
        <>
          {obj.acoes.editar && obj.tem_original && (
            <button
              className="botao-secundario"
              onClick={() => {
                if (window.confirm('Repor o texto original importado? A versão atual fica no histórico.'))
                  reporOriginal.mutate()
              }}
            >
              Repor original
            </button>
          )}
          {erro && <p className="erro">{erro.message}</p>}
          <ul className="lista-relacoes">
            {(hist.data ?? []).map((h, i) => (
              <li key={h.id}>
                <span>
                  Versão {h.versao} · {momentoPt(h.momento)} · {h.utilizador}
                </span>
                <small className="ajuda">
                  {h.tipo === 'criação'
                    ? 'criação'
                    : h.campos.map((c) => NOMES_CAMPOS[c] ?? c).join(', ') || 'sem alterações de texto'}
                </small>
                {i > 0 && (
                  <button className="ligacao-botao" onClick={() => setVer(h.id)}>
                    Ver esta versão
                  </button>
                )}
              </li>
            ))}
          </ul>
          {ver !== null && (
            <Dialogo
              titulo="Versão anterior"
              aberto
              aoFechar={() => setVer(null)}
              acoes={
                <>
                  <button className="botao-secundario" onClick={() => setVer(null)}>
                    Fechar
                  </button>
                  {obj.acoes.editar && (
                    <button
                      className="botao-principal"
                      disabled={reporVersao.isPending}
                      onClick={() => reporVersao.mutate(ver)}
                    >
                      Voltar a esta versão
                    </button>
                  )}
                </>
              }
            >
              {versao.data ? mostrar(versao.data) : <p className="ajuda">A carregar…</p>}
            </Dialogo>
          )}
        </>
      )}
    </Bloco>
  )
}
