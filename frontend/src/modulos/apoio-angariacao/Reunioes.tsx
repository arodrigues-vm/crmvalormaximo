import { ValoresCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { useSessao } from '../../app/sessao'
import { Bloco } from '../../componentes/Bloco'
import { BlocosConfiguraveis } from '../../componentes/BlocosConfiguraveis'
import { CampoAreaTexto, CampoMultiplo, CampoSelecao, CampoTexto, Dado } from '../../componentes/campos'
import { CabecalhoRegisto } from '../../componentes/Ficha'
import { dataPt, momentoPt } from '../../componentes/formatar'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { SeletorPesquisavel } from '../../componentes/SeletorPesquisavel'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { entidadesApi } from '../entidades/api'
import { erroTexto, reunioesApi, type Reuniao } from './api'
import { ECRA_REUNIAO } from './disposicao'
import { Titularidade } from '../../componentes/Titularidade'

const paraLocal = (iso: string) => {
  const d = new Date(iso)
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset())
  return d.toISOString().slice(0, 16)
}

/** Bloco «Reuniões de angariação» na ficha da oportunidade. */
export function ReunioesDaOportunidade({ oportunidade, podeEditar }: { oportunidade: number; podeEditar: boolean }) {
  const { pode } = useSessao()
  const cp = useCamposLista('reunioes_angariacao')
  const { data } = useQuery({
    queryKey: ['angariacao', 'reunioes', oportunidade],
    queryFn: () => reunioesApi.listar(oportunidade),
    enabled: pode('apoio-angariacao'),
  })
  if (!pode('apoio-angariacao')) return null
  return (
    <Bloco titulo="Reuniões de angariação">
      {data?.results.length === 0 && <p className="ajuda">Ainda não há reuniões registadas.</p>}
      <ul className="lista-relacoes">
        {(data?.results ?? []).map((r) => (
          <li key={r.id}>
            <Link to={`/angariacao/reunioes/${r.id}`}>{momentoPt(r.data)}</Link>
            <span className="relacao-tipo">
              checklist {r.progresso.feitos}/{r.progresso.total}
            </span>
            <span className={`etiqueta etiqueta-${r.resultado_categoria?.startsWith('acordo') ? 'sucesso' : 'neutra'}`}>
              {r.resultado_nome ?? 'Por realizar'}
            </span>
            <ValoresCp campos={cp.colunas} linha={r} />
          </li>
        ))}
      </ul>
      {podeEditar && (
        <Link className="botao-secundario" to={`/angariacao/reunioes/nova?oportunidade=${oportunidade}`}>
          + Nova reunião
        </Link>
      )}
    </Bloco>
  )
}

/** Checklist da reunião: marcar os itens grava logo (a estrutura não muda: é a fotografia do dia da reunião). */
function Checklist({ r, podeEditar }: { r: Reuniao; podeEditar: boolean }) {
  const qc = useQueryClient()
  const marcar = useMutation({
    mutationFn: (ck: Reuniao['checklist']) => reunioesApi.atualizar(r.id, { checklist: ck, versao: r.versao }),
    onSuccess: (n) => qc.setQueryData(['angariacao', 'reuniao', String(r.id)], n),
  })
  return (
    <div className="largo">
      <p className="ajuda">
        {r.progresso.feitos} de {r.progresso.total} feitos. A lista é a da biblioteca no dia em que a reunião foi
        criada: mudanças posteriores na biblioteca não a alteram.
      </p>
      {r.checklist.map((f, fi) => (
        <details key={fi} className="caminho" open={fi === 0}>
          <summary>
            {f.fase} ({f.itens.filter((i) => i.feito).length}/{f.itens.length})
          </summary>
          <ul className="checklist">
            {f.itens.map((i, ii) => (
              <li key={ii}>
                <label>
                  <input
                    type="checkbox"
                    checked={i.feito}
                    disabled={!podeEditar || marcar.isPending}
                    onChange={(e) =>
                      marcar.mutate(
                        r.checklist.map((x, a) =>
                          a !== fi
                            ? x
                            : {
                                ...x,
                                itens: x.itens.map((y, b) => (b === ii ? { ...y, feito: e.target.checked } : y)),
                              },
                        ),
                      )
                    }
                  />
                  <span>
                    <strong>{i.texto}</strong>
                    {i.detalhe && <small className="ajuda"> {i.detalhe}</small>}
                  </span>
                </label>
              </li>
            ))}
          </ul>
        </details>
      ))}
      {erroTexto(marcar.error) && <p className="erro">{erroTexto(marcar.error)}</p>}
    </div>
  )
}

