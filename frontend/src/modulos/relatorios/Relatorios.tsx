import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { FORMATOS } from '../../componentes/BotaoExportar'
import { CampoMultiplo, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { dataPt, formatarEuros, momentoPt } from '../../componentes/formatar'
import { equipaApi } from '../equipa/api'
import { relatoriosApi, type ColunaRel, type Definicao, type EcraRel, type ModeloRel } from './api'

function celula(v: string | number | boolean | null, c: ColunaRel) {
  if (v === null || v === '') return '—'
  if (c.tipo === 'sim_nao' || typeof v === 'boolean') return v ? 'Sim' : 'Não'
  if (c.tipo === 'moeda') return formatarEuros(String(v)) ?? '—'
  if (c.tipo === 'numero') return Number(v).toLocaleString('pt-PT')
  if (c.tipo === 'data') return dataPt(String(v))
  if (c.tipo === 'momento') return momentoPt(String(v))
  if (c.tipo === 'hora') return String(v).slice(0, 5)
  return String(v)
}

const vazia = (e?: EcraRel): Definicao => ({ ecra: e?.ecra ?? '', colunas: e?.omissao ?? [], filtros: {}, ordem: [] })

/** Relatórios (F4-08, D-58): escolher módulo, colunas, filtros, período e ordem; ver, guardar e exportar. Os
 * dados vêm sempre do servidor, com as permissões de quem gera. */
export function Relatorios() {
  const qc = useQueryClient()
  const catalogo = useQuery({ queryKey: ['relatorios', 'catalogo'], queryFn: relatoriosApi.catalogo })
  const modelos = useQuery({ queryKey: ['relatorios', 'modelos'], queryFn: relatoriosApi.modelos })
  const [def, setDef] = useState<Definicao | null>(null)
  const [aberto, setAberto] = useState<ModeloRel | null>(null)
  const [titulo, setTitulo] = useState('')
  const [aGuardar, setAGuardar] = useState(false)
  const [erroExport, setErroExport] = useState('')
  const ecras = catalogo.data ?? []
  const d = def ?? vazia(ecras[0])
  const ecra = ecras.find((e) => e.ecra === d.ecra)
  const cols = useMemo(() => Object.fromEntries((ecra?.colunas ?? []).map((c) => [c.chave, c])), [ecra])
  const mudar = (x: Partial<Definicao>) => setDef({ ...d, ...x })
  const previa = useQuery({
    queryKey: ['relatorios', 'previa', d],
    queryFn: () => relatoriosApi.gerar(d),
    enabled: !!d.ecra && d.colunas.length > 0,
    placeholderData: keepPreviousData,
  })
  const pessoas = useQuery({
    queryKey: ['equipa', 'responsaveis', d.ecra],
    queryFn: () => equipaApi.responsaveis(d.ecra === 'tarefas' ? 'tarefas' : d.ecra),
    enabled: !!ecra?.tem_responsavel,
    staleTime: 60_000,
  })
  const exportar = useMutation({
    mutationFn: (formato: string) => relatoriosApi.exportar({ ...d, formato, titulo: titulo || aberto?.nome || '' }),
    onMutate: () => setErroExport(''),
    onError: (e) => setErroExport(e instanceof ErroApi ? e.message : 'Não foi possível exportar.'),
  })
  const apagar = useMutation({
    mutationFn: (id: number) => relatoriosApi.apagar(id),
    onSuccess: () => {
      setAberto(null)
      qc.invalidateQueries({ queryKey: ['relatorios', 'modelos'] })
    },
  })
  const guardarAlteracoes = useMutation({
    mutationFn: () => relatoriosApi.atualizar(aberto!.id, { colunas: d.colunas, filtros: d.filtros, ordem: d.ordem }),
    onSuccess: (m) => {
      setAberto(m)
      qc.invalidateQueries({ queryKey: ['relatorios', 'modelos'] })
    },
  })

  if (catalogo.isLoading) return <p className="a-carregar">A carregar…</p>
  if (!ecras.length) return <p className="aviso">Não tem acesso a nenhum módulo com relatórios.</p>

  const listas = ecra?.colunas.filter((c) => c.lista) ?? []
  const datas = ecra?.colunas.filter((c) => c.periodo) ?? []
  const filtrosListas = d.filtros.listas ?? {}
  const mover = (i: number, j: number) => {
    if (j < 0 || j >= d.colunas.length) return
    const n = [...d.colunas]
    ;[n[i], n[j]] = [n[j], n[i]]
    mudar({ colunas: n })
  }
  const p = previa.data

  return (
    <div className="pagina-lista relatorios">
      <section className="quadro-painel">
        <h2>Relatórios guardados</h2>
        {modelos.data?.length === 0 && <p className="ajuda">Ainda não há relatórios guardados.</p>}
        <div className="botoes-linha">
          {(modelos.data ?? []).map((m) => (
            <button
              key={m.id}
              type="button"
              className={aberto?.id === m.id ? 'botao-principal' : 'botao-secundario'}
              onClick={() => {
                setAberto(m)
                setTitulo(m.nome)
                setDef({ ecra: m.ecra, colunas: m.colunas, filtros: m.filtros, ordem: m.ordem })
              }}
              title={m.meu ? 'Seu' : `De ${m.responsavel_nome}`}
            >
              {m.nome}
              {m.todos && ' · partilhado'}
            </button>
          ))}
        </div>
      </section>

      <section className="quadro-painel">
        <h2>{aberto ? aberto.nome : 'Novo relatório'}</h2>
        <div className="grelha-campos">
          <CampoSelecao
            rotulo="Módulo"
            value={d.ecra}
            onChange={(e) => {
              setAberto(null)
              setDef(vazia(ecras.find((x) => x.ecra === e.target.value)))
            }}
            opcoes={ecras.map((e) => ({ valor: e.ecra, nome: e.nome }))}
          />
          <CampoSelecao
            rotulo="Acrescentar coluna"
            vazio="— escolha —"
            value=""
            onChange={(e) => e.target.value && mudar({ colunas: [...d.colunas, e.target.value] })}
            opcoes={(ecra?.colunas ?? [])
              .filter((c) => !d.colunas.includes(c.chave))
              .map((c) => ({ valor: c.chave, nome: c.nome }))}
          />
        </div>
        <h3>Colunas</h3>
        <ol className="lista-ordenavel">
          {d.colunas.map((k, i) => (
            <li key={k}>
              <span>{cols[k]?.nome ?? k}</span>
              <span className="botoes-ordem">
                <button type="button" aria-label={`Subir ${cols[k]?.nome}`} onClick={() => mover(i, i - 1)}>
                  ↑
                </button>
                <button type="button" aria-label={`Descer ${cols[k]?.nome}`} onClick={() => mover(i, i + 1)}>
                  ↓
                </button>
                <button
                  type="button"
                  aria-label={`Tirar ${cols[k]?.nome}`}
                  onClick={() => mudar({ colunas: d.colunas.filter((x) => x !== k) })}
                >
                  ✕
                </button>
              </span>
            </li>
          ))}
        </ol>

        <h3>Filtros</h3>
        <div className="grelha-campos">
          <CampoSelecao
            rotulo="Período pela data de"
            vazio="Sem período"
            value={d.filtros.periodo?.campo ?? ''}
            onChange={(e) =>
              mudar({
                filtros: {
                  ...d.filtros,
                  periodo: e.target.value
                    ? { campo: e.target.value, de: d.filtros.periodo?.de ?? '', ate: d.filtros.periodo?.ate ?? '' }
                    : undefined,
                },
              })
            }
            opcoes={datas.map((c) => ({ valor: c.chave, nome: c.nome }))}
          />
          {d.filtros.periodo && (
            <>
              <CampoTexto
                rotulo="De"
                type="date"
                value={d.filtros.periodo.de}
                onChange={(e) =>
                  mudar({ filtros: { ...d.filtros, periodo: { ...d.filtros.periodo!, de: e.target.value } } })
                }
              />
              <CampoTexto
                rotulo="Até"
                type="date"
                value={d.filtros.periodo.ate}
                onChange={(e) =>
                  mudar({ filtros: { ...d.filtros, periodo: { ...d.filtros.periodo!, ate: e.target.value } } })
                }
              />
            </>
          )}
          {ecra?.tem_responsavel && (pessoas.data?.length ?? 0) > 1 && (
            <CampoMultiplo
              rotulo="Responsáveis"
              opcoes={(pessoas.data ?? []).map((x) => ({ id: x.id, nome: x.nome }))}
              valores={d.filtros.responsaveis ?? []}
              aoMudar={(v) => mudar({ filtros: { ...d.filtros, responsaveis: v } })}
            />
          )}
          {listas.map((c) => (
            <CampoMultiplo
              key={c.chave}
              rotulo={c.nome}
              opcoes={ecra?.opcoes[c.chave] ?? []}
              valores={filtrosListas[c.chave] ?? []}
              aoMudar={(v) => mudar({ filtros: { ...d.filtros, listas: { ...filtrosListas, [c.chave]: v } } })}
            />
          ))}
        </div>

        <h3>Ordem</h3>
        <div className="grelha-campos">
          {[0, 1, 2].slice(0, d.ordem.length + 1).map((i) => (
            <CampoSelecao
              key={i}
              rotulo={i === 0 ? 'Ordenar por' : 'Depois por'}
              vazio="—"
              value={d.ordem[i] ? `${d.ordem[i].coluna}:${d.ordem[i].desc ? 'desc' : 'asc'}` : ''}
              onChange={(e) => {
                const n = d.ordem.slice(0, i)
                if (e.target.value) {
                  const [coluna, sentido] = e.target.value.split(':')
                  n.push({ coluna, desc: sentido === 'desc' })
                }
                mudar({ ordem: n })
              }}
              opcoes={(ecra?.colunas ?? [])
                .filter((c) => c.ordenavel)
                .flatMap((c) => [
                  { valor: `${c.chave}:asc`, nome: `${c.nome} (crescente)` },
                  { valor: `${c.chave}:desc`, nome: `${c.nome} (decrescente)` },
                ])}
            />
          ))}
        </div>

        <div className="botoes-linha">
          <button type="button" className="botao-secundario" onClick={() => setAGuardar(true)}>
            Guardar como novo relatório
          </button>
          {aberto?.meu && (
            <>
              <button
                type="button"
                className="botao-secundario"
                disabled={guardarAlteracoes.isPending}
                onClick={() => guardarAlteracoes.mutate()}
              >
                Guardar alterações
              </button>
              <button
                type="button"
                className="botao-secundario"
                onClick={() => {
                  if (window.confirm(`Apagar o relatório «${aberto.nome}»? Os dados não são afetados.`))
                    apagar.mutate(aberto.id)
                }}
              >
                Apagar relatório
              </button>
            </>
          )}
        </div>
      </section>

      <section className="quadro-painel">
        <h2>Resultado</h2>
        {previa.error instanceof ErroApi && (
          <p className="erro" role="alert">
            {Object.values(previa.error.campos).flat().join(' ') || previa.error.message}
          </p>
        )}
        {p && (
          <>
            <p className="ajuda" data-testid="total-relatorio">
              {p.total === 1 ? '1 registo' : `${p.total} registos`}
              {p.total > p.linhas.length && ` · mostram-se os primeiros ${p.linhas.length}`}
            </p>
            <div className="tabela-rolar">
              <table className="tabela tabela-compacta">
                <thead>
                  <tr>
                    {p.colunas.map((c) => (
                      <th key={c.chave}>{c.nome}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {p.linhas.map((r, i) => (
                    <tr key={i}>
                      {r.map((v, j) => (
                        <td key={j} className={['moeda', 'numero'].includes(p.colunas[j].tipo) ? 'numero' : ''}>
                          {celula(v, p.colunas[j])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
                {p.totais.some((t) => t !== null) && (
                  <tfoot>
                    <tr>
                      {p.totais.map((t, j) => (
                        <th key={j} className="numero">
                          {t === null ? (j === 0 ? 'Total' : '') : celula(t, p.colunas[j])}
                        </th>
                      ))}
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </>
        )}
        {ecra?.pode_exportar ? (
          <div className="barra-lista">
            <CampoTexto
              rotulo="Título do ficheiro"
              value={titulo}
              placeholder={`Relatório de ${ecra.nome}`}
              onChange={(e) => setTitulo(e.target.value)}
            />
            {FORMATOS.map(([f, n]) => (
              <button
                key={f}
                type="button"
                className="botao-principal"
                disabled={exportar.isPending || !d.colunas.length}
                onClick={() => exportar.mutate(f)}
              >
                Exportar {n}
              </button>
            ))}
          </div>
        ) : (
          ecra && <p className="ajuda">Não tem permissão para exportar este módulo.</p>
        )}
        {erroExport && (
          <p className="erro" role="alert">
            {erroExport}
          </p>
        )}
      </section>
      {aGuardar && (
        <DialogoGuardar
          def={d}
          aoFechar={() => setAGuardar(false)}
          aoGuardar={(m) => {
            setAberto(m)
            setTitulo(m.nome)
            setAGuardar(false)
            qc.invalidateQueries({ queryKey: ['relatorios', 'modelos'] })
          }}
        />
      )}
    </div>
  )
}

function DialogoGuardar({
  def,
  aoFechar,
  aoGuardar,
}: {
  def: Definicao
  aoFechar: () => void
  aoGuardar: (m: ModeloRel) => void
}) {
  const [nome, setNome] = useState('')
  const [todos, setTodos] = useState('nao')
  const criar = useMutation({
    mutationFn: () => relatoriosApi.criar({ ...def, nome, todos: todos === 'sim' }),
    onSuccess: aoGuardar,
  })
  const erros = criar.error instanceof ErroApi ? criar.error.campos : {}
  return (
    <Dialogo
      titulo="Guardar relatório"
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" disabled={criar.isPending} onClick={() => criar.mutate()}>
            Guardar
          </button>
        </>
      }
    >
      <CampoTexto rotulo="Nome" value={nome} onChange={(e) => setNome(e.target.value)} erro={erros.nome} />
      <CampoSelecao
        rotulo="Quem o pode usar"
        value={todos}
        onChange={(e) => setTodos(e.target.value)}
        opcoes={[
          { valor: 'nao', nome: 'Só eu' },
          { valor: 'sim', nome: 'Todos (cada pessoa vê só os dados a que tem acesso)' },
        ]}
      />
      {criar.error instanceof ErroApi && !erros.nome && (
        <p className="erro" role="alert">
          {Object.values(erros).flat().join(' ') || criar.error.message}
        </p>
      )}
    </Dialogo>
  )
}
