import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { Bloco } from '../../componentes/Bloco'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'
import { BlocosConfiguraveis, Largo } from '../../componentes/BlocosConfiguraveis'
import type { DefinicaoEcra } from '../../componentes/disposicao'
import {
  qualificacaoParaApi,
  valoresQualificacao,
  type CampoQualificacao,
  type Opcoes,
  type Registo,
} from '../../componentes/camposQualificacao'
import { Dado } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { CabecalhoRegisto, HistoricoRegisto } from '../../componentes/Ficha'
import { formatarTelefone, momentoPt } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { EditarCampoQ, VerCampoQ } from '../../componentes/Qualificacao'
import { localDoCodigoPostal, localDoRegisto, textoLocalizacao } from '../../componentes/local'
import { SeletorLocalizacao } from '../../componentes/SeletorLocalizacao'
import { CampoCodigoPostal, type CodigoPostalCtt } from '../../componentes/CampoCodigoPostal'
import { SeletorPesquisavel, type OpcaoPesquisa } from '../../componentes/SeletorPesquisavel'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import {
  agenciasApi,
  agentesApi,
  CAMPOS_AGENCIA,
  CAMPOS_AGENTE,
  MORADA_AGENCIA,
  OBSERVACOES,
  type RegistoAgente,
} from './api'
import { ECRA_AGENCIA, ECRA_AGENTE } from './disposicao'
import { Titularidade } from '../../componentes/Titularidade'
import { useNomesLista } from '../../componentes/disposicao'

/** Agentes e Agências partilham as mesmas páginas (D-37), com configurações diferentes. */
interface Config {
  chave: 'agentes' | 'agencias'
  caminho: string
  singular: string
  plural: string
  novo: string
  tituloNovo: string
  api: typeof agentesApi
  campos: CampoQualificacao[]
  morada: boolean
  ecra: DefinicaoEcra
}

const AGENTES: Config = {
  chave: 'agentes',
  caminho: '/agentes',
  singular: 'agente',
  plural: 'Agentes',
  novo: '+ Novo agente',
  tituloNovo: 'Novo agente',
  api: agentesApi,
  campos: CAMPOS_AGENTE,
  morada: false,
  ecra: ECRA_AGENTE,
}
const AGENCIAS: Config = {
  chave: 'agencias',
  caminho: '/agencias',
  singular: 'agência',
  plural: 'Agências',
  novo: '+ Nova agência',
  tituloNovo: 'Nova agência',
  api: agenciasApi,
  campos: CAMPOS_AGENCIA,
  morada: true,
  ecra: ECRA_AGENCIA,
}

const comNomes = (r: RegistoAgente): Registo => ({
  ...(r as unknown as Registo),
  nomes: { tipo: r.tipo_nome, status: r.status_nome },
})

