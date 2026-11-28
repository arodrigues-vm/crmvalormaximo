import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { CampoAreaTexto, CampoCaixa, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import {
  opcoesAngariacao,
  perguntasApi,
  simulacoesApi,
  type Escolha,
  type Final,
  type No,
  type PerguntaTreino,
  type SimulacaoTreino,
  erroTexto,
} from './api'
import { EditorTextos, HistoricoConteudo, TextoCampos } from './comum'

const RESULTADO: Record<Final['resultado'], string> = {
  bom: 'Bom resultado',
  intermedio: 'Resultado intermédio',
  mau: 'A melhorar',
}

export function Treino() {
  const [vista, setVista] = useState<'perguntas' | 'simulacoes'>('perguntas')
  return (
    <>
      <div className="separadores" role="tablist">
        {(
          [
            ['perguntas', 'Perguntas'],
            ['simulacoes', 'Simulações de conversa'],
          ] as const
        ).map(([v, n]) => (
          <button
            key={v}
            role="tab"
            aria-selected={vista === v}
            className={vista === v ? 'ativo' : ''}
            onClick={() => setVista(v)}
          >
            {n}
          </button>
        ))}
      </div>
      {vista === 'perguntas' ? <Perguntas /> : <Simulacoes />}
    </>
  )
}

function Perguntas() {
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const editor = !!opcoes.data?.pode_editar
  const { data = [] } = useQuery({
    queryKey: ['angariacao', 'perguntas', editor],
    queryFn: () => perguntasApi.listar(editor ? { inativos: '1' } : {}),
  })
  const [respostas, setRespostas] = useState<Record<number, number>>({})
  const [edicao, setEdicao] = useState<Partial<PerguntaTreino> | null>(null)
  const certas = data.filter((q) => respostas[q.id] === q.certa).length
  return (
    <>
      <p className="ajuda">
        Respondidas: {Object.keys(respostas).length} de {data.length} · certas: {certas}
      </p>
      <div className="botoes-linha">
        <button className="botao-secundario" onClick={() => setRespostas({})}>
          Recomeçar
        </button>
        {opcoes.data?.pode_criar && (
          <button
            className="botao-principal"
            onClick={() =>
              setEdicao({
                situacao: '',
                opcoes: ['', ''],
                certa: 0,
                explicacao: '',
                fonte: '',
                ativo: true,
                ordem: data.length,
              })
            }
          >
            Nova pergunta
          </button>
        )}
      </div>
      {data.map((q, n) => {
        const r = respostas[q.id]
        return (
          <section key={q.id} className="quadro-painel pergunta-treino">
            <h3>
              {n + 1}. {q.situacao} {!q.ativo && <span className="etiqueta etiqueta-neutra">Desativada</span>}
              {q.acoes.editar && (
                <button className="ligacao-botao" onClick={() => setEdicao(q)}>
                  Editar
                </button>
              )}
            </h3>
            <ul className="opcoes-treino">
              {q.opcoes.map((o, i) => (
                <li key={i}>
                  <button
                    type="button"
                    disabled={r !== undefined}
                    className={
                      r === undefined
                        ? 'botao-secundario'
                        : i === q.certa
                          ? 'opcao-certa'
                          : i === r
                            ? 'opcao-errada'
                            : 'botao-secundario'
                    }
                    onClick={() => setRespostas({ ...respostas, [q.id]: i })}
                  >
                    {o}
                  </button>
                </li>
              ))}
            </ul>
            {r !== undefined && (
              <p className={r === q.certa ? 'aviso-sucesso' : 'aviso'} role="status">
                <strong>{r === q.certa ? 'Certo.' : 'Não é a melhor opção.'}</strong> {q.explicacao}
              </p>
            )}
          </section>
        )
      })}
      {edicao && <DialogoPergunta inicial={edicao} aoFechar={() => setEdicao(null)} />}
    </>
  )
}

function DialogoPergunta({ inicial, aoFechar }: { inicial: Partial<PerguntaTreino>; aoFechar: () => void }) {
  const qc = useQueryClient()
  const [q, setQ] = useState(inicial)
  const opcoes = q.opcoes ?? []
  const gravar = useMutation({
    mutationFn: () => {
      const corpo = {
        situacao: q.situacao,
        opcoes,
        certa: q.certa,
        explicacao: q.explicacao,
        fonte: q.fonte,
        ativo: q.ativo,
        ordem: q.ordem,
      }
      return q.id ? perguntasApi.atualizar(q.id, { ...corpo, versao: q.versao! }) : perguntasApi.criar(corpo)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['angariacao', 'perguntas'] })
      aoFechar()
    },
  })
  return (
    <Dialogo
      titulo={q.id ? 'Editar pergunta' : 'Nova pergunta'}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" disabled={gravar.isPending} onClick={() => gravar.mutate()}>
            Guardar
          </button>
        </>
      }
    >
      <CampoAreaTexto
        rotulo="Situação"
        value={q.situacao ?? ''}
        onChange={(e) => setQ({ ...q, situacao: e.target.value })}
      />
      <EditorTextos
        rotulo="Opções"
        nome="opção"
        valores={opcoes}
        aoMudar={(x) => setQ({ ...q, opcoes: x, certa: Math.min(q.certa ?? 0, Math.max(x.length - 1, 0)) })}
      />
      <CampoSelecao
        rotulo="Opção certa"
        value={q.certa ?? 0}
        onChange={(e) => setQ({ ...q, certa: Number(e.target.value) })}
        opcoes={opcoes.map((o, i) => ({ valor: i, nome: `${i + 1}. ${o.slice(0, 60)}` }))}
      />
      <CampoAreaTexto
        rotulo="Explicação"
        value={q.explicacao ?? ''}
        onChange={(e) => setQ({ ...q, explicacao: e.target.value })}
      />
      <div className="grelha-campos">
        <CampoTexto rotulo="Fonte" value={q.fonte ?? ''} onChange={(e) => setQ({ ...q, fonte: e.target.value })} />
        <CampoCaixa
          rotulo="Ativa"
          checked={q.ativo ?? true}
          onChange={(e) => setQ({ ...q, ativo: e.target.checked })}
        />
      </div>
      {erroTexto(gravar.error) && <p className="erro">{erroTexto(gravar.error)}</p>}
      {q.id && (
        <HistoricoConteudo
          api={perguntasApi}
          obj={q as PerguntaTreino}
          chave="perguntas"
          mostrar={(v) => <p>{v.situacao}</p>}
        />
      )}
    </Dialogo>
  )
}

