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
import { guioesApi, NAO_RECOMENDADO, opcoesAngariacao, type Guiao } from './api'
import { AvisoNaoRecomendado, EditorPassos, EditorTextos, HistoricoConteudo, TextoCampos } from './comum'
import { ECRA_GUIAO } from './disposicao'

const useOpcoes = () => useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })

export function GuioesLista() {
  const { params, mudar, termo, setTermo, consulta } = useListaFiltrada()
  const opcoes = useOpcoes()
  const cp = useCamposLista('guioes')
  const { data = [] } = useQuery({
    queryKey: ['angariacao', 'guioes', consulta],
    queryFn: () => guioesApi.listar(consulta),
  })
  const grupos = new Map<string, Guiao[]>()
  for (const g of data) {
    const k = g.categoria_nome ?? 'Sem categoria'
    grupos.set(k, [...(grupos.get(k) ?? []), g])
  }
  return (
    <>
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar guiões"
          placeholder="Pesquisar pelo título ou situação"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        <select
          aria-label="Categoria"
          value={params.get('lista') ?? ''}
          onChange={(e) => mudar({ lista: e.target.value })}
        >
          <option value="">Todas as categorias</option>
          {(opcoes.data?.categorias ?? []).map((c) => (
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
            Mostrar desativados
          </label>
        )}
        <FiltrosCp campos={cp.filtros} params={params} mudar={mudar} />
        {opcoes.data?.pode_criar && (
          <Link className="botao-principal" to="/angariacao/guioes/novo">
            Novo guião
          </Link>
        )}
      </div>
      {[...grupos.entries()].map(([cat, lista]) => (
        <section key={cat} className="quadro-painel">
          <h2>{cat}</h2>
          <ul className="lista-cartoes">
            {lista.map((g) => (
              <li key={g.id} className={g.origem_categoria === NAO_RECOMENDADO ? 'cartao-perigo' : ''}>
                <Link to={`/angariacao/guioes/${g.id}`}>
                  <strong>{g.titulo}</strong>
                </Link>
                {g.origem_categoria === NAO_RECOMENDADO && (
                  <span className="etiqueta etiqueta-perigo">Não recomendado</span>
                )}
                {!g.ativo && <span className="etiqueta etiqueta-neutra">Desativado</span>}
                <small className="ajuda">{g.quando_usar}</small>
                <ValoresCp campos={cp.colunas} linha={g} />
              </li>
            ))}
          </ul>
        </section>
      ))}
      {data.length === 0 && <p className="vazio-lista">Nenhum guião encontrado.</p>}
    </>
  )
}

export function Conversa({ passos }: { passos: Guiao['passos'] }) {
  return (
    <ol className="conversa">
      {passos.map((p, i) => (
        <li key={i} className={`passo-${p.tipo}`}>
          {p.tipo === 'nota' && <strong>Nota: </strong>}
          <TextoCampos texto={p.texto} />
        </li>
      ))}
    </ol>
  )
}

function camposGuiao(g: Guiao) {
  return (k: string): ReactNode => {
    switch (k) {
      case 'titulo':
        return <Dado rotulo="Título">{g.titulo}</Dado>
      case 'categoria':
        return <Dado rotulo="Categoria">{g.categoria_nome}</Dado>
      case 'origem':
        return <Dado rotulo="Origem">{g.origem_nome}</Dado>
      case 'fontes':
        return <Dado rotulo="Fontes (gravações)">{g.fontes_nomes.join(', ')}</Dado>
      case 'quando_usar':
        return (
          <Dado rotulo="Quando usar" largo>
            {g.quando_usar}
          </Dado>
        )
      case 'ativo':
        return <Dado rotulo="Ativo">{g.ativo ? 'Sim' : 'Não'}</Dado>
      case 'ordem':
        return null
      case 'passos':
        return (
          <Dado rotulo="Passos da conversa" largo>
            {g.passos.length ? <Conversa passos={g.passos} /> : null}
          </Dado>
        )
      case 'texto_carta':
        return g.texto_carta ? (
          <Dado rotulo="Texto da carta / mensagem" largo>
            <span className="texto-livre">
              <TextoCampos texto={g.texto_carta} />
            </span>
          </Dado>
        ) : null
      case 'se_recusar':
        return g.se_recusar ? (
          <Dado rotulo="Se recusar" largo>
            <TextoCampos texto={g.se_recusar} />
          </Dado>
        ) : null
      case 'pontos_chave':
        return g.pontos_chave.length ? (
          <Dado rotulo="Pontos-chave" largo>
            <ul>
              {g.pontos_chave.map((p, i) => (
                <li key={i}>{p}</li>
              ))}
            </ul>
          </Dado>
        ) : null
      case 'cuidado':
        return g.cuidado && g.origem_categoria !== NAO_RECOMENDADO ? (
          <Dado rotulo="Cuidado" largo>
            {g.cuidado}
          </Dado>
        ) : null
      case 'alternativa_honesta':
        return g.alternativa_honesta && g.origem_categoria !== NAO_RECOMENDADO ? (
          <Dado rotulo="Alternativa honesta" largo>
            {g.alternativa_honesta}
          </Dado>
        ) : null
    }
    return null
  }
}

function textoParaCopiar(g: Guiao) {
  const falas = g.passos.filter((p) => p.tipo === 'fala').map((p) => p.texto)
  return [...falas, g.texto_carta].filter(Boolean).join('\n\n')
}

export function GuiaoFicha() {
  const { id = '' } = useParams()
  const [copiado, setCopiado] = useState(false)
  const { data: g, isLoading } = useQuery({
    queryKey: ['angariacao', 'guioes', id],
    queryFn: () => guioesApi.obter(id),
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!g) return <p className="aviso">Guião não encontrado.</p>
  return (
    <div className="ficha">
      <CabecalhoRegisto
        modulo="Apoio à Angariação"
        caminho="/angariacao/guioes"
        referencia={g.referencia}
        titulo={g.titulo}
        etiqueta={
          g.origem_categoria === NAO_RECOMENDADO
            ? { texto: 'Não recomendado', tipo: 'perigo' }
            : !g.ativo
              ? { texto: 'Desativado', tipo: 'neutra' }
              : undefined
        }
        acoes={
          <>
            <button
              className="botao-secundario"
              onClick={async () => {
                await navigator.clipboard?.writeText(textoParaCopiar(g))
                setCopiado(true)
              }}
            >
              {copiado ? 'Copiado' : 'Copiar texto'}
            </button>
            {g.acoes.editar && (
              <Link className="botao-principal" to={`/angariacao/guioes/${g.id}/editar`}>
                Editar
              </Link>
            )}
          </>
        }
      />
      {g.origem_categoria === NAO_RECOMENDADO && (
        <AvisoNaoRecomendado cuidado={g.cuidado} alternativa={g.alternativa_honesta} />
      )}
      <BlocosConfiguraveis def={ECRA_GUIAO} modo="ver" registo={comoRegistoCp(g)} campo={camposGuiao(g)} />
      <HistoricoConteudo
        api={guioesApi}
        obj={g}
        chave="guioes"
        mostrar={(v) => (
          <>
            <h3>{v.titulo}</h3>
            <Conversa passos={v.passos} />
            {v.texto_carta && <p className="texto-livre">{v.texto_carta}</p>}
          </>
        )}
      />
    </div>
  )
}

const NOVO: Partial<Guiao> = {
  titulo: '',
  categoria: null,
  origem: null,
  fontes: [],
  quando_usar: '',
  passos: [],
  texto_carta: '',
  se_recusar: '',
  pontos_chave: [],
  cuidado: '',
  alternativa_honesta: '',
  ativo: true,
  ordem: 0,
}

export function GuiaoNovo() {
  return <FormGuiao inicial={NOVO} />
}

export function GuiaoEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({ queryKey: ['angariacao', 'guioes', id], queryFn: () => guioesApi.obter(id) })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data?.acoes.editar) return <p className="aviso">Não tem permissão para alterar este guião.</p>
  return <FormGuiao key={data.versao} guiao={data} inicial={data} />
}