function Lista({ c }: { c: Config }) {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const navegar = useNavigate()
  const cp = useCamposLista(c.chave)
  const nomeCol = useNomesLista(c.chave)
  const opcoes = useQuery({ queryKey: [c.chave, 'opcoes'], queryFn: c.api.opcoes, staleTime: 60_000 })
  const lista = useQuery({
    queryKey: [c.chave, 'lista', consulta],
    queryFn: () => c.api.listar(consulta),
    placeholderData: keepPreviousData,
  })
  return (
    <div className="pagina-lista">
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label={`Pesquisar ${c.plural.toLowerCase()}`}
          placeholder={
            c.morada
              ? 'Pesquisar por nome, NIF, email ou telefone'
              : 'Pesquisar por nome, agência, NIF, email ou telefone'
          }
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <select
          aria-label="Tipo"
          value={params.get('tipo') ?? ''}
          onChange={(e) => mudar({ tipo: e.target.value, page: '' })}
        >
          <option value="">Todos os tipos</option>
          {opcoes.data?.tipos.map((x) => (
            <option key={x.id} value={x.id}>
              {x.nome}
            </option>
          ))}
        </select>
        {opcoes.data?.tipos_agencia && (
          <select
            aria-label="Tipo de agência"
            value={params.get('tipo_agencia') ?? ''}
            onChange={(e) => mudar({ tipo_agencia: e.target.value, page: '' })}
          >
            <option value="">Todos os tipos de agência</option>
            {opcoes.data.tipos_agencia.map((x) => (
              <option key={x.id} value={x.id}>
                {x.nome}
              </option>
            ))}
          </select>
        )}
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {opcoes.data?.pode_criar && (
          <Link to={`${c.caminho}/novo`} className="botao-principal">
            {c.novo}
          </Link>
        )}
      </div>
      {lista.data?.count === 0 && <p className="vazio-lista">Nenhum registo encontrado.</p>}
      {lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>{nomeCol('nome', 'Nome')}</th>
              <th>{nomeCol('tipo', 'Tipo')}</th>
              <th>{c.morada ? 'Licença AMI' : 'Agência'}</th>
              <th>Contacto</th>
              <th>{nomeCol('status', 'Status')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((r) => (
              <tr
                key={r.id}
                onClick={() => navegar(`${c.caminho}/${r.id}`)}
                className={r.status_categoria === 'inativo' ? 'inativa' : ''}
              >
                <td data-rotulo="Nome" className="celula-principal">
                  <Link to={`${c.caminho}/${r.id}`} onClick={(e) => e.stopPropagation()}>
                    {r.nome}
                  </Link>
                </td>
                <td data-rotulo="Tipo">{r.tipo_nome ?? '—'}</td>
                <td data-rotulo={c.morada ? 'Licença AMI' : 'Agência'}>
                  {(c.morada ? r.licenca_ami : r.agencia_nome) || '—'}
                </td>
                <td data-rotulo="Contacto">{r.telefone_e164 ? formatarTelefone(r.telefone_e164) : r.email || '—'}</td>
                <td data-rotulo="Status">{r.status_nome ?? '—'}</td>
                <CelulasCp campos={cp.colunas} linha={r} />
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {lista.data && (
        <Paginacao
          pagina={pagina}
          total={lista.data.count}
          porPagina={25}
          aoMudar={(p) => mudar({ page: p > 1 ? String(p) : '' })}
        />
      )}
    </div>
  )
}

function Consulta({ c }: { c: Config }) {
  const { id = '' } = useParams()
  const navegar = useNavigate()
  const qc = useQueryClient()
  const [eliminarAberto, setEliminarAberto] = useState(false)
  const { data: r, error, isLoading } = useQuery({ queryKey: [c.chave, id], queryFn: () => c.api.obter(id) })
  const agentes = useQuery({
    queryKey: ['agentes', 'lista', { agencia: id }],
    queryFn: () => agentesApi.listar({ agencia: id }),
    enabled: c.morada,
  })
  const eliminar = useMutation({
    mutationFn: () => c.api.eliminar(Number(id)),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [c.chave] })
      navegar(c.caminho, { replace: true })
    },
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (error instanceof ErroApi && error.estado === 404)
    return <p className="aviso">Registo não encontrado ou sem acesso.</p>
  if (!r) return <p className="erro">Não foi possível carregar o registo.</p>
  const registo = comNomes(r)
  const reg = r
  const todos = [...c.campos, ...MORADA_AGENCIA, ...OBSERVACOES]
  function desenharCampo(k: string): ReactNode {
    const q = todos.find((x) => x.campo === k)
    if (q) return <VerCampoQ c={q} registo={registo} />
    if (k === 'agencia')
      return (
        <Dado rotulo="Agência">{reg.agencia && <Link to={`/agencias/${reg.agencia}`}>{reg.agencia_nome}</Link>}</Dado>
      )
    if (k === 'freguesia')
      return (
        <Dado rotulo="Distrito, concelho e freguesia" largo>
          {textoLocalizacao(reg.localizacao)}
        </Dado>
      )
    return null
  }
  return (
    <div className="ficha">
      <CabecalhoRegisto
        modulo={c.plural}
        caminho={c.caminho}
        referencia={r.referencia}
        titulo={r.nome}
        etiqueta={
          r.status_nome
            ? { texto: r.status_nome, tipo: r.status_categoria === 'ativo' ? 'sucesso' : 'neutra' }
            : undefined
        }
        acoes={
          <>
            {r.acoes.eliminar && (
              <button className="botao-secundario" onClick={() => setEliminarAberto(true)}>
                Eliminar
              </button>
            )}
            {r.acoes.editar && (
              <Link to={`${c.caminho}/${r.id}/editar`} className="botao-principal">
                Editar
              </Link>
            )}
          </>
        }
      />
      <BlocosConfiguraveis
        def={c.ecra}
        modo="ver"
        registo={comoRegistoCp(r)}
        campo={desenharCampo}
        abertoInicial={(b) => (b.chave === 'observacoes' ? !!r.observacoes : true)}
      />
      {c.morada && (
        <Bloco titulo="Agentes" resumo={agentes.data ? String(agentes.data.count) : undefined}>
          {agentes.data?.count === 0 && <p className="ajuda">Sem agentes registados nesta agência.</p>}
          <ul className="lista-relacoes">
            {agentes.data?.results.map((a) => (
              <li key={a.id}>
                <Link to={`/agentes/${a.id}`}>{a.nome}</Link>
                <span className="ajuda">{a.tipo_nome}</span>
              </li>
            ))}
          </ul>
        </Bloco>
      )}
      <Titularidade ecra={c.chave} id={r.id} />
      <Bloco titulo="Histórico" abertoInicial={false}>
        {() => (
          <>
            <HistoricoRegisto
              chave={[c.chave, r.id, 'historico']}
              obter={() => c.api.historico(r.id)}
              nomesCampos={{}}
            />
            <p className="ajuda">Criado em {momentoPt(r.criado_em)}</p>
          </>
        )}
      </Bloco>
      <Dialogo
        titulo={`Eliminar ${c.singular}`}
        aberto={eliminarAberto}
        aoFechar={() => setEliminarAberto(false)}
        acoes={
          <>
            <button className="botao-secundario" onClick={() => setEliminarAberto(false)}>
              Cancelar
            </button>
            <button className="botao-perigo" onClick={() => eliminar.mutate()}>
              Enviar para a lixeira
            </button>
          </>
        }
      >
        <p>Se já não trabalha com este {c.singular}, prefira mudar o Status para «Inativo».</p>
      </Dialogo>
    </div>
  )
}

function Formulario({ c, r }: { c: Config; r?: RegistoAgente }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: [c.chave, 'opcoes'], queryFn: c.api.opcoes, staleTime: 60_000 })
  const campos = c.morada ? [...c.campos, ...MORADA_AGENCIA, ...OBSERVACOES] : [...c.campos, ...OBSERVACOES]
  const inicial = useMemo(
    () => ({
      extra: valoresQualificacao(campos, r ? comNomes(r) : undefined),
      local: localDoRegisto(r?.localizacao),
      agencia: r?.agencia ? ({ id: r.agencia, titulo: r.agencia_nome ?? '' } as OpcaoPesquisa) : null,
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [r],
  )
  const [v, setV] = useState(inicial)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [aGravar, setAGravar] = useState(false)
  const cp = usePersonalizados(c.ecra, comoRegistoCp(r))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(inicial) || cp.alterado)
  const ctxQ = {
    todos: campos,
    valores: v.extra,
    aoMudar: (k: string, x: string) => setV((a) => ({ ...a, extra: { ...a.extra, [k]: x } })),
    opcoes: opcoes.data as unknown as Opcoes | undefined,
    erros,
    nomesAtuais: r ? comNomes(r).nomes : undefined,
  }
  function escolherCodigoPostal(x: CodigoPostalCtt, outroCodigo: boolean) {
    setV((a) => ({
      ...a,
      extra: {
        ...a.extra,
        codigo_postal: x.codigo,
        // A rua do código antigo não fica (a não ser que o novo código traga a rua).
        rua: x.rua || (outroCodigo ? '' : (a.extra.rua ?? '')),
        localidade: x.localidade || (a.extra.localidade ?? ''),
      },
      local: localDoCodigoPostal(a.local, x),
    }))
  }
  function desenharCampo(k: string): ReactNode {
    if (k === 'codigo_postal' && c.morada)
      return (
        <CampoCodigoPostal
          valor={v.extra.codigo_postal ?? ''}
          aoMudar={(x) => setV((a) => ({ ...a, extra: { ...a.extra, codigo_postal: x } }))}
          aoEscolher={escolherCodigoPostal}
          erro={erros.codigo_postal}
        />
      )
    const q = campos.find((x) => x.campo === k)
    if (q) return <EditarCampoQ c={q} ctx={ctxQ} />
    if (k === 'agencia' && !c.morada)
      return (
        <SeletorPesquisavel
          rotulo="Agência"
          chave="agencias"
          procurar={agenciasApi.procurar}
          valor={v.agencia}
          aoMudar={(x) => setV((a) => ({ ...a, agencia: x }))}
          erro={erros.agencia?.join(' ')}
        />
      )
    if (k === 'freguesia' && c.morada)
      return (
        <Largo>
          <div className="grelha-campos">
            <SeletorLocalizacao
              valor={v.local}
              aoMudar={(l) => setV((a) => ({ ...a, local: l }))}
              erro={erros.freguesia ?? erros.concelho}
            />
          </div>
        </Largo>
      )
    return null
  }

  async function submeter(e: FormEvent) {
    e.preventDefault()
    setAGravar(true)
    setErros({})
    setErroGeral(null)
    const corpo: Record<string, unknown> = { ...qualificacaoParaApi(campos, v.extra) }
    if (c.morada) {
      corpo.concelho = v.local.concelho
      corpo.freguesia = v.local.freguesia
    } else corpo.agencia = v.agencia?.id ?? null
    try {
      const novo = r
        ? await c.api.atualizar(r.id, { ...corpo, campos_personalizados: cp.paraApi(), versao: r.versao })
        : await c.api.criar({ ...corpo, campos_personalizados: cp.paraApi() })
      guarda.libertar()
      qc.invalidateQueries({ queryKey: [c.chave] })
      qc.setQueryData([c.chave, String(novo.id)], novo)
      navegar(`${c.caminho}/${novo.id}`, { replace: !r })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    } finally {
      setAGravar(false)
    }
  }

  return (
    <form className="ficha ficha-edicao" onSubmit={submeter} noValidate>
      <CabecalhoRegisto
        modulo={c.plural}
        caminho={c.caminho}
        referencia={r?.referencia ?? 'Novo'}
        titulo={r ? `Editar ${c.singular}` : c.tituloNovo}
      />
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}
        </p>
      )}
      <BlocosConfiguraveis
        def={c.ecra}
        modo="editar"
        personalizados={cp}
        campo={desenharCampo}
        erros={erros}
        abertoInicial={(b) => (b.chave === 'observacoes' ? !!r?.observacoes : true)}
      />
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => navegar(r ? `${c.caminho}/${r.id}` : c.caminho)}
        >
          Cancelar
        </button>
        <button type="submit" className="botao-principal" disabled={aGravar}>
          {aGravar ? 'A guardar…' : 'Guardar'}
        </button>
      </div>
      {guarda.dialogo}
    </form>
  )
}

function Editar({ c }: { c: Config }) {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({ queryKey: [c.chave, id], queryFn: () => c.api.obter(id) })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data) return <p className="aviso">Registo não encontrado ou sem acesso.</p>
  if (!data.acoes.editar) return <p className="aviso">Não tem permissão para editar este registo.</p>
  return <Formulario c={c} r={data} key={data.versao} />
}

export const AgentesLista = () => <Lista c={AGENTES} />
export const AgenteConsulta = () => <Consulta c={AGENTES} />
export const AgenteNovo = () => <Formulario c={AGENTES} />
export const AgenteEditar = () => <Editar c={AGENTES} />
export const AgenciasLista = () => <Lista c={AGENCIAS} />
export const AgenciaConsulta = () => <Consulta c={AGENCIAS} />
export const AgenciaNovo = () => <Formulario c={AGENCIAS} />
export const AgenciaEditar = () => <Editar c={AGENCIAS} />
