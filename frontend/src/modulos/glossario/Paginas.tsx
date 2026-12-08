import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { CabecalhosCp, CelulasCp, FiltrosCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'

import { ErroApi } from '../../api/cliente'
import { Bloco } from '../../componentes/Bloco'
import { BlocosConfiguraveis } from '../../componentes/BlocosConfiguraveis'
import {
  qualificacaoParaApi,
  valoresQualificacao,
  type Opcoes,
  type Registo,
} from '../../componentes/camposQualificacao'
import { Dialogo } from '../../componentes/Dialogo'
import { CabecalhoRegisto, HistoricoRegisto } from '../../componentes/Ficha'
import { momentoPt } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { EditarCampoQ, VerCampoQ } from '../../componentes/Qualificacao'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { CAMPOS_TERMO, DESCRICAO, glossarioApi, OBSERVACOES, type Termo } from './api'
import { ECRA_GLOSSARIO } from './disposicao'
import { useNomesLista } from '../../componentes/disposicao'

const CAMPOS = [...CAMPOS_TERMO, ...DESCRICAO, ...OBSERVACOES]
const comNomes = (r: Termo): Registo => ({ ...(r as unknown as Registo), nomes: { categoria: r.categoria_nome } })
const resumo = (t: string) => (t.length > 140 ? `${t.slice(0, 140)}…` : t)

export function GlossarioLista() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const cp = useCamposLista('glossario')
  const nomeCol = useNomesLista('glossario')
  const navegar = useNavigate()
  const opcoes = useQuery({ queryKey: ['glossario', 'opcoes'], queryFn: glossarioApi.opcoes, staleTime: 60_000 })
  const lista = useQuery({
    queryKey: ['glossario', 'lista', consulta],
    queryFn: () => glossarioApi.listar(consulta),
    placeholderData: keepPreviousData,
  })
  return (
    <div className="pagina-lista">
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar no glossário"
          placeholder="Pesquisar no termo ou na descrição"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <select
          aria-label="Categoria"
          value={params.get('categoria') ?? ''}
          onChange={(e) => mudar({ categoria: e.target.value, page: '' })}
        >
          <option value="">Todas as categorias</option>
          {opcoes.data?.categorias.map((x) => (
            <option key={x.id} value={x.id}>
              {x.nome}
            </option>
          ))}
        </select>
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {opcoes.data?.pode_criar && (
          <Link to="/glossario/novo" className="botao-principal">
            + Novo termo
          </Link>
        )}
      </div>
      {lista.data?.count === 0 && <p className="vazio-lista">Nenhum termo encontrado.</p>}
      {lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>{nomeCol('termo', 'Termo')}</th>
              <th>{nomeCol('categoria', 'Categoria')}</th>
              <th>{nomeCol('descricao', 'Descrição')}</th>
              <CabecalhosCp campos={cp.colunas} />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((r) => (
              <tr key={r.id} onClick={() => navegar(`/glossario/${r.id}`)}>
                <td data-rotulo="Termo" className="celula-principal">
                  <Link to={`/glossario/${r.id}`} onClick={(e) => e.stopPropagation()}>
                    {r.termo}
                  </Link>
                </td>
                <td data-rotulo="Categoria">{r.categoria_nome ?? '—'}</td>
                <td data-rotulo="Descrição">{resumo(r.descricao) || '—'}</td>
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

export function TermoConsulta() {
  const { id = '' } = useParams()
  const navegar = useNavigate()
  const qc = useQueryClient()
  const [eliminarAberto, setEliminarAberto] = useState(false)
  const { data: r, error, isLoading } = useQuery({ queryKey: ['glossario', id], queryFn: () => glossarioApi.obter(id) })
  const eliminar = useMutation({
    mutationFn: () => glossarioApi.eliminar(Number(id)),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['glossario'] })
      navegar('/glossario', { replace: true })
    },
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (error instanceof ErroApi && error.estado === 404)
    return <p className="aviso">Termo não encontrado ou sem acesso.</p>
  if (!r) return <p className="erro">Não foi possível carregar o termo.</p>
  const registo = comNomes(r)
  function desenharCampo(k: string): ReactNode {
    const q = CAMPOS.find((x) => x.campo === k)
    return q ? <VerCampoQ c={q} registo={registo} /> : null
  }
  return (
    <div className="ficha">
      <CabecalhoRegisto
        modulo="Glossário"
        caminho="/glossario"
        referencia={r.referencia}
        titulo={r.termo}
        acoes={
          <>
            {r.acoes.eliminar && (
              <button className="botao-secundario" onClick={() => setEliminarAberto(true)}>
                Eliminar
              </button>
            )}
            {r.acoes.editar && (
              <Link to={`/glossario/${r.id}/editar`} className="botao-principal">
                Editar
              </Link>
            )}
          </>
        }
      />
      <BlocosConfiguraveis
        def={ECRA_GLOSSARIO}
        modo="ver"
        registo={comoRegistoCp(r)}
        campo={desenharCampo}
        abertoInicial={(b) => (b.chave === 'observacoes' ? !!r.observacoes : true)}
      />
      <Bloco titulo="Histórico" abertoInicial={false}>
        {() => (
          <>
            <HistoricoRegisto
              chave={['glossario', r.id, 'historico']}
              obter={() => glossarioApi.historico(r.id)}
              nomesCampos={{}}
            />
            <p className="ajuda">Criado em {momentoPt(r.criado_em)}</p>
          </>
        )}
      </Bloco>
      <Dialogo
        titulo="Eliminar termo"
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
        <p>O termo «{r.termo}» vai para a lixeira, de onde pode ser recuperado.</p>
      </Dialogo>
    </div>
  )
}

function Formulario({ r }: { r?: Termo }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: ['glossario', 'opcoes'], queryFn: glossarioApi.opcoes, staleTime: 60_000 })
  const inicial = useMemo(() => valoresQualificacao(CAMPOS, r ? comNomes(r) : undefined), [r])
  const [v, setV] = useState(inicial)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [aGravar, setAGravar] = useState(false)
  const cp = usePersonalizados(ECRA_GLOSSARIO, comoRegistoCp(r))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(inicial) || cp.alterado)
  const ctxQ = {
    todos: CAMPOS,
    valores: v,
    aoMudar: (k: string, x: string) => setV((a) => ({ ...a, [k]: x })),
    opcoes: opcoes.data as unknown as Opcoes | undefined,
    erros,
    nomesAtuais: r ? comNomes(r).nomes : undefined,
  }
  function desenharCampo(k: string): ReactNode {
    const q = CAMPOS.find((x) => x.campo === k)
    return q ? <EditarCampoQ c={q} ctx={ctxQ} /> : null
  }

  async function submeter(e: FormEvent) {
    e.preventDefault()
    setAGravar(true)
    setErros({})
    setErroGeral(null)
    const corpo = { ...qualificacaoParaApi(CAMPOS, v), campos_personalizados: cp.paraApi() }
    try {
      const novo = r
        ? await glossarioApi.atualizar(r.id, { ...corpo, versao: r.versao })
        : await glossarioApi.criar(corpo)
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['glossario'] })
      qc.setQueryData(['glossario', String(novo.id)], novo)
      navegar(`/glossario/${novo.id}`, { replace: !r })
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
        modulo="Glossário"
        caminho="/glossario"
        referencia={r?.referencia ?? 'Novo'}
        titulo={r ? 'Editar termo' : 'Novo termo'}
      />
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}
        </p>
      )}
      <BlocosConfiguraveis
        def={ECRA_GLOSSARIO}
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
          onClick={() => navegar(r ? `/glossario/${r.id}` : '/glossario')}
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

export const TermoNovo = () => <Formulario />

export function TermoEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({ queryKey: ['glossario', id], queryFn: () => glossarioApi.obter(id) })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data) return <p className="aviso">Termo não encontrado ou sem acesso.</p>
  if (!data.acoes.editar) return <p className="aviso">Não tem permissão para editar este termo.</p>
  return <Formulario r={data} key={data.versao} />
}
