import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { obterSaude } from '../api/cliente'
import { useSessao } from '../app/sessao'
import { Dialogo } from '../componentes/Dialogo'
import { dataPt } from '../componentes/formatar'
import {
  painelApi,
  periodoRapido,
  type Contador,
  type DadosWidget,
  type Disposicao,
  type Item,
  type Metricas,
  type WidgetPref,
} from '../modulos/painel/api'
import { ResumoFinanceiro } from '../modulos/painel/ResumoFinanceiro'

function EstadoSistema() {
  const { data, isLoading, isError } = useQuery({ queryKey: ['saude'], queryFn: obterSaude })
  let estado = 'A verificar…'
  if (isError) estado = 'Servidor indisponível'
  else if (data) estado = data.estado === 'ok' ? 'Operacional' : 'Base de dados indisponível'
  return (
    <p className="rodape-estado ajuda">
      Estado do sistema: <span data-testid="estado-sistema">{isLoading ? 'A verificar…' : estado}</span>
      {data && ` · ${data.ambiente}`}
    </p>
  )
}

function Contadores({ lista }: { lista: Contador[] }) {
  if (!lista.length) return null
  return (
    <div className="contadores">
      {lista.map((c) => (
        <Link key={c.nome} to={c.caminho} className="contador">
          <strong>{c.n}</strong>
          <span>{c.nome}</span>
        </Link>
      ))}
    </div>
  )
}

function horaDe(i: Item) {
  if (i.hora) return i.hora
  if (i.inicio) return new Date(i.inicio).toLocaleTimeString('pt-PT', { hour: '2-digit', minute: '2-digit' })
  return ''
}

function Itens({ itens, vazio }: { itens: Item[]; vazio: string }) {
  if (!itens.length) return <p className="ajuda">{vazio}</p>
  return (
    <ul className="lista-quadro">
      {itens.map((i, n) => (
        <li key={`${i.caminho}-${n}`}>
          <Link to={i.caminho}>{i.titulo}</Link>
          <span className="ajuda">
            {[i.data ? dataPt(i.data) : '', horaDe(i), i.detalhe].filter(Boolean).join(' · ')}
          </span>
        </li>
      ))}
    </ul>
  )
}

const VAZIO: Record<string, string> = {
  o_meu_dia: 'Nada marcado para hoje.',
  tarefas: 'Sem tarefas por fazer.',
  agenda: 'Nada nos próximos 7 dias.',
  cmi_a_expirar: 'Nenhum contrato perto do fim.',
  visitas_futuras: 'Sem visitas marcadas.',
  leads: 'Todas as oportunidades abertas têm contacto recente.',
}

function ResumoQuadro() {
  const [tipo, setTipo] = useState<'mes' | 'ano' | '12meses'>('ano')
  const p = periodoRapido(tipo)
  const { data, isError } = useQuery({
    queryKey: ['painel', 'widget', 'resumo_financeiro', p],
    queryFn: () => painelApi.widget<Metricas>('resumo_financeiro', p),
  })
  return (
    <>
      <div className="botoes-periodo" role="group" aria-label="Período">
        {(
          [
            ['mes', 'Este mês'],
            ['ano', 'Este ano'],
            ['12meses', 'Últimos 12 meses'],
          ] as const
        ).map(([v, n]) => (
          <button key={v} type="button" className={tipo === v ? 'ativo' : ''} onClick={() => setTipo(v)}>
            {n}
          </button>
        ))}
      </div>
      {isError && <p className="erro">Não foi possível carregar.</p>}
      {data && <ResumoFinanceiro m={data} />}
      <Link to="/estatisticas" className="ajuda">
        Ver estatísticas completas
      </Link>
    </>
  )
}

function ConteudoQuadro({ chave }: { chave: string }) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['painel', 'widget', chave],
    queryFn: () => painelApi.widget<DadosWidget>(chave),
  })
  if (isLoading) return <p className="ajuda">A carregar…</p>
  if (isError || !data) return <p className="erro">Não foi possível carregar.</p>
  if (chave === 'alertas') {
    const itens = (data.itens ?? []) as Contador[]
    return itens.length ? <Contadores lista={itens} /> : <p className="ajuda">Sem alertas. Tudo em dia.</p>
  }
  if (chave === 'contadores') {
    const l = data.contadores ?? []
    return l.length ? <Contadores lista={l} /> : <p className="ajuda">Escolha os contadores em «Personalizar».</p>
  }
  return (
    <>
      <Contadores lista={data.contadores ?? []} />
      {data.itens && <Itens itens={data.itens as Item[]} vazio={VAZIO[chave] ?? 'Sem dados.'} />}
    </>
  )
}

