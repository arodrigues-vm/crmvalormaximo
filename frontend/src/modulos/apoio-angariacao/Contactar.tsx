import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'

import { pedido } from '../../api/cliente'
import { AcoesTelefone } from '../../componentes/AcoesContacto'
import { CampoAreaTexto, CampoCaixa, CampoMultiplo, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { dataPt } from '../../componentes/formatar'
import {
  contactarApi,
  erroTexto,
  guioesApi,
  NAO_RECOMENDADO,
  objecoesApi,
  opcoesAngariacao,
  preencher,
  type Guiao,
} from './api'
import { AvisoNaoRecomendado } from './comum'

const hoje = () => new Date().toISOString().slice(0, 10)
const maisDias = (n: number) => {
  const d = new Date()
  d.setDate(d.getDate() + n)
  return d.toISOString().slice(0, 10)
}

/** «Contactar» (Fase B, D-60): escolher o guião (sugerido pelo estado), vê-lo preenchido com os dados reais,
 * ligar ou abrir o WhatsApp e registar o resultado em poucos toques. */
export function Contactar() {
  const [p] = useSearchParams()
  const navegar = useNavigate()
  const qc = useQueryClient()
  const alvo: { oportunidade?: string; entidade?: string; procura?: string } = p.get('oportunidade')
    ? { oportunidade: p.get('oportunidade')!, ...(p.get('procura') ? { procura: p.get('procura')! } : {}) }
    : { entidade: p.get('entidade') ?? '' }
  const voltar = alvo.oportunidade ? `/oportunidades/${alvo.oportunidade}` : `/entidades/${alvo.entidade}`
  const ctx = useQuery({ queryKey: ['angariacao', 'contactar', alvo], queryFn: () => contactarApi.contexto(alvo) })
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const guioes = useQuery({ queryKey: ['angariacao', 'guioes', {}], queryFn: () => guioesApi.listar() })
  const objecoes = useQuery({ queryKey: ['angariacao', 'objecoes', {}], queryFn: () => objecoesApi.listar() })
  const [escolhido, setEscolhido] = useState<number | null>(null)
  const [extra, setExtra] = useState({ hora1: '', hora2: '', dia: '' })
  const [objVista, setObjVista] = useState('')
  const [r, setR] = useState({
    canal: '',
    resultado: '',
    objecoes: [] as number[],
    causa: '',
    reuniao_em: '',
    proximo_contacto: '',
    pedido_pelo_cliente: false,
    confirmar_nao_recomendado: false,
    nota: '',
  })
  const [sugestao, setSugestao] = useState<{ id: number; nome: string } | null>(null)
  const c = ctx.data
  const lista = guioes.data ?? []
  const guiaoId = escolhido ?? c?.sugeridos[0] ?? null
  const g: Guiao | undefined = lista.find((x) => x.id === guiaoId)
  const nomes = opcoes.data?.campos_variaveis ?? {}
  // D-79: forma de tratamento escolhida aqui (aplica-se logo ao texto e, se puder editar, grava-se na ficha).
  const [tratamento, setTratamento] = useState<string | null>(null)
  const tratId = tratamento ?? (c?.entidade.forma_tratamento ? String(c.entidade.forma_tratamento) : '')
  const trat = c?.formas_tratamento?.find((x) => String(x.id) === tratId)
  const valores = useMemo(() => {
    const base: Record<string, string> = { ...(c?.valores ?? {}) }
    if (tratamento !== null) {
      delete base.tratamento
      delete base.genero
      if (trat) Object.assign(base, { tratamento: trat.nome, genero: trat.categoria })
    }
    return { ...base, ...Object.fromEntries(Object.entries(extra).filter(([, v]) => v)) }
  }, [c, extra, tratamento, trat])
  const gravarTratamento = useMutation({
    mutationFn: (id: string) =>
      pedido(`/api/entidades/${c!.entidade.id}/`, {
        method: 'PATCH',
        json: { forma_tratamento: id ? Number(id) : null },
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['entidades'] }),
  })
  const res = c?.resultados.find((x) => String(x.id) === r.resultado)
  const naoRec = g?.origem_categoria === NAO_RECOMENDADO

  const registar = useMutation({
    mutationFn: () =>
      contactarApi.registar({
        ...alvo,
        guiao: g?.id ?? null,
        canal: Number(r.canal || c?.canais.find((x) => /chamada/i.test(x.nome))?.id || c?.canais[0]?.id),
        resultado: Number(r.resultado),
        objecoes: r.objecoes,
        causa: r.causa,
        reuniao_em: r.reuniao_em ? new Date(r.reuniao_em).toISOString() : null,
        proximo_contacto: r.proximo_contacto || null,
        pedido_pelo_cliente: r.pedido_pelo_cliente,
        confirmar_nao_recomendado: r.confirmar_nao_recomendado,
        nota: r.nota,
      }),
    onSuccess: (x) => {
      qc.invalidateQueries({ queryKey: ['interacoes'] })
      qc.invalidateQueries({ queryKey: ['tarefas'] })
      if (x.sugestao_estado) setSugestao(x.sugestao_estado)
      else navegar(voltar)
    },
  })
  const mudarEstado = useMutation({
    mutationFn: async () => {
      const o = await pedido<{ versao: number }>(`/api/oportunidades/${alvo.oportunidade}/`)
      return pedido(`/api/oportunidades/${alvo.oportunidade}/`, {
        method: 'PATCH',
        json: { estado: sugestao!.id, versao: o.versao },
      })
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['oportunidades'] })
      navegar(voltar)
    },
  })

  if (ctx.isLoading) return <p className="a-carregar">A carregar…</p>
  if (!c) return <p className="aviso">Registo não encontrado ou sem acesso.</p>

  const sugeridos = lista.filter((x) => c.sugeridos.includes(x.id))
  const porCategoria = new Map<string, Guiao[]>()
  for (const x of lista.filter((y) => !c.sugeridos.includes(y.id)))
    porCategoria.set(x.categoria_nome ?? 'Outros', [...(porCategoria.get(x.categoria_nome ?? 'Outros') ?? []), x])
  const objecao = (objecoes.data ?? []).find((o) => String(o.id) === objVista)

  return (
    <div className="ficha contactar">
      <div className="cabecalho-ficha">
        <div>
          <p className="ficha-referencia">
            <Link to={voltar}>{c.oportunidade ? `Oportunidade ${c.oportunidade.referencia}` : 'Entidade'}</Link> /
            Contactar
          </p>
          <h2 className="ficha-titulo">
            Contactar {c.entidade.nome}
            {c.oportunidade?.estado_nome && (
              <span className="etiqueta etiqueta-neutra">{c.oportunidade.estado_nome}</span>
            )}
          </h2>
        </div>
      </div>
      {c.procura && (
        <p className="aviso">
          Contacto para o comprador da procura <Link to={`/procuras/${c.procura.id}`}>{c.procura.referencia}</Link>: o
          guião usa a tipologia, a zona e o orçamento do comprador, sem o identificar. Use-o só com um comprador e uma
          visita reais.
        </p>
      )}
      {c.entidade.singular && (
        <div className={tratId ? 'grelha-campos' : 'aviso grelha-campos'}>
          {!tratId && (
            <p>
              Falta a <strong>forma de tratamento</strong>: escolha-a para o guião dizer «o senhor» ou «a senhora». Até
              lá, o guião usa só o nome.
            </p>
          )}
          <CampoSelecao
            rotulo="Forma de tratamento"
            vazio="— escolher —"
            value={tratId}
            onChange={(e) => {
              setTratamento(e.target.value)
              if (c.entidade.pode_editar) gravarTratamento.mutate(e.target.value)
            }}
            opcoes={(c.formas_tratamento ?? []).map((x) => ({ valor: String(x.id), nome: x.nome }))}
            ajuda={
              gravarTratamento.isSuccess
                ? 'Guardado na ficha da entidade.'
                : gravarTratamento.isError
                  ? 'Não foi possível guardar na ficha; vale só para este contacto.'
                  : c.entidade.pode_editar
                    ? 'Ao escolher, fica guardada na ficha da entidade.'
                    : 'Vale só para este contacto (não pode alterar a ficha).'
            }
          />
        </div>
      )}
      {c.entidade.oposicao_marketing && (
        <p className="aviso-perigo">
          Esta entidade opôs-se a contactos de marketing. Contacte só sobre assuntos que ela pediu.
        </p>
      )}
      {c.ultimo && (
        <p className="ajuda">
          Último contacto: {dataPt(c.ultimo.momento.slice(0, 10))} · {c.ultimo.resultado_nome}
          {c.ultimo.proximo_contacto && ` · próximo previsto para ${dataPt(c.ultimo.proximo_contacto)}`}
        </p>
      )}
      <section className="quadro-painel">
        <div className="grelha-campos">
          <CampoSelecao
            rotulo="Guião"
            value={guiaoId ?? ''}
            onChange={(e) => {
              setEscolhido(e.target.value ? Number(e.target.value) : null)
              setR((a) => ({ ...a, confirmar_nao_recomendado: false }))
            }}
            vazio="— sem guião —"
            opcoes={[
              ...sugeridos.map((x) => ({ valor: x.id, nome: `★ Sugerido: ${x.titulo}` })),
              ...[...porCategoria.entries()].flatMap(([cat, gs]) =>
                gs.map((x) => ({
                  valor: x.id,
                  nome: `${cat} · ${x.titulo}${x.origem_categoria === NAO_RECOMENDADO ? ' (não recomendado)' : ''}`,
                })),
              ),
            ]}
          />
          <CampoTexto
            rotulo="Hora 1"
            type="time"
            value={extra.hora1}
            onChange={(e) => setExtra({ ...extra, hora1: e.target.value })}
          />
          <CampoTexto
            rotulo="Hora 2"
            type="time"
            value={extra.hora2}
            onChange={(e) => setExtra({ ...extra, hora2: e.target.value })}
          />
          <CampoTexto
            rotulo="Dia combinado"
            value={extra.dia}
            placeholder="ex.: quinta-feira"
            onChange={(e) => setExtra({ ...extra, dia: e.target.value })}
          />
        </div>
        {c.entidade.telefones.length > 0 && (
          <ul className="lista-contactos">
            {c.entidade.telefones.map((t) => (
              <li key={t.id}>
                <span>
                  {t.numero_e164} <small className="ajuda">{t.tipo}</small>
                </span>
                <AcoesTelefone
                  e164={t.numero_e164}
                  entidade={c.entidade.id}
                  telefone={t.id}
                  tipos={c.canais}
                  podeRegistar={false}
                />
              </li>
            ))}
          </ul>
        )}
      </section>
      {g && (
        <section className="quadro-painel">
          <h2>{g.titulo}</h2>
          {naoRec && <AvisoNaoRecomendado cuidado={g.cuidado} alternativa={g.alternativa_honesta} />}
          {g.quando_usar && <p className="ajuda">{g.quando_usar}</p>}
          <ol className="conversa">
            {g.passos.map((x, i) => (
              <li key={i} className={`passo-${x.tipo}`}>
                {x.tipo === 'nota' && <strong>Nota: </strong>}
                {preencher(x.texto, valores, nomes)}
              </li>
            ))}
          </ol>
          {g.texto_carta && <p className="texto-livre">{preencher(g.texto_carta, valores, nomes)}</p>}
          {g.se_recusar && (
            <p>
              <strong>Se recusar: </strong>
              {preencher(g.se_recusar, valores, nomes)}
            </p>
          )}
          <button
            className="botao-secundario"
            onClick={() =>
              navigator.clipboard?.writeText(
                [...g.passos.filter((x) => x.tipo === 'fala').map((x) => x.texto), g.texto_carta]
                  .filter(Boolean)
                  .map((t) => preencher(t, valores, nomes))
                  .join('\n\n'),
              )
            }
          >
            Copiar texto preenchido
          </button>
        </section>
      )}
      <section className="quadro-painel">
        <h2>Se ouvir uma objeção</h2>
        <CampoSelecao
          rotulo="Objeção"
          vazio="— escolha —"
          value={objVista}
          onChange={(e) => setObjVista(e.target.value)}
          opcoes={(objecoes.data ?? []).map((o) => ({
            valor: o.id,
            nome: `${o.momento_nome ? `${o.momento_nome} · ` : ''}${o.objecao}`,
          }))}
        />
        {objecao && (
          <div>
            <p>{preencher(objecao.resposta, valores, nomes)}</p>
            <ol className="conversa">
              {objecao.passos.map((x, i) => (
                <li key={i} className="passo-fala">
                  {preencher(x, valores, nomes)}
                </li>
              ))}
            </ol>
            {objecao.caminhos.length > 0 && (
              <p className="ajuda">Esta objeção tem caminhos por causa: veja-os na ficha da objeção.</p>
            )}
          </div>
        )}
      </section>
      <section className="quadro-painel">
        <h2>Registar o resultado</h2>
        <div className="grelha-campos">
          <CampoSelecao
            rotulo="Como foi o contacto"
            value={r.canal || String(c.canais.find((x) => /chamada/i.test(x.nome))?.id ?? '')}
            onChange={(e) => setR({ ...r, canal: e.target.value })}
            opcoes={c.canais.map((x) => ({ valor: x.id, nome: x.nome }))}
          />
          <CampoSelecao
            rotulo="Resultado"
            required
            vazio="— escolha —"
            value={r.resultado}
            onChange={(e) => {
              const nova = c.resultados.find((x) => String(x.id) === e.target.value)
              setR({
                ...r,
                resultado: e.target.value,
                proximo_contacto:
                  nova?.categoria === 'recusou' && !r.proximo_contacto
                    ? maisDias(c.dias_recontacto)
                    : r.proximo_contacto,
              })
            }}
            opcoes={c.resultados.map((x) => ({ valor: x.id, nome: x.nome }))}
          />
          {res?.categoria === 'reuniao_marcada' && (
            <CampoTexto
              rotulo="Reunião marcada para"
              required
              type="datetime-local"
              value={r.reuniao_em}
              onChange={(e) => setR({ ...r, reuniao_em: e.target.value })}
            />
          )}
          <CampoTexto
            rotulo="Próximo contacto"
            type="date"
            min={hoje()}
            value={r.proximo_contacto}
            onChange={(e) => setR({ ...r, proximo_contacto: e.target.value })}
            ajuda="Cria uma tarefa para esse dia."
          />
          <CampoMultiplo
            rotulo="Objeções ouvidas"
            opcoes={(objecoes.data ?? []).map((o) => ({ id: o.id, nome: o.objecao }))}
            valores={r.objecoes}
            aoMudar={(x) => setR({ ...r, objecoes: x })}
          />
          <CampoTexto
            rotulo="Causa (se souber)"
            value={r.causa}
            onChange={(e) => setR({ ...r, causa: e.target.value })}
          />
        </div>
        <CampoAreaTexto rotulo="Nota" value={r.nota} onChange={(e) => setR({ ...r, nota: e.target.value })} />
        {c.entidade.oposicao_marketing && r.proximo_contacto && (
          <CampoCaixa
            rotulo="Foi o cliente que pediu este próximo contacto"
            checked={r.pedido_pelo_cliente}
            onChange={(e) => setR({ ...r, pedido_pelo_cliente: e.target.checked })}
          />
        )}
        {naoRec && (
          <CampoCaixa
            rotulo="Decidi usar esta técnica «não recomendada» neste caso, consciente dos riscos"
            checked={r.confirmar_nao_recomendado}
            onChange={(e) => setR({ ...r, confirmar_nao_recomendado: e.target.checked })}
          />
        )}
        {erroTexto(registar.error) && (
          <p className="erro" role="alert">
            {erroTexto(registar.error)}
          </p>
        )}
        <div className="barra-gravar">
          <Link className="botao-secundario" to={voltar}>
            Voltar sem registar
          </Link>
          <button
            className="botao-principal"
            disabled={!r.resultado || registar.isPending || (naoRec && !r.confirmar_nao_recomendado)}
            onClick={() => registar.mutate()}
          >
            Registar contacto
          </button>
        </div>
      </section>
      {sugestao && (
        <Dialogo
          titulo="Mudar o estado da oportunidade?"
          aberto
          aoFechar={() => navegar(voltar)}
          acoes={
            <>
              <button className="botao-secundario" onClick={() => navegar(voltar)}>
                Não, manter
              </button>
              <button className="botao-principal" disabled={mudarEstado.isPending} onClick={() => mudarEstado.mutate()}>
                Sim, mudar para {sugestao.nome}
              </button>
            </>
          }
        >
          <p>
            O contacto ficou registado e a reunião foi posta na Agenda. Quer passar a oportunidade para{' '}
            <strong>{sugestao.nome}</strong>?
          </p>
          {erroTexto(mudarEstado.error) && <p className="erro">{erroTexto(mudarEstado.error)}</p>}
        </Dialogo>
      )}
    </div>
  )
}