function FormGuiao({ guiao, inicial }: { guiao?: Guiao; inicial: Partial<Guiao> }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const opcoes = useOpcoes()
  const [v, setV] = useState<Partial<Guiao>>(inicial)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const cp = usePersonalizados(ECRA_GUIAO, comoRegistoCp(guiao))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(inicial) || cp.alterado)
  const m = <K extends keyof Guiao>(k: K, x: Guiao[K]) => setV((a) => ({ ...a, [k]: x }))
  const o = opcoes.data

  async function gravar(e: FormEvent) {
    e.preventDefault()
    setErros({})
    setErroGeral(null)
    const corpo = {
      titulo: v.titulo,
      categoria: v.categoria,
      origem: v.origem,
      fontes: v.fontes,
      quando_usar: v.quando_usar,
      passos: v.passos,
      texto_carta: v.texto_carta,
      se_recusar: v.se_recusar,
      pontos_chave: v.pontos_chave,
      cuidado: v.cuidado,
      alternativa_honesta: v.alternativa_honesta,
      ativo: v.ativo,
      ordem: v.ordem,
      campos_personalizados: cp.paraApi(),
    }
    try {
      const r = guiao
        ? await guioesApi.atualizar(guiao.id, { ...corpo, versao: guiao.versao })
        : await guioesApi.criar(corpo)
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['angariacao'] })
      navegar(`/angariacao/guioes/${r.id}`, { replace: !guiao })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos as Record<string, string[]>)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    }
  }

  function campo(k: string): ReactNode {
    switch (k) {
      case 'titulo':
        return (
          <CampoTexto
            rotulo="Título"
            required
            largo
            value={v.titulo ?? ''}
            onChange={(e) => m('titulo', e.target.value)}
            erro={erros.titulo}
          />
        )
      case 'categoria':
        return (
          <CampoSelecao
            rotulo="Categoria"
            vazio="—"
            value={v.categoria ?? ''}
            onChange={(e) => m('categoria', e.target.value ? Number(e.target.value) : null)}
            opcoes={(o?.categorias ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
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
      case 'quando_usar':
        return (
          <CampoAreaTexto
            rotulo="Quando usar"
            value={v.quando_usar ?? ''}
            onChange={(e) => m('quando_usar', e.target.value)}
          />
        )
      case 'ativo':
        return <CampoCaixa rotulo="Ativo" checked={v.ativo ?? true} onChange={(e) => m('ativo', e.target.checked)} />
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
      case 'passos':
        return <EditorPassos valores={v.passos ?? []} aoMudar={(x) => m('passos', x)} />
      case 'texto_carta':
        return (
          <CampoAreaTexto
            rotulo="Texto da carta / mensagem"
            rows={8}
            value={v.texto_carta ?? ''}
            onChange={(e) => m('texto_carta', e.target.value)}
          />
        )
      case 'se_recusar':
        return (
          <CampoAreaTexto
            rotulo="Se recusar"
            value={v.se_recusar ?? ''}
            onChange={(e) => m('se_recusar', e.target.value)}
          />
        )
      case 'pontos_chave':
        return (
          <EditorTextos
            rotulo="Pontos-chave"
            nome="ponto"
            valores={v.pontos_chave ?? []}
            aoMudar={(x) => m('pontos_chave', x)}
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
      case 'alternativa_honesta':
        return (
          <CampoAreaTexto
            rotulo="Alternativa honesta"
            value={v.alternativa_honesta ?? ''}
            onChange={(e) => m('alternativa_honesta', e.target.value)}
          />
        )
    }
    return null
  }

  return (
    <form className="ficha ficha-edicao" onSubmit={gravar} noValidate>
      <CabecalhoRegisto
        modulo="Apoio à Angariação"
        caminho="/angariacao/guioes"
        referencia={guiao?.referencia ?? 'Novo'}
        titulo={guiao ? 'Editar guião' : 'Novo guião'}
      />
      <p className="ajuda">
        As alterações guardam sempre a versão anterior: pode ver e voltar a ela em «Versões», na ficha do guião.
      </p>
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}{' '}
          {Object.entries(erros)
            .filter(([k]) => ['passos', 'pontos_chave'].includes(k))
            .map(([, e]) => e)
            .join(' ')}
        </p>
      )}
      <BlocosConfiguraveis def={ECRA_GUIAO} modo="editar" personalizados={cp} campo={campo} erros={erros} />
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => navegar(guiao ? `/angariacao/guioes/${guiao.id}` : '/angariacao/guioes')}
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
