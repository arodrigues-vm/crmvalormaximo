import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { FiltrosCp, ValoresCp } from '../../componentes/ColunasPersonalizadas'
import { useCamposLista } from '../../componentes/camposLista'
import { BlocosConfiguraveis } from '../../componentes/BlocosConfiguraveis'
import { CampoAreaTexto, CampoCaixa, CampoMultiplo, CampoSelecao, CampoTexto, Dado } from '../../componentes/campos'
import { CabecalhoRegisto } from '../../componentes/Ficha'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { NAO_RECOMENDADO, objecoesApi, opcoesAngariacao, type Caminho, type Objecao } from './api'
import { AvisoNaoRecomendado, EditorTextos, HistoricoConteudo, TextoCampos } from './comum'
import { ECRA_OBJECAO } from './disposicao'

const useOpcoes = () => useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })

export function ObjecoesLista() {
  const { params, mudar, termo, setTermo, consulta } = useListaFiltrada()
  const opcoes = useOpcoes()
  const cp = useCamposLista('objecoes')
  const { data = [] } = useQuery({
    queryKey: ['angariacao', 'objecoes', consulta],
    queryFn: () => objecoesApi.listar(consulta),
  })
  return (
    <>
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar objeções"
          placeholder="Pesquisar o que o cliente diz ou a resposta"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <select
          aria-label="Momento"
          value={params.get('lista') ?? ''}
          onChange={(e) => mudar({ lista: e.target.value })}
        >
          <option value="">Todos os momentos</option>
          {(opcoes.data?.momentos ?? []).map((c) => (
            <option key={c.id} value={c.id}>
              {c.nome}
            </option>
          ))}
        </select>
        {opcoes.data?.pode_editar && (
          <label className="caixa">
            <input
              type="checkbox"
              checked={params.get('inativos') === '1'}
              onChange={(e) => mudar({ inativos: e.target.checked ? '1' : '' })}
            />
            Mostrar desativadas
          </label>
        )}
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {opcoes.data?.pode_criar && (
          <Link className="botao-principal" to="/angariacao/objecoes/nova">
            Nova objeção
          </Link>
        )}
      </div>
      <ul className="lista-cartoes">
        {data.map((o) => (
          <li key={o.id} className={o.origem_categoria === NAO_RECOMENDADO ? 'cartao-perigo' : ''}>
            <Link to={`/angariacao/objecoes/${o.id}`}>
              <strong>«{o.objecao}»</strong>
            </Link>
            {o.momento_nome && <span className="etiqueta etiqueta-neutra">{o.momento_nome}</span>}
            {!o.ativo && <span className="etiqueta etiqueta-neutra">Desativada</span>}
            <small className="ajuda">{o.resposta.slice(0, 160)}</small>
            <ValoresCp campos={cp.colunas} linha={o} />
          </li>
        ))}
      </ul>
      {data.length === 0 && <p className="vazio-lista">Nenhuma objeção encontrada.</p>}
    </>
  )
}

function Passos({ passos }: { passos: string[] }) {
  return (
    <ol className="conversa">
      {passos.map((p, i) => (
        <li key={i} className="passo-fala">
          <TextoCampos texto={p} />
        </li>
      ))}
    </ol>
  )
}

function camposObjecao(o: Objecao) {
  return (k: string): ReactNode => {
    switch (k) {
      case 'objecao':
        return (
          <Dado rotulo="O que o cliente diz" largo>
            «{o.objecao}»
          </Dado>
        )
      case 'momento':
        return <Dado rotulo="Momento">{o.momento_nome}</Dado>
      case 'origem':
        return <Dado rotulo="Origem">{o.origem_nome}</Dado>
      case 'fontes':
        return <Dado rotulo="Fontes (gravações)">{o.fontes_nomes.join(', ')}</Dado>
      case 'guiao_relacionado':
        return o.guiao_relacionado ? (
          <Dado rotulo="Guião relacionado">
            <Link to={`/angariacao/guioes/${o.guiao_relacionado}`}>{o.guiao_relacionado_titulo}</Link>
          </Dado>
        ) : null
      case 'ativo':
        return <Dado rotulo="Ativa">{o.ativo ? 'Sim' : 'Não'}</Dado>
      case 'ordem':
        return null
      case 'resposta':
        return (
          <Dado rotulo="Resposta" largo>
            <TextoCampos texto={o.resposta} />
          </Dado>
        )
      case 'passos':
        return o.passos.length ? (
          <Dado rotulo="Passos seguintes" largo>
            <Passos passos={o.passos} />
          </Dado>
        ) : null
      case 'caminhos':
        return o.caminhos.length ? (
          <Dado rotulo="Caminhos por causa" largo>
            {o.caminhos.map((c, i) => (
              <details key={i} className="caminho">
                <summary>{c.causa}</summary>
                <Passos passos={c.passos} />
              </details>
            ))}
          </Dado>
        ) : null
      case 'porque_funciona':
        return o.porque_funciona ? (
          <Dado rotulo="Porque funciona" largo>
            {o.porque_funciona}
          </Dado>
        ) : null
      case 'nota':
        return o.nota ? (
          <Dado rotulo="Nota" largo>
            {o.nota}
          </Dado>
        ) : null
      case 'proximo_passo':
        return o.proximo_passo ? (
          <Dado rotulo="Próximo passo" largo>
            {o.proximo_passo}
          </Dado>
        ) : null
      case 'cuidado':
        return o.cuidado && o.origem_categoria !== NAO_RECOMENDADO ? (
          <Dado rotulo="Cuidado" largo>
            {o.cuidado}
          </Dado>
        ) : null
    }
    return null
  }
}