function Quadro({ w }: { w: WidgetPref }) {
  return (
    <section className={`quadro-painel quadro-${w.chave}`} aria-label={w.titulo || w.nome}>
      <h2>{w.titulo || w.nome}</h2>
      {w.chave === 'resumo_financeiro' ? <ResumoQuadro /> : <ConteudoQuadro chave={w.chave} />}
    </section>
  )
}

function mover<T>(lista: T[], de: number, para: number): T[] {
  if (para < 0 || para >= lista.length) return lista
  const nova = [...lista]
  const [x] = nova.splice(de, 1)
  nova.splice(para, 0, x)
  return nova
}

function Personalizar({ d, aoFechar }: { d: Disposicao; aoFechar: () => void }) {
  const qc = useQueryClient()
  const [widgets, setWidgets] = useState<WidgetPref[]>(d.widgets)
  const nomes = Object.fromEntries(d.contadores_disponiveis.map((c) => [c.chave, c.nome]))
  const [contadores, setContadores] = useState<{ chave: string; ativo: boolean }[]>([
    ...d.contadores.map((chave) => ({ chave, ativo: true })),
    ...d.contadores_disponiveis
      .filter((c) => !d.contadores.includes(c.chave))
      .map((c) => ({ chave: c.chave, ativo: false })),
  ])
  const [arrastar, setArrastar] = useState<number | null>(null)
  const [erro, setErro] = useState('')

  const depois = (r: Disposicao) => {
    qc.setQueryData(['painel', 'disposicao'], r)
    qc.invalidateQueries({ queryKey: ['painel', 'widget'] })
    aoFechar()
  }
  const guardar = useMutation({
    mutationFn: () =>
      painelApi.guardar({
        widgets: widgets.map(({ chave, ativo, titulo }) => ({ chave, ativo, titulo })),
        contadores: contadores.filter((c) => c.ativo).map((c) => c.chave),
      }),
    onSuccess: depois,
    onError: (e: Error) => setErro(e.message),
  })
  const repor = useMutation({ mutationFn: painelApi.repor, onSuccess: depois })

  return (
    <Dialogo
      titulo="Personalizar o meu Dashboard"
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button
            type="button"
            className="botao-secundario"
            onClick={() => {
              if (window.confirm('Repor o Dashboard inicial? As suas escolhas deixam de se aplicar.')) repor.mutate()
            }}
          >
            Repor o inicial
          </button>
          <button type="button" className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button
            type="button"
            className="botao-principal"
            onClick={() => guardar.mutate()}
            disabled={guardar.isPending}
          >
            Guardar
          </button>
        </>
      }
    >
      <p className="ajuda">
        Ligue ou desligue cada quadro, mude-lhe o nome e a ordem (arraste ou use as setas). Só vê os dados a que tem
        acesso.
      </p>
      {erro && <p className="erro">{erro}</p>}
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
              <input
                type="checkbox"
                checked={w.ativo}
                onChange={(e) => setWidgets(widgets.map((x, j) => (j === i ? { ...x, ativo: e.target.checked } : x)))}
              />
              {w.nome}
            </label>
            <input
              aria-label={`Nome do quadro ${w.nome}`}
              placeholder={w.nome}
              maxLength={60}
              value={w.titulo}
              onChange={(e) => setWidgets(widgets.map((x, j) => (j === i ? { ...x, titulo: e.target.value } : x)))}
            />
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
    </Dialogo>
  )
}

export function Dashboard() {
  const { pode, utilizador } = useSessao()
  const [editar, setEditar] = useState(false)
  const permitido = pode('dashboard')
  const { data, isError } = useQuery({
    queryKey: ['painel', 'disposicao'],
    queryFn: painelApi.disposicao,
    enabled: permitido,
  })
  const ativos = (data?.widgets ?? []).filter((w) => w.ativo)
  return (
    <div className="painel">
      <div className="cabecalho-pagina">
        <div>
          <p className="saudacao">Olá, {utilizador?.nome?.split(' ')[0] ?? ''}</p>
          <p className="assinatura">Mais valor para o seu futuro</p>
        </div>
        {data && (
          <button type="button" className="botao-secundario" onClick={() => setEditar(true)}>
            Personalizar
          </button>
        )}
      </div>
      {!permitido && <p className="ajuda">Não tem acesso ao Dashboard. Use o menu para abrir os módulos.</p>}
      {isError && <p className="erro">Não foi possível carregar o Dashboard.</p>}
      {data && !ativos.length && <p className="ajuda">Todos os quadros estão desligados. Use «Personalizar».</p>}
      <div className="grelha-painel">
        {ativos.map((w) => (
          <Quadro key={w.chave} w={w} />
        ))}
      </div>
      {editar && data && <Personalizar d={data} aoFechar={() => setEditar(false)} />}
      <EstadoSistema />
    </div>
  )
}