function Simulacoes() {
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const editor = !!opcoes.data?.pode_editar
  const { data = [] } = useQuery({
    queryKey: ['angariacao', 'simulacoes', editor],
    queryFn: () => simulacoesApi.listar(editor ? { inativos: '1' } : {}),
  })
  const [aJogar, setAJogar] = useState<SimulacaoTreino | null>(null)
  if (aJogar) return <Jogar s={aJogar} aoSair={() => setAJogar(null)} />
  return (
    <>
      {opcoes.data?.pode_criar && (
        <div className="botoes-linha">
          <Link className="botao-principal" to="/angariacao/treino/simulacoes/nova">
            Nova simulação
          </Link>
        </div>
      )}
      <ul className="lista-cartoes">
        {data.map((s) => (
          <li key={s.id}>
            <strong>{s.titulo}</strong> {!s.ativo && <span className="etiqueta etiqueta-neutra">Desativada</span>}
            <span>{s.introducao}</span>
            <span className="botoes-linha">
              <button className="botao-principal" onClick={() => setAJogar(s)}>
                Começar
              </button>
              {s.acoes.editar && (
                <Link className="botao-secundario" to={`/angariacao/treino/simulacoes/${s.id}/editar`}>
                  Editar
                </Link>
              )}
            </span>
          </li>
        ))}
      </ul>
    </>
  )
}