export function ObjecaoFicha() {
  const { id = '' } = useParams()
  const { data: o, isLoading } = useQuery({
    queryKey: ['angariacao', 'objecoes', id],
    queryFn: () => objecoesApi.obter(id),
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!o) return <p className="aviso">Objeção não encontrada.</p>
  return (
    <div className="ficha">
      <CabecalhoRegisto
        modulo="Apoio à Angariação"
        caminho="/angariacao/objecoes"
        referencia={o.referencia}
        titulo={`«${o.objecao}»`}
        etiqueta={o.origem_categoria === NAO_RECOMENDADO ? { texto: 'Não recomendado', tipo: 'perigo' } : undefined}
        acoes={
          o.acoes.editar ? (
            <Link className="botao-principal" to={`/angariacao/objecoes/${o.id}/editar`}>
              Editar
            </Link>
          ) : undefined
        }
      />
      {o.origem_categoria === NAO_RECOMENDADO && <AvisoNaoRecomendado cuidado={o.cuidado} />}
      <BlocosConfiguraveis def={ECRA_OBJECAO} modo="ver" registo={comoRegistoCp(o)} campo={camposObjecao(o)} />
      <HistoricoConteudo
        api={objecoesApi}
        obj={o}
        chave="objecoes"
        mostrar={(v) => (
          <>
            <h3>«{v.objecao}»</h3>
            <p>{v.resposta}</p>
            <Passos passos={v.passos} />
          </>
        )}
      />
    </div>
  )
}

function EditorCaminhos({ valores, aoMudar }: { valores: Caminho[]; aoMudar: (v: Caminho[]) => void }) {
  return (
    <fieldset className="editor-lista largo">
      <legend>Caminhos por causa</legend>
      {valores.map((c, i) => (
        <div key={i} className="caminho-editar">
          <CampoTexto
            rotulo={`Causa ${i + 1}`}
            largo
            value={c.causa}
            onChange={(e) => aoMudar(valores.map((x, j) => (j === i ? { ...x, causa: e.target.value } : x)))}
          />
          <EditorTextos
            rotulo={`Passos da causa ${i + 1}`}
            nome="passo"
            valores={c.passos}
            aoMudar={(p) => aoMudar(valores.map((x, j) => (j === i ? { ...x, passos: p } : x)))}
          />
          <button type="button" className="ligacao-botao" onClick={() => aoMudar(valores.filter((_, j) => j !== i))}>
            Tirar esta causa
          </button>
        </div>
      ))}
      <button
        type="button"
        className="botao-secundario"
        onClick={() => aoMudar([...valores, { causa: '', passos: [] }])}
      >
        + Acrescentar causa
      </button>
    </fieldset>
  )
}

const NOVA: Partial<Objecao> = {
  objecao: '',
  momento: null,
  origem: null,
  fontes: [],
  resposta: '',
  passos: [],
  caminhos: [],
  porque_funciona: '',
  nota: '',
  proximo_passo: '',
  cuidado: '',
  guiao_relacionado: null,
  ativo: true,
  ordem: 0,
}

export function ObjecaoNova() {
  return <FormObjecao inicial={NOVA} />
}

export function ObjecaoEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({
    queryKey: ['angariacao', 'objecoes', id],
    queryFn: () => objecoesApi.obter(id),
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data?.acoes.editar) return <p className="aviso">Não tem permissão para alterar esta objeção.</p>
  return <FormObjecao key={data.versao} objecao={data} inicial={data} />
}

function FormObjecao({ objecao, inicial }: { objecao?: Objecao; inicial: Partial<Objecao> }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const opcoes = useOpcoes()
  const [v, setV] = useState<Partial<Objecao>>(inicial)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const cp = usePersonalizados(ECRA_OBJECAO, comoRegistoCp(objecao))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(inicial) || cp.alterado)
  const m = <K extends keyof Objecao>(k: K, x: Objecao[K]) => setV((a) => ({ ...a, [k]: x }))
  const o = opcoes.data

  async function gravar(e: FormEvent) {
    e.preventDefault()
    setErros({})
    setErroGeral(null)
    const chaves = [
      'objecao',
      'momento',
      'origem',
      'fontes',
      'resposta',
      'passos',
      'caminhos',
      'porque_funciona',
      'nota',
      'proximo_passo',
      'cuidado',
      'guiao_relacionado',
      'ativo',
      'ordem',
    ] as const
    const corpo: Partial<Objecao> = Object.fromEntries(chaves.map((k) => [k, v[k]]))
    try {
      const r = objecao
        ? await objecoesApi.atualizar(objecao.id, {
            ...corpo,
            campos_personalizados: cp.paraApi(),
            versao: objecao.versao,
          })
        : await objecoesApi.criar({ ...corpo, campos_personalizados: cp.paraApi() })
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['angariacao'] })
      navegar(`/angariacao/objecoes/${r.id}`, { replace: !objecao })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos as Record<string, string[]>)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    }
  }

  function campo(k: string): ReactNode {
    switch (k) {
      case 'objecao':
        return (
          <CampoAreaTexto
            rotulo="O que o cliente diz"
            value={v.objecao ?? ''}
            onChange={(e) => m('objecao', e.target.value)}
            erro={erros.objecao}
          />
        )
      case 'momento':
        return (
          <CampoSelecao
            rotulo="Momento"
            vazio="—"
            value={v.momento ?? ''}
            onChange={(e) => m('momento', e.target.value ? Number(e.target.value) : null)}
            opcoes={(o?.momentos ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
          />
        )
      case 'origem':
        return (
          <CampoSelecao
            rotulo="Origem"
            vazio="—"
            value={v.origem ?? ''}
            onChange={(e) => m('origem', e.target.value ? Number(e.target.value) : null)}
            opcoes={(o?.origens ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
          />
        )
      case 'fontes':
        return (
          <CampoMultiplo
            rotulo="Fontes (gravações)"
            opcoes={o?.fontes ?? []}
            valores={v.fontes ?? []}
            aoMudar={(x) => m('fontes', x)}
          />
        )
      case 'guiao_relacionado':
        return (
          <CampoSelecao
            rotulo="Guião relacionado"
            vazio="—"
            value={v.guiao_relacionado ?? ''}
            onChange={(e) => m('guiao_relacionado', e.target.value ? Number(e.target.value) : null)}
            opcoes={(o?.guioes ?? []).map((x) => ({ valor: x.id, nome: x.titulo }))}
          />
        )
      case 'ativo':
        return <CampoCaixa rotulo="Ativa" checked={v.ativo ?? true} onChange={(e) => m('ativo', e.target.checked)} />
      case 'ordem':
        return (
          <CampoTexto
            rotulo="Ordem na lista"
            type="number"
            min={0}
            value={v.ordem ?? 0}
            onChange={(e) => m('ordem', Number(e.target.value))}
          />
        )
      case 'resposta':
        return (
          <CampoAreaTexto
            rotulo="Resposta"
            rows={5}
            value={v.resposta ?? ''}
            onChange={(e) => m('resposta', e.target.value)}
          />
        )
      case 'passos':
        return (
          <EditorTextos
            rotulo="Passos seguintes"
            nome="passo"
            linhas={3}
            valores={v.passos ?? []}
            aoMudar={(x) => m('passos', x)}
          />
        )
      case 'caminhos':
        return <EditorCaminhos valores={v.caminhos ?? []} aoMudar={(x) => m('caminhos', x)} />
      case 'porque_funciona':
        return (
          <CampoAreaTexto
            rotulo="Porque funciona"
            value={v.porque_funciona ?? ''}
            onChange={(e) => m('porque_funciona', e.target.value)}
          />
        )
      case 'nota':
        return <CampoAreaTexto rotulo="Nota" value={v.nota ?? ''} onChange={(e) => m('nota', e.target.value)} />
      case 'proximo_passo':
        return (
          <CampoAreaTexto
            rotulo="Próximo passo"
            value={v.proximo_passo ?? ''}
            onChange={(e) => m('proximo_passo', e.target.value)}
          />
        )
      case 'cuidado':
        return (
          <CampoAreaTexto
            rotulo="Cuidado / riscos"
            value={v.cuidado ?? ''}
            onChange={(e) => m('cuidado', e.target.value)}
          />
        )
    }
    return null
  }

  return (
    <form className="ficha ficha-edicao" onSubmit={gravar} noValidate>
      <CabecalhoRegisto
        modulo="Apoio à Angariação"
        caminho="/angariacao/objecoes"
        referencia={objecao?.referencia ?? 'Nova'}
        titulo={objecao ? 'Editar objeção' : 'Nova objeção'}
      />
      <p className="ajuda">As alterações guardam sempre a versão anterior (ver «Versões» na ficha).</p>
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral} {[erros.passos, erros.caminhos].flat().filter(Boolean).join(' ')}
        </p>
      )}
      <BlocosConfiguraveis def={ECRA_OBJECAO} modo="editar" personalizados={cp} campo={campo} erros={erros} />
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => navegar(objecao ? `/angariacao/objecoes/${objecao.id}` : '/angariacao/objecoes')}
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
