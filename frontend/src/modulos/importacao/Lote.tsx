import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import {
  ficheirosDaSessao,
  importacaoApi,
  NOMES_ESTADO_LINHA,
  type Campo,
  type Filtros,
  type Linha,
  type LoteDetalhe,
  type Progresso,
} from './api'

const texto = (e: unknown) =>
  e instanceof ErroApi ? Object.values(e.campos).flat().join(' ') || e.message : e ? 'Ocorreu um erro.' : null

const ROTULOS_LINK: Record<string, string> = {
  entidades: 'entidades',
  imoveis: 'imoveis',
  oportunidades: 'oportunidades',
  procuras: 'procuras',
  angariacoes: 'angariacoes',
  visitas: 'visitas',
  propostas: 'propostas',
}

function Barra({ feito, total, rotulo }: { feito: number; total: number; rotulo: string }) {
  return (
    <div className="progresso-importacao">
      <progress max={total || 1} value={feito} aria-label={rotulo} /> {rotulo}: {feito} de {total}
    </div>
  )
}

function Resumo({ r }: { r: Record<string, number> }) {
  const itens = Object.entries(r)
  if (!itens.length) return null
  return (
    <ul className="resumo-importacao">
      {itens.map(([k, n]) => (
        <li key={k}>
          <strong>{n}</strong> {NOMES_ESTADO_LINHA[k] ?? k}
        </li>
      ))}
    </ul>
  )
}