export function ReuniaoFicha() {
  const { id = '' } = useParams()
  const {
    data: r,
    isLoading,
    error,
  } = useQuery({ queryKey: ['angariacao', 'reuniao', id], queryFn: () => reunioesApi.obter(id) })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (error instanceof ErroApi && error.estado === 404)
    return <p className="aviso">Reunião não encontrada ou sem acesso.</p>
  if (!r) return <p className="erro">Não foi possível carregar.</p>
  const editar = !!r.acoes.editar
  const campo = (k: string): ReactNode => {
    switch (k) {
      case 'oportunidade':
        return (
          <Dado rotulo="Oportunidade">
            <Link to={`/oportunidades/${r.oportunidade}`}>
              {r.oportunidade_referencia} · {r.entidade_nome}
            </Link>
          </Dado>
        )
      case 'data':
        return <Dado rotulo="Data e hora">{momentoPt(r.data)}</Dado>
      case 'imovel':
        return r.imovel ? (
          <Dado rotulo="Imóvel">
            <Link to={`/imoveis/${r.imovel}`}>{r.imovel_referencia}</Link>
          </Dado>
        ) : null
      case 'participantes':
        return <Dado rotulo="Participantes">{r.participantes_nomes.join(', ')}</Dado>
      case 'checklist':
        return <Checklist r={r} podeEditar={editar} />
      case 'servicos':
        return (
          <Dado rotulo="Serviços apresentados" largo>
            {r.servicos_nomes.join(', ')}
          </Dado>
        )
      case 'regime_pretendido':
        return <Dado rotulo="Regime pretendido">{r.regime_nome}</Dado>
      case 'objecoes':
        return (
          <Dado rotulo="Objeções ouvidas" largo>
            {r.objecoes_nomes.join(' · ')}
          </Dado>
        )
      case 'causa':
        return <Dado rotulo="Causa">{r.causa}</Dado>
      case 'resultado':
        return <Dado rotulo="Resultado">{r.resultado_nome ?? 'Por realizar'}</Dado>
      case 'angariacao':
        return (
          <Dado rotulo="CMI">
            {r.angariacao ? <Link to={`/angariacoes/${r.angariacao}`}>{r.angariacao_referencia}</Link> : null}
          </Dado>
        )
      case 'observacoes':
        return (
          <Dado rotulo="Observações" largo>
            {r.observacoes}
          </Dado>
        )
    }
    return null
  }
  return (
    <div className="ficha">
      <CabecalhoRegisto
        modulo="Reunião de angariação"
        caminho={`/oportunidades/${r.oportunidade}`}
        referencia={r.referencia}
        titulo={`Reunião com ${r.entidade_nome ?? ''}`}
        etiqueta={
          r.resultado_nome
            ? { texto: r.resultado_nome, tipo: r.resultado_categoria?.startsWith('acordo') ? 'sucesso' : 'neutra' }
            : undefined
        }
        acoes={
          editar ? (
            <Link className="botao-principal" to={`/angariacao/reunioes/${r.id}/editar`}>
              Editar
            </Link>
          ) : undefined
        }
      />
      {r.resultado_categoria?.startsWith('acordo') && !r.angariacao && (
        <p className="aviso">
          Houve acordo: crie o CMI na{' '}
          {r.imovel ? <Link to={`/imoveis/${r.imovel}`}>ficha do imóvel</Link> : 'ficha do imóvel'} e depois ligue-o
          aqui (Editar → CMI).
        </p>
      )}
      {r.tarefa_confirmacao && (
        <p className="ajuda">
          Confirmação no turno anterior:{' '}
          <Link to={`/tarefas/${r.tarefa_confirmacao}`}>
            {r.tarefa_confirmacao_feita
              ? 'feita'
              : `tarefa para ${r.tarefa_confirmacao_prazo ? dataPt(r.tarefa_confirmacao_prazo) : '—'}`}
          </Link>
          .
        </p>
      )}
      <BlocosConfiguraveis def={ECRA_REUNIAO} modo="ver" registo={comoRegistoCp(r)} campo={campo} />
      <Titularidade ecra="reunioes_angariacao" id={r.id} />
    </div>
  )
}

