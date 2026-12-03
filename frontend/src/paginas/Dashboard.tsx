import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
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
import { EditorPainel } from '../modulos/painel/EditorPainel'
import { preferencia, useEditorPainel } from '../modulos/painel/estadoEditor'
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

function Contadores({ lista, fundos = {} }: { lista: Contador[]; fundos?: Record<string, string> }) {
  if (!lista.length) return null
  return (
    <div className="contadores">
      {lista.map((c) => (
        <Link
          key={c.nome}
          to={c.caminho}
          className={`contador${c.chave && fundos[c.chave] ? ` fundo-${fundos[c.chave]}` : ''}`}
        >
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

function ConteudoQuadro({ chave, fundos }: { chave: string; fundos?: Record<string, string> }) {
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
    return l.length ? (
      <Contadores lista={l} fundos={fundos} />
    ) : (
      <p className="ajuda">Escolha os contadores em «Personalizar».</p>
    )
  }
  return (
    <>
      <Contadores lista={data.contadores ?? []} />
      {data.itens && <Itens itens={data.itens as Item[]} vazio={VAZIO[chave] ?? 'Sem dados.'} />}
    </>
  )
}

const LARGURAS = ['1/4', '1/3', '1/2', '2/3', '3/4', '1']

/** Classe CSS da largura e da altura de um quadro (ex.: «largura-1-2 altura-media»). */
function classesTamanho(w: WidgetPref): string {
  return (
    `largura-${(w.largura ?? '1/3').replace('/', '-')} altura-${w.altura ?? 'auto'}` +
    ` fundo-${w.fundo ?? 'normal'} campos-${w.fundo_campos ?? 'normal'}`
  )
}

function Quadro({ w, arrumar }: { w: WidgetPref; arrumar?: ReactNode }) {
  return (
    <section className={`quadro-painel quadro-${w.chave} ${classesTamanho(w)}`} aria-label={w.titulo || w.nome}>
      {arrumar}
      <h2>{w.titulo || w.nome}</h2>
      <div className="quadro-conteudo">
        {w.chave === 'resumo_financeiro' ? <ResumoQuadro /> : <ConteudoQuadro chave={w.chave} fundos={w.fundos} />}
      </div>
    </section>
  )
}

function Personalizar({ d, aoFechar }: { d: Disposicao; aoFechar: () => void }) {
  const qc = useQueryClient()
  const editor = useEditorPainel(d)
  const [erro, setErro] = useState('')

  const depois = (r: Disposicao) => {
    qc.setQueryData(['painel', 'disposicao'], r)
    qc.invalidateQueries({ queryKey: ['painel', 'widget'] })
    aoFechar()
  }
  const guardar = useMutation({
    mutationFn: () => painelApi.guardar(editor.escolha()),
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
        Ligue ou desligue cada quadro, mude-lhe o nome, a largura, a altura, as cores de fundo e a ordem (arraste ou use
        as setas). No telemóvel os quadros ocupam sempre a largura toda. Só vê os dados a que tem acesso.
      </p>
      {erro && <p className="erro">{erro}</p>}
      <EditorPainel d={d} editor={editor} />
    </Dialogo>
  )
}

/** Botões do modo «Arrumar», em cada quadro: largura e posição, com o resultado à vista. */
function BotoesArrumar({
  w,
  i,
  total,
  mudar,
}: {
  w: WidgetPref
  i: number
  total: number
  mudar: (i: number, novo: Partial<WidgetPref> | 'antes' | 'depois') => void
}) {
  const n = LARGURAS.indexOf(w.largura ?? '1/3')
  const nome = w.titulo || w.nome
  return (
    <div className="arrumar-quadro" role="group" aria-label={`Arrumar ${nome}`}>
      <button type="button" aria-label={`Mover ${nome} para trás`} disabled={i === 0} onClick={() => mudar(i, 'antes')}>
        ←
      </button>
      <button
        type="button"
        aria-label={`Mais estreito: ${nome}`}
        disabled={n <= 0}
        onClick={() => mudar(i, { largura: LARGURAS[n - 1] })}
      >
        −
      </button>
      <span className="ajuda">{w.largura === '1' ? 'toda' : w.largura}</span>
      <button
        type="button"
        aria-label={`Mais largo: ${nome}`}
        disabled={n >= LARGURAS.length - 1}
        onClick={() => mudar(i, { largura: LARGURAS[n + 1] })}
      >
        +
      </button>
      <button
        type="button"
        aria-label={`Mover ${nome} para a frente`}
        disabled={i === total - 1}
        onClick={() => mudar(i, 'depois')}
      >
        →
      </button>
    </div>
  )
}

export function Dashboard() {
  const { pode, utilizador } = useSessao()
  const qc = useQueryClient()
  const [editar, setEditar] = useState(false)
  const [arrumar, setArrumar] = useState<WidgetPref[] | null>(null)
  const [erro, setErro] = useState('')
  const permitido = pode('dashboard')
  const { data, isError } = useQuery({
    queryKey: ['painel', 'disposicao'],
    queryFn: painelApi.disposicao,
    enabled: permitido,
  })
  const gravarArrumacao = useMutation({
    mutationFn: (widgets: WidgetPref[]) => painelApi.guardar({ widgets, contadores: data?.contadores ?? [] }),
    onSuccess: (r) => {
      qc.setQueryData(['painel', 'disposicao'], r)
      setArrumar(null)
      setErro('')
    },
    onError: (e: Error) => setErro(e.message),
  })
  const reporPerfil = useMutation({
    mutationFn: painelApi.repor,
    onSuccess: (r) => {
      qc.setQueryData(['painel', 'disposicao'], r)
      qc.invalidateQueries({ queryKey: ['painel', 'widget'] })
    },
  })
  const todos = arrumar ?? data?.widgets ?? []
  const ativos = todos.filter((w) => w.ativo)
  // No modo «Arrumar», mover troca o quadro com o quadro ligado vizinho (os desligados ficam onde estão).
  const mudar = (i: number, novo: Partial<WidgetPref> | 'antes' | 'depois') => {
    if (!arrumar) return
    const alvo = ativos[i]
    const de = arrumar.indexOf(alvo)
    if (novo === 'antes' || novo === 'depois') {
      const vizinho = ativos[novo === 'antes' ? i - 1 : i + 1]
      if (!vizinho) return
      const para = arrumar.indexOf(vizinho)
      const n = [...arrumar]
      ;[n[de], n[para]] = [n[para], n[de]]
      setArrumar(n)
    } else setArrumar(arrumar.map((w, j) => (j === de ? { ...w, ...novo } : w)))
  }
  return (
    <div className="painel">
      <div className="cabecalho-pagina">
        <div>
          <p className="saudacao">Olá, {utilizador?.nome?.split(' ')[0] ?? ''}</p>
          <p className="assinatura">Mais valor para o seu futuro</p>
        </div>
        {data && !arrumar && (
          <div className="ficha-acoes">
            <button type="button" className="botao-secundario" onClick={() => setArrumar(data.widgets)}>
              Arrumar
            </button>
            <button type="button" className="botao-secundario" onClick={() => setEditar(true)}>
              Personalizar
            </button>
          </div>
        )}
        {arrumar && (
          <div className="ficha-acoes">
            <button type="button" className="botao-secundario" onClick={() => setArrumar(null)}>
              Cancelar
            </button>
            <button
              type="button"
              className="botao-principal"
              disabled={gravarArrumacao.isPending}
              onClick={() => gravarArrumacao.mutate(arrumar.map(preferencia))}
            >
              Guardar arrumação
            </button>
          </div>
        )}
      </div>
      {arrumar && (
        <p className="ajuda ajuda-arrumar">
          Use − e + para estreitar ou alargar cada quadro, e ← → para o mudar de lugar. A altura e o resto escolhem-se
          em «Personalizar».
        </p>
      )}
      {erro && <p className="erro">{erro}</p>}
      {data?.origem === 'pessoal' && data.perfil_definido && !arrumar && (
        <p className="ajuda aviso-pessoais">
          Está a ver o seu Dashboard pessoal. O Administrador definiu um Dashboard para o seu perfil.{' '}
          <button
            type="button"
            className="botao-ligacao"
            disabled={reporPerfil.isPending}
            onClick={() => {
              if (window.confirm('Passar a usar o Dashboard do seu perfil? As suas escolhas deixam de se aplicar.'))
                reporPerfil.mutate()
            }}
          >
            Usar o do meu perfil
          </button>
        </p>
      )}
      {!permitido && <p className="ajuda">Não tem acesso ao Dashboard. Use o menu para abrir os módulos.</p>}
      {isError && <p className="erro">Não foi possível carregar o Dashboard.</p>}
      {data && !ativos.length && <p className="ajuda">Todos os quadros estão desligados. Use «Personalizar».</p>}
      <div className={`grelha-painel${arrumar ? ' a-arrumar' : ''}`}>
        {ativos.map((w, i) => (
          <Quadro
            key={w.chave}
            w={w}
            arrumar={arrumar ? <BotoesArrumar w={w} i={i} total={ativos.length} mudar={mudar} /> : undefined}
          />
        ))}
      </div>
      {editar && data && <Personalizar d={data} aoFechar={() => setEditar(false)} />}
      <EstadoSistema />
    </div>
  )
}