/** Passo 1: que coluna vai para que campo, valores fixos, filtros (categorias e período). */
function Mapeamento({ lote, aoGuardar }: { lote: LoteDetalhe; aoGuardar: () => void }) {
  const qc = useQueryClient()
  const [m, setM] = useState(lote.mapeamento)
  const [fixos, setFixos] = useState(lote.fixos)
  const [filtros, setFiltros] = useState<Filtros>(lote.filtros)
  const [origem, setOrigem] = useState(lote.origem_descricao)
  const [novoFixo, setNovoFixo] = useState('')
  const modelos = useQuery({
    queryKey: ['importacao', 'modelos', lote.destino],
    queryFn: () => importacaoApi.modelos(lote.destino),
  })
  const guardar = useMutation({
    mutationFn: () => importacaoApi.configurar(lote.id, { mapeamento: m, fixos, filtros, origem_descricao: origem }),
    onSuccess: (l) => {
      qc.setQueryData(['importacao', 'lote', String(lote.id)], l)
      aoGuardar()
    },
  })
  const guardarModelo = useMutation({
    mutationFn: (nome: string) =>
      importacaoApi.guardarModelo({
        nome,
        destino: lote.destino,
        fixos,
        mapeamento: Object.fromEntries(Object.entries(m).map(([c, campo]) => [lote.cabecalhos[Number(c)], campo])),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['importacao', 'modelos'] }),
  })
  const trocarFolha = useMutation({
    mutationFn: (folha: string) => importacaoApi.trocarFolha(lote.id, ficheirosDaSessao.get(lote.id)!, folha),
    onSuccess: (l) => {
      qc.setQueryData(['importacao', 'lote', String(lote.id)], l)
      setM(l.mapeamento)
    },
  })
  const campos = lote.campos
  const nomeCampo = (c: string) => campos.find((x) => x.campo === c)?.nome ?? c
  const usados = new Set(Object.values(m).filter(Boolean))
  const obrigatoriosEmFalta = campos.filter(
    (c) => c.obrigatorio && !usados.has(c.campo) && !fixos[c.campo] && c.campo !== 'id_externo',
  )
  const colunas = lote.cabecalhos.map((h, i) => ({ valor: i, nome: h }))
  const opcoesCampo = (atual: string) =>
    campos
      .filter((c: Campo) => c.campo === atual || !usados.has(c.campo))
      .map((c) => ({ valor: c.campo, nome: c.nome }))

  function aplicarModelo(id: string) {
    const md = modelos.data?.find((x) => String(x.id) === id)
    if (!md) return
    const novo: Record<string, string> = {}
    lote.cabecalhos.forEach((h, i) => {
      if (md.mapeamento[h]) novo[String(i)] = md.mapeamento[h]
    })
    setM(novo)
    setFixos(md.fixos)
  }

  return (
    <section className="quadro-painel">
      <h2>1. Colunas e campos</h2>
      {lote.folhas.length > 1 && (
        <div className="grelha-campos">
          {ficheirosDaSessao.has(lote.id) ? (
            <CampoSelecao
              rotulo="Folha do Excel"
              value={lote.folha}
              onChange={(e) => trocarFolha.mutate(e.target.value)}
              opcoes={lote.folhas.map((f) => ({ valor: f, nome: f }))}
            />
          ) : (
            <p className="ajuda">
              Folha «{lote.folha}». Para usar outra folha, carregue o ficheiro de novo e escolha a folha a seguir.
            </p>
          )}
        </div>
      )}
      <p className="ajuda">
        O CRM sugere os campos pelos nomes das colunas. Confirme cada uma; escolha «não importar» nas que não
        interessam. O «Id externo» serve para ligar registos de outro lote (ex.: o proprietário de um imóvel).
      </p>
      <div className="grelha-campos">
        {!!modelos.data?.length && (
          <CampoSelecao
            rotulo="Usar um mapeamento guardado"
            vazio="—"
            value=""
            onChange={(e) => aplicarModelo(e.target.value)}
            opcoes={modelos.data.map((x) => ({ valor: x.id, nome: x.nome }))}
          />
        )}
        <CampoTexto rotulo="Origem dos dados" value={origem} onChange={(e) => setOrigem(e.target.value)} />
      </div>
      <div className="tabela-rolar">
        <table className="tabela tabela-compacta">
          <thead>
            <tr>
              <th>Coluna do ficheiro</th>
              <th>Exemplos</th>
              <th>Campo do CRM</th>
            </tr>
          </thead>
          <tbody>
            {lote.cabecalhos.map((h, i) => (
              <tr key={i}>
                <td>{h}</td>
                <td className="ajuda">
                  {lote.amostra
                    .map((l) => l[i])
                    .filter(Boolean)
                    .slice(0, 3)
                    .join(' · ')}
                </td>
                <td>
                  <select
                    aria-label={`Campo para a coluna ${h}`}
                    value={m[String(i)] ?? ''}
                    onChange={(e) => setM({ ...m, [String(i)]: e.target.value })}
                  >
                    <option value="">— não importar —</option>
                    {opcoesCampo(m[String(i)] ?? '').map((o) => (
                      <option key={o.valor} value={o.valor}>
                        {o.nome}
                      </option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>Valores iguais para todas as linhas</h3>
      <p className="ajuda">
        Ex.: Operação = Venda, Responsável = o seu nome. Só se aplica às linhas sem valor nessa coluna.
      </p>
      <ul className="lista-relacoes">
        {Object.entries(fixos).map(([c, v]) => (
          <li key={c}>
            <span>{nomeCampo(c)}</span>
            <input
              aria-label={`Valor de ${nomeCampo(c)}`}
              value={v}
              onChange={(e) => setFixos({ ...fixos, [c]: e.target.value })}
            />
            <button
              type="button"
              className="ligacao-botao"
              onClick={() => setFixos(Object.fromEntries(Object.entries(fixos).filter(([k]) => k !== c)))}
            >
              Retirar
            </button>
          </li>
        ))}
      </ul>
      <CampoSelecao
        rotulo="Acrescentar valor fixo"
        vazio="— escolha o campo —"
        value={novoFixo}
        onChange={(e) => {
          if (e.target.value) setFixos({ ...fixos, [e.target.value]: '' })
          setNovoFixo('')
        }}
        opcoes={campos
          .filter((c) => !(c.campo in fixos) && c.campo !== 'id_externo')
          .map((c) => ({ valor: c.campo, nome: c.nome }))}
      />

      <h3>Escolher o que importar</h3>
      <div className="grelha-campos">
        <CampoSelecao
          rotulo="Só as linhas cuja coluna…"
          vazio="(todas as linhas)"
          value={filtros.categoria?.coluna ?? ''}
          onChange={(e) =>
            setFiltros({
              ...filtros,
              categoria:
                e.target.value === ''
                  ? undefined
                  : { coluna: Number(e.target.value), valores: filtros.categoria?.valores ?? [] },
            })
          }
          opcoes={colunas}
        />
        {filtros.categoria && (
          <CampoTexto
            rotulo="…tem um destes valores (separados por ;)"
            value={filtros.categoria.valores.join('; ')}
            onChange={(e) =>
              setFiltros({
                ...filtros,
                categoria: { ...filtros.categoria!, valores: e.target.value.split(';').map((x) => x.trim()) },
              })
            }
          />
        )}
        <CampoSelecao
          rotulo="Período pela coluna de data"
          vazio="(qualquer data)"
          value={filtros.periodo?.coluna ?? ''}
          onChange={(e) =>
            setFiltros({
              ...filtros,
              periodo: e.target.value === '' ? undefined : { ...filtros.periodo, coluna: Number(e.target.value) },
            })
          }
          opcoes={colunas}
        />
        {filtros.periodo && (
          <>
            <CampoTexto
              rotulo="De"
              type="date"
              value={filtros.periodo.de ?? ''}
              onChange={(e) => setFiltros({ ...filtros, periodo: { ...filtros.periodo!, de: e.target.value } })}
            />
            <CampoTexto
              rotulo="Até"
              type="date"
              value={filtros.periodo.ate ?? ''}
              onChange={(e) => setFiltros({ ...filtros, periodo: { ...filtros.periodo!, ate: e.target.value } })}
            />
          </>
        )}
      </div>

      {obrigatoriosEmFalta.length > 0 && (
        <p className="aviso">
          Campos obrigatórios sem coluna nem valor fixo: {obrigatoriosEmFalta.map((c) => c.nome).join(', ')}. As linhas
          sem eles vão aparecer com erro.
        </p>
      )}
      {texto(guardar.error ?? trocarFolha.error ?? guardarModelo.error) && (
        <p className="erro" role="alert">
          {texto(guardar.error ?? trocarFolha.error ?? guardarModelo.error)}
        </p>
      )}
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => {
            const nome = window.prompt('Nome do mapeamento (ex.: Contactos do Outlook)')
            if (nome) guardarModelo.mutate(nome)
          }}
        >
          Guardar mapeamento
        </button>
        <button type="button" className="botao-principal" disabled={guardar.isPending} onClick={() => guardar.mutate()}>
          Guardar e ver a prévia
        </button>
      </div>
    </section>
  )
}

function Decisao({ lote, lin, aoMudar }: { lote: LoteDetalhe; lin: Linha; aoMudar: () => void }) {
  const decidir = useMutation({
    mutationFn: (v: string) => {
      const [decisao, id] = v.split(':')
      return importacaoApi.decidir(lote.id, { linha: lin.numero, decisao, existente_id: id ? Number(id) : null })
    },
    onSuccess: aoMudar,
  })
  if (lote.estado !== 'em_revisao') return null
  const opcoes = [
    { valor: 'criar', nome: 'Criar mesmo assim' },
    { valor: 'ignorar', nome: 'Não importar' },
    ...lin.duplicados.flatMap((d) =>
      d.id
        ? [
            { valor: `ligar:${d.id}`, nome: `Usar ${d.referencia} (sem alterar)` },
            { valor: `completar:${d.id}`, nome: `Completar ${d.referencia} (só campos vazios)` },
          ]
        : d.linha
          ? [{ valor: 'ligar', nome: `Usar o da linha ${d.linha}` }]
          : [],
    ),
  ]
  const atual = lin.decisao ? (lin.existente_id ? `${lin.decisao}:${lin.existente_id}` : lin.decisao) : ''
  return (
    <select
      aria-label={`Decisão da linha ${lin.numero}`}
      value={atual}
      onChange={(e) => decidir.mutate(e.target.value)}
    >
      <option value="">— decidir —</option>
      {opcoes.map((o) => (
        <option key={o.valor} value={o.valor}>
          {o.nome}
        </option>
      ))}
    </select>
  )
}

/** Passo 2 e seguintes: prévia, decisões, importação e relatório. */
function Previa({ lote, p }: { lote: LoteDetalhe; p: Progresso }) {
  const qc = useQueryClient()
  const [estado, setEstado] = useState('')
  const [pagina, setPagina] = useState(1)
  const [confirmar, setConfirmar] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const linhas = useQuery({
    queryKey: ['importacao', 'linhas', lote.id, estado, pagina, p.validadas, p.executadas, p.por_decidir],
    queryFn: () => importacaoApi.linhas(lote.id, estado, pagina),
  })
  const recarregar = () => qc.invalidateQueries({ queryKey: ['importacao'] })
  const indices = Object.entries(lote.mapeamento)
    .slice(0, 3)
    .map(([c]) => Number(c))
  const decidirTodas = useMutation({
    mutationFn: (decisao: string) => importacaoApi.decidir(lote.id, { todas: true, decisao }),
    onSuccess: recarregar,
  })

  async function executar() {
    setConfirmar(false)
    setErro(null)
    try {
      let r = await importacaoApi.executar(lote.id, true)
      qc.setQueryData(['importacao', 'lote', String(lote.id)], { ...lote, estado: r.estado, progresso: r })
      while (r.estado === 'a_executar') {
        r = await importacaoApi.executar(lote.id)
        qc.setQueryData(['importacao', 'lote', String(lote.id)], { ...lote, estado: r.estado, progresso: r })
      }
    } catch (e) {
      setErro(texto(e))
    }
    recarregar()
  }

  const aImportar = (p.resumo.valida ?? 0) + (p.resumo.duplicado ?? 0)
  return (
    <section className="quadro-painel">
      <h2>{lote.estado === 'concluido' ? '3. Resultado' : '2. Prévia'}</h2>
      {lote.estado === 'a_executar' && <Barra feito={p.executadas} total={p.total} rotulo="A importar" />}
      <Resumo r={p.resumo} />
      {lote.estado === 'em_revisao' && p.por_decidir > 0 && (
        <div className="aviso">
          <p>
            Há <strong>{p.por_decidir}</strong> possível(eis) duplicado(s) por decidir. O CRM nunca junta registos
            sozinho. Decida linha a linha, ou para todos de uma vez:
          </p>
          <button type="button" className="botao-secundario" onClick={() => decidirTodas.mutate('ignorar')}>
            Não importar nenhum
          </button>{' '}
          <button type="button" className="botao-secundario" onClick={() => decidirTodas.mutate('criar')}>
            Criar todos mesmo assim
          </button>
        </div>
      )}
      <div className="separadores" role="tablist" aria-label="Linhas por estado">
        {[['', 'Todas'], ...Object.keys(p.resumo).map((k) => [k, NOMES_ESTADO_LINHA[k] ?? k])].map(([k, n]) => (
          <button
            key={k}
            type="button"
            role="tab"
            aria-selected={estado === k}
            className={estado === k ? 'ativo' : ''}
            onClick={() => {
              setEstado(k)
              setPagina(1)
            }}
          >
            {n}
          </button>
        ))}
      </div>
      <div className="tabela-rolar">
        <table className="tabela tabela-compacta">
          <thead>
            <tr>
              <th>Linha</th>
              <th>Dados</th>
              <th>Estado</th>
              <th>Mensagens</th>
              <th>Decisão / registo</th>
            </tr>
          </thead>
          <tbody>
            {(linhas.data?.results ?? []).map((l) => (
              <tr key={l.id}>
                <td>{l.numero}</td>
                <td>
                  {indices
                    .map((i) => l.dados[i])
                    .filter(Boolean)
                    .join(' · ') || '—'}
                </td>
                <td>{l.estado_nome}</td>
                <td>
                  {[...l.erros, ...l.avisos].map((t, i) => (
                    <div key={i} className={l.erros.includes(t) ? 'erro' : 'ajuda'}>
                      {t}
                    </div>
                  ))}
                  {l.duplicados.map((d, i) => (
                    <div key={i} className="ajuda">
                      Semelhante a{' '}
                      {d.id ? (
                        <Link to={`/${ROTULOS_LINK[lote.destino]}/${d.id}`}>
                          {d.referencia} {d.nome}
                        </Link>
                      ) : (
                        `linha ${d.linha}`
                      )}{' '}
                      ({d.motivos.join(', ')})
                    </div>
                  ))}
                </td>
                <td>
                  {l.registo_id ? (
                    <Link to={`/${ROTULOS_LINK[lote.destino]}/${l.registo_id}`}>
                      {l.registo_referencia || l.registo_id}
                    </Link>
                  ) : l.estado === 'duplicado' ? (
                    <Decisao lote={lote} lin={l} aoMudar={recarregar} />
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {(linhas.data?.count ?? 0) > 50 && (
        <div className="paginacao">
          <button type="button" disabled={pagina === 1} onClick={() => setPagina(pagina - 1)}>
            Anterior
          </button>
          <span>
            Página {pagina} de {Math.ceil((linhas.data?.count ?? 0) / 50)}
          </span>
          <button
            type="button"
            disabled={pagina * 50 >= (linhas.data?.count ?? 0)}
            onClick={() => setPagina(pagina + 1)}
          >
            Seguinte
          </button>
        </div>
      )}
      {erro && (
        <p className="erro" role="alert">
          {erro}
        </p>
      )}
      <div className="barra-gravar">
        {(lote.estado === 'concluido' || lote.estado === 'a_executar' || lote.estado === 'cancelado') && (
          <button type="button" className="botao-secundario" onClick={() => void importacaoApi.relatorio(lote.id)}>
            Descarregar relatório (CSV)
          </button>
        )}
        {lote.estado === 'em_revisao' && (
          <button
            type="button"
            className="botao-principal"
            disabled={p.por_decidir > 0 || aImportar === 0}
            onClick={() => setConfirmar(true)}
          >
            Importar
          </button>
        )}
        {lote.estado === 'a_executar' && (
          <button type="button" className="botao-principal" onClick={() => void executar()}>
            Continuar a importação
          </button>
        )}
      </div>
      <Dialogo
        titulo="Confirmar a importação"
        aberto={confirmar}
        aoFechar={() => setConfirmar(false)}
        acoes={
          <>
            <button type="button" className="botao-secundario" onClick={() => setConfirmar(false)}>
              Cancelar
            </button>
            <button type="button" className="botao-principal" onClick={() => void executar()}>
              Sim, importar
            </button>
          </>
        }
      >
        <p>
          Vão ser tratadas <strong>{aImportar}</strong> linha(s) para {lote.destino_nome}. As linhas com erros não são
          importadas e ficam no relatório. Depois de começar, o lote já não se pode cancelar.
        </p>
      </Dialogo>
    </section>
  )
}

export function LoteImportacao() {
  const { id = '' } = useParams()
  const qc = useQueryClient()
  const {
    data: lote,
    isLoading,
    error,
  } = useQuery({ queryKey: ['importacao', 'lote', id], queryFn: () => importacaoApi.obter(id) })
  const [editar, setEditar] = useState(false)
  const [aValidar, setAValidar] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  async function validarTudo(l: LoteDetalhe) {
    setAValidar(true)
    setErro(null)
    try {
      let p = l.progresso
      while (p.validadas < p.total) {
        p = await importacaoApi.validar(l.id)
        qc.setQueryData(['importacao', 'lote', id], (x: LoteDetalhe | undefined) =>
          x ? { ...x, estado: p.estado, progresso: p } : x,
        )
      }
    } catch (e) {
      setErro(texto(e))
    }
    setAValidar(false)
    qc.invalidateQueries({ queryKey: ['importacao'] })
  }

  // Ao abrir um lote em revisão com a prévia a meio (ex.: página recarregada), continua a prévia.
  useEffect(() => {
    if (lote && lote.estado === 'em_revisao' && lote.progresso.validadas < lote.progresso.total && !aValidar && !erro)
      void validarTudo(lote)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lote?.estado, lote?.progresso.validadas])

  const cancelar = useMutation({
    mutationFn: () => importacaoApi.cancelar(Number(id)),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['importacao'] }),
  })
  const limpar = useMutation({
    mutationFn: () => importacaoApi.limpar(Number(id)),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['importacao'] }),
  })

  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (error || !lote) return <p className="aviso">Lote inexistente ou sem acesso.</p>
  const p = lote.progresso
  const mapear = lote.estado === 'carregado' || (editar && lote.estado === 'em_revisao')
  return (
    <div className="ficha importacao">
      <div className="cabecalho-ficha">
        <div>
          <p className="ficha-referencia">
            <Link to="/importacao">Importação</Link> / {lote.referencia}
          </p>
          <h2 className="ficha-titulo">
            {lote.nome_ficheiro} → {lote.destino_nome}{' '}
            <span className="etiqueta etiqueta-neutra">{lote.estado_nome}</span>
          </h2>
          <p className="ajuda">
            {lote.total_linhas} linha(s){lote.folha && ` · folha «${lote.folha}»`}
            {lote.origem_descricao && ` · origem: ${lote.origem_descricao}`}
          </p>
        </div>
        <div className="acoes-ficha">
          {lote.estado === 'em_revisao' && !editar && (
            <button type="button" className="botao-secundario" onClick={() => setEditar(true)}>
              Mudar colunas e filtros
            </button>
          )}
          {(lote.estado === 'carregado' || lote.estado === 'em_revisao') && (
            <button
              type="button"
              className="botao-secundario"
              onClick={() => window.confirm('Cancelar este lote? Nada foi importado.') && cancelar.mutate()}
            >
              Cancelar lote
            </button>
          )}
          {(lote.estado === 'concluido' || lote.estado === 'cancelado') && !lote.dados_limpos_em && (
            <button
              type="button"
              className="botao-secundario"
              onClick={() =>
                window.confirm('Apagar os dados do ficheiro guardados neste lote? Os registos importados ficam.') &&
                limpar.mutate()
              }
            >
              Apagar os dados do ficheiro
            </button>
          )}
        </div>
      </div>
      {lote.dados_limpos_em && (
        <p className="ajuda">Os dados do ficheiro já foram apagados deste lote; fica o resultado.</p>
      )}
      {mapear ? (
        <Mapeamento
          lote={lote}
          aoGuardar={() => {
            setEditar(false)
            qc.invalidateQueries({ queryKey: ['importacao'] })
          }}
        />
      ) : (
        <>
          {aValidar && <Barra feito={p.validadas} total={p.total} rotulo="A preparar a prévia" />}
          {erro && (
            <p className="erro" role="alert">
              {erro}
            </p>
          )}
          {lote.estado !== 'carregado' && <Previa lote={lote} p={p} />}
        </>
      )}
    </div>
  )
}