export function ReuniaoNova() {
  const [p] = useSearchParams()
  return <FormReuniao oportunidade={Number(p.get('oportunidade'))} />
}

export function ReuniaoEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({
    queryKey: ['angariacao', 'reuniao', id],
    queryFn: () => reunioesApi.obter(id),
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data?.acoes.editar) return <p className="aviso">Não tem permissão para alterar esta reunião.</p>
  return <FormReuniao key={data.versao} oportunidade={data.oportunidade} reuniao={data} />
}

function FormReuniao({ oportunidade, reuniao }: { oportunidade: number; reuniao?: Reuniao }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const opcoes = useQuery({
    queryKey: ['angariacao', 'reunioes', 'opcoes', oportunidade],
    queryFn: () => reunioesApi.opcoes(oportunidade),
  })
  const inicial = {
    data: reuniao ? paraLocal(reuniao.data) : '',
    servicos: reuniao?.servicos ?? [],
    regime_pretendido: reuniao?.regime_pretendido ? String(reuniao.regime_pretendido) : '',
    objecoes: reuniao?.objecoes ?? [],
    causa: reuniao?.causa ?? '',
    resultado: reuniao?.resultado ? String(reuniao.resultado) : '',
    angariacao: reuniao?.angariacao ? String(reuniao.angariacao) : '',
    observacoes: reuniao?.observacoes ?? '',
    participantes: (reuniao?.participantes ?? []).map((id, i) => ({ id, titulo: reuniao!.participantes_nomes[i] })),
  }
  const [v, setV] = useState(inicial)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const cp = usePersonalizados(ECRA_REUNIAO, comoRegistoCp(reuniao))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(inicial) || cp.alterado)
  const o = opcoes.data
  const n = (x: string) => (x ? Number(x) : null)

  async function gravar(e: FormEvent) {
    e.preventDefault()
    setErros({})
    setErroGeral(null)
    const corpo = {
      data: v.data ? new Date(v.data).toISOString() : null,
      servicos: v.servicos,
      regime_pretendido: n(v.regime_pretendido),
      objecoes: v.objecoes,
      causa: v.causa,
      resultado: n(v.resultado),
      angariacao: n(v.angariacao),
      observacoes: v.observacoes,
      ...(reuniao ? { participantes: v.participantes.map((x) => x.id) } : {}),
      campos_personalizados: cp.paraApi(),
    }
    try {
      const r = reuniao
        ? await reunioesApi.atualizar(reuniao.id, { ...corpo, versao: reuniao.versao })
        : await reunioesApi.criar({ ...corpo, oportunidade })
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['angariacao'] })
      navegar(`/angariacao/reunioes/${r.id}`, { replace: !reuniao })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos as Record<string, string[]>)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    }
  }

  const campo = (k: string): ReactNode => {
    switch (k) {
      case 'participantes':
        return reuniao ? (
          <div className="campo largo">
            <span className="rotulo-falso">Participantes</span>
            <ul className="lista-relacoes">
              {v.participantes.map((x) => (
                <li key={x.id}>
                  {x.titulo}{' '}
                  <button
                    type="button"
                    className="ligacao-botao"
                    onClick={() => setV({ ...v, participantes: v.participantes.filter((y) => y.id !== x.id) })}
                  >
                    Retirar
                  </button>
                </li>
              ))}
            </ul>
            <SeletorPesquisavel
              rotulo="Acrescentar participante"
              chave="entidades"
              procurar={entidadesApi.procurar}
              valor={null}
              aoMudar={(x) => x && setV({ ...v, participantes: [...v.participantes, x] })}
              excluir={v.participantes.map((x) => x.id)}
              erro={erros.participantes?.join(' ')}
            />
          </div>
        ) : null
      case 'data':
        return (
          <CampoTexto
            rotulo="Data e hora"
            required
            type="datetime-local"
            value={v.data}
            onChange={(e) => setV({ ...v, data: e.target.value })}
            erro={erros.data}
          />
        )
      case 'checklist':
        return reuniao ? null : (
          <p className="ajuda largo">
            A checklist é copiada da biblioteca ao gravar; depois marque os itens na ficha da reunião.
          </p>
        )
      case 'servicos':
        return (
          <CampoMultiplo
            rotulo="Serviços apresentados"
            opcoes={o?.servicos ?? []}
            valores={v.servicos}
            aoMudar={(x) => setV({ ...v, servicos: x })}
            erro={erros.servicos}
            ajuda="Só aparecem os serviços que a agência presta (Configurações → Listas de valores)."
          />
        )
      case 'regime_pretendido':
        return (
          <CampoSelecao
            rotulo="Regime pretendido pelo proprietário"
            vazio="—"
            value={v.regime_pretendido}
            onChange={(e) => setV({ ...v, regime_pretendido: e.target.value })}
            opcoes={(o?.regimes ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
          />
        )
      case 'objecoes':
        return (
          <CampoMultiplo
            rotulo="Objeções ouvidas"
            opcoes={(o?.objecoes ?? []).map((x) => ({ id: x.id, nome: x.objecao }))}
            valores={v.objecoes}
            aoMudar={(x) => setV({ ...v, objecoes: x })}
          />
        )
      case 'causa':
        return <CampoTexto rotulo="Causa" value={v.causa} onChange={(e) => setV({ ...v, causa: e.target.value })} />
      case 'resultado':
        return (
          <CampoSelecao
            rotulo="Resultado"
            vazio="Por realizar"
            value={v.resultado}
            onChange={(e) => setV({ ...v, resultado: e.target.value })}
            opcoes={(o?.resultados ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
          />
        )
      case 'angariacao':
        return (
          <CampoSelecao
            rotulo="CMI"
            vazio={o?.angariacoes.length ? '—' : 'Ainda não há CMI'}
            value={v.angariacao}
            onChange={(e) => setV({ ...v, angariacao: e.target.value })}
            opcoes={(o?.angariacoes ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
            erro={erros.angariacao}
            ajuda={
              o?.oportunidade_tem_imovel === false
                ? 'A oportunidade não tem imóvel ligado: aparecem os CMI dos imóveis deste proprietário. O CMI cria-se na ficha do imóvel; aqui só se liga.'
                : 'O CMI cria-se na ficha do imóvel; aqui só se liga.'
            }
          />
        )
      case 'observacoes':
        return (
          <CampoAreaTexto
            rotulo="Observações"
            value={v.observacoes}
            onChange={(e) => setV({ ...v, observacoes: e.target.value })}
          />
        )
    }
    return null
  }

  return (
    <form className="ficha ficha-edicao" onSubmit={gravar} noValidate>
      <CabecalhoRegisto
        modulo="Reunião de angariação"
        caminho={`/oportunidades/${oportunidade}`}
        referencia={reuniao?.referencia ?? 'Nova'}
        titulo={reuniao ? 'Editar reunião' : 'Nova reunião de angariação'}
      />
      {!reuniao && (
        <p className="ajuda">
          Os participantes começam com o proprietário e os outros proprietários do imóvel. Se o contacto tiver marcado a
          reunião, ela fica ligada ao compromisso da Agenda.
        </p>
      )}
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}
        </p>
      )}
      <BlocosConfiguraveis def={ECRA_REUNIAO} modo="editar" personalizados={cp} campo={campo} erros={erros} />
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => navegar(reuniao ? `/angariacao/reunioes/${reuniao.id}` : `/oportunidades/${oportunidade}`)}
        >
          Cancelar
        </button>
        <button type="submit" className="botao-principal">
          Guardar
        </button>
      </div>
      {guarda.dialogo}
    </form>
  )
}