function Jogar({ s, aoSair }: { s: SimulacaoTreino; aoSair: () => void }) {
  const [atual, setAtual] = useState(s.inicio)
  const [pontos, setPontos] = useState(0)
  const [maximo, setMaximo] = useState(0)
  const [ultimo, setUltimo] = useState<Escolha | null>(null)
  const no = s.nos[atual]
  const fim = s.finais[atual]
  return (
    <section className="quadro-painel simulacao">
      <h2>{s.titulo}</h2>
      <p className="ajuda">{s.introducao}</p>
      {ultimo && (
        <p className={ultimo.pontos === 2 ? 'aviso-sucesso' : 'aviso'} role="status">
          {ultimo.comentario}
        </p>
      )}
      {no && (
        <>
          <p className="fala-proprietario">
            <strong>Proprietário:</strong> {no.proprietario}
          </p>
          <ul className="opcoes-treino">
            {no.escolhas.map((e, i) => (
              <li key={i}>
                <button
                  className="botao-secundario"
                  onClick={() => {
                    setPontos(pontos + e.pontos)
                    setMaximo(maximo + 2)
                    setUltimo(e)
                    setAtual(e.seguinte)
                  }}
                >
                  <TextoCampos texto={e.texto} />
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {fim && (
        <div className={fim.resultado === 'bom' ? 'aviso-sucesso' : 'aviso'} role="status">
          <p>
            <strong>{RESULTADO[fim.resultado]}</strong> · {pontos} de {maximo} pontos
          </p>
          <p>{fim.texto}</p>
        </div>
      )}
      <div className="botoes-linha">
        <button
          className="botao-secundario"
          onClick={() => {
            setAtual(s.inicio)
            setPontos(0)
            setMaximo(0)
            setUltimo(null)
          }}
        >
          Recomeçar
        </button>
        <button className="botao-secundario" onClick={aoSair}>
          Voltar às simulações
        </button>
      </div>
    </section>
  )
}

export function SimulacaoNova() {
  return (
    <EditorSimulacao
      inicial={{
        titulo: '',
        introducao: '',
        inicio: 'p1',
        nos: { p1: { proprietario: '', escolhas: [] } },
        finais: { fim1: { resultado: 'bom', texto: '' } },
        ativo: true,
        ordem: 0,
      }}
    />
  )
}

export function SimulacaoEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({
    queryKey: ['angariacao', 'simulacoes', 'uma', id],
    queryFn: () => simulacoesApi.obter(id),
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data?.acoes.editar) return <p className="aviso">Não tem permissão para alterar esta simulação.</p>
  return <EditorSimulacao key={data.versao} inicial={data} />
}

function novoNome(prefixo: string, existentes: string[]) {
  let i = 1
  while (existentes.includes(`${prefixo}${i}`)) i++
  return `${prefixo}${i}`
}

/** Editor da simulação em árvore: passos (fala do proprietário + escolhas) e finais. Sem código nem JSON. */
function EditorSimulacao({ inicial }: { inicial: Partial<SimulacaoTreino> }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const [s, setS] = useState(inicial)
  const nos = s.nos ?? {}
  const finais = s.finais ?? {}
  const destinos = [
    ...Object.keys(nos).map((k) => ({ valor: k, nome: `Passo ${k}` })),
    ...Object.entries(finais).map(([k, f]) => ({ valor: k, nome: `Final ${k} (${RESULTADO[f.resultado]})` })),
  ]
  const mudarNo = (k: string, n: No) => setS({ ...s, nos: { ...nos, [k]: n } })
  const mudarEscolha = (k: string, i: number, e: Partial<Escolha>) =>
    mudarNo(k, { ...nos[k], escolhas: nos[k].escolhas.map((x, j) => (j === i ? { ...x, ...e } : x)) })
  const gravar = useMutation({
    mutationFn: () => {
      const corpo = {
        titulo: s.titulo,
        introducao: s.introducao,
        inicio: s.inicio,
        nos,
        finais,
        ativo: s.ativo,
        ordem: s.ordem,
      }
      return s.id ? simulacoesApi.atualizar(s.id, { ...corpo, versao: s.versao! }) : simulacoesApi.criar(corpo)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['angariacao', 'simulacoes'] })
      navegar('/angariacao/treino')
    },
  })
  return (
    <div className="ficha ficha-edicao">
      <h2 className="ficha-titulo">{s.id ? 'Editar simulação' : 'Nova simulação'}</h2>
      <div className="grelha-campos">
        <CampoTexto
          rotulo="Título"
          largo
          value={s.titulo ?? ''}
          onChange={(e) => setS({ ...s, titulo: e.target.value })}
        />
        <CampoAreaTexto
          rotulo="Introdução"
          value={s.introducao ?? ''}
          onChange={(e) => setS({ ...s, introducao: e.target.value })}
        />
        <CampoSelecao
          rotulo="Passo inicial"
          value={s.inicio}
          onChange={(e) => setS({ ...s, inicio: e.target.value })}
          opcoes={Object.keys(nos).map((k) => ({ valor: k, nome: `Passo ${k}` }))}
        />
        <CampoCaixa
          rotulo="Ativa"
          checked={s.ativo ?? true}
          onChange={(e) => setS({ ...s, ativo: e.target.checked })}
        />
      </div>
      {Object.entries(nos).map(([k, n]) => (
        <section key={k} className="quadro-painel">
          <h3>
            Passo {k}{' '}
            {k !== s.inicio && (
              <button
                className="ligacao-botao"
                onClick={() => {
                  const rest = { ...nos }
                  delete rest[k]
                  setS({ ...s, nos: rest })
                }}
              >
                Tirar passo
              </button>
            )}
          </h3>
          <CampoAreaTexto
            rotulo={`O que diz o proprietário (passo ${k})`}
            value={n.proprietario}
            onChange={(e) => mudarNo(k, { ...n, proprietario: e.target.value })}
          />
          {n.escolhas.map((e, i) => (
            <div key={i} className="escolha-editar">
              <CampoAreaTexto
                rotulo={`Resposta ${i + 1} do consultor`}
                value={e.texto}
                onChange={(ev) => mudarEscolha(k, i, { texto: ev.target.value })}
              />
              <div className="grelha-campos">
                <CampoSelecao
                  rotulo="Pontos"
                  value={e.pontos}
                  onChange={(ev) => mudarEscolha(k, i, { pontos: Number(ev.target.value) as Escolha['pontos'] })}
                  opcoes={[
                    { valor: 2, nome: '2 — muito bem' },
                    { valor: 1, nome: '1 — aceitável' },
                    { valor: 0, nome: '0 — a evitar' },
                  ]}
                />
                <CampoSelecao
                  rotulo="Leva a"
                  value={e.seguinte}
                  onChange={(ev) => mudarEscolha(k, i, { seguinte: ev.target.value })}
                  opcoes={destinos}
                />
              </div>
              <CampoAreaTexto
                rotulo="Comentário (aparece depois de escolher)"
                value={e.comentario}
                onChange={(ev) => mudarEscolha(k, i, { comentario: ev.target.value })}
              />
              <button
                className="ligacao-botao"
                onClick={() => mudarNo(k, { ...n, escolhas: n.escolhas.filter((_, j) => j !== i) })}
              >
                Tirar resposta
              </button>
            </div>
          ))}
          <button
            className="botao-secundario"
            onClick={() =>
              mudarNo(k, {
                ...n,
                escolhas: [
                  ...n.escolhas,
                  { texto: '', pontos: 1, comentario: '', seguinte: Object.keys(finais)[0] ?? k },
                ],
              })
            }
          >
            + Acrescentar resposta
          </button>
        </section>
      ))}
      <button
        className="botao-secundario"
        onClick={() =>
          setS({ ...s, nos: { ...nos, [novoNome('p', Object.keys(nos))]: { proprietario: '', escolhas: [] } } })
        }
      >
        + Acrescentar passo
      </button>
      <section className="quadro-painel">
        <h3>Finais</h3>
        {Object.entries(finais).map(([k, f]) => (
          <div key={k} className="grelha-campos">
            <CampoSelecao
              rotulo={`Final ${k}`}
              value={f.resultado}
              onChange={(e) =>
                setS({ ...s, finais: { ...finais, [k]: { ...f, resultado: e.target.value as Final['resultado'] } } })
              }
              opcoes={Object.entries(RESULTADO).map(([valor, nome]) => ({ valor, nome }))}
            />
            <CampoAreaTexto
              rotulo={`Texto do final ${k}`}
              value={f.texto}
              onChange={(e) => setS({ ...s, finais: { ...finais, [k]: { ...f, texto: e.target.value } } })}
            />
          </div>
        ))}
        <button
          className="botao-secundario"
          onClick={() =>
            setS({
              ...s,
              finais: { ...finais, [novoNome('fim', Object.keys(finais))]: { resultado: 'intermedio', texto: '' } },
            })
          }
        >
          + Acrescentar final
        </button>
      </section>
      {erroTexto(gravar.error) && (
        <p className="erro" role="alert">
          {erroTexto(gravar.error)}
        </p>
      )}
      <div className="barra-gravar">
        <button className="botao-secundario" onClick={() => navegar('/angariacao/treino')}>
          Cancelar
        </button>
        <button className="botao-principal" disabled={gravar.isPending} onClick={() => gravar.mutate()}>
          Guardar
        </button>
      </div>
      {s.id && (
        <HistoricoConteudo
          api={simulacoesApi}
          obj={s as SimulacaoTreino}
          chave="simulacoes"
          mostrar={(v) => (
            <p>
              {v.titulo}: {Object.keys(v.nos).length} passos
            </p>
          )}
        />
      )}
    </div>
  )
}
