import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type CSSProperties, type ReactNode } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'

import { descarregar, ErroApi } from '../../../api/cliente'
import { CampoAreaTexto, CampoMultiplo, CampoSelecao, CampoTexto } from '../../../componentes/campos'
import { dataPt } from '../../../componentes/formatar'
import { cmiApi, relatorioApi, type Apresentacao, type Comparacao, type DadosRelatorio, type OpcoesCmi } from '../api'
import { BarraRepartida, BarrasHorizontais, ColunasMensais, Medidor } from './Graficos'
import { euros, eurosInteiros, numero } from './formato'
import { Partilhar } from './Partilhar'

/*
 * Relatório de atividade para os proprietários (D-71, D-73). Os números, os quadros do Resumo (com as cores) e os
 * agrupamentos vêm já calculados do servidor (`relatorio-proprietario/dados/`), com as mesmas regras do PDF (D-70):
 * nunca contactos dos interessados. A folha tem a síntese (1.ª parte: Resumo, gráficos, destaques de cada lista com
 * os registos mais recentes) e os anexos (registos completos); «Só a síntese» deixa os anexos de fora da impressão.
 */

const hoje = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Lisbon' })
const GUARDADO = 'relatorio-proprietarios:config'
const NOMES = [
  { valor: 'completo', nome: 'Nome completo' },
  { valor: 'anonimo', nome: 'Anónimos («Interessado 1»…)' },
]
const LISTAS = ['marketing', 'proximas', 'tarefas', 'visitas', 'propostas'] as const
const ANEXOS = [
  'imovel',
  'contrato',
  'contactos',
  'marketing',
  'proximas',
  'tarefas',
  'visitas',
  'opiniao',
  'propostas',
]

type Guardado = { seccoes?: string[]; nomes?: string; apresentacao?: Apresentacao }

function lerGuardado(): Guardado {
  try {
    return JSON.parse(localStorage.getItem(GUARDADO) ?? '{}')
  } catch {
    return {}
  }
}

export function RelatorioAngariacao() {
  const { id = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const guardado = lerGuardado()
  const cmi = useQuery({ queryKey: ['angariacoes', id], queryFn: () => cmiApi.obter(id) })
  const opcoes = useQuery({ queryKey: ['angariacoes', 'opcoes'], queryFn: cmiApi.opcoes, staleTime: 60_000 })
  const todas = opcoes.data?.seccoes_relatorio ?? []
  const [escolhidas, setEscolhidas] = useState<string[] | null>(guardado.seccoes ?? null)
  const [escolhaApresentacao, setApresentacao] = useState<Apresentacao | null>(guardado.apresentacao ?? null)
  const [mensagem, setMensagem] = useState('')
  const de = params.get('de') ?? cmi.data?.data_inicio ?? ''
  const ate = params.get('ate') ?? hoje()
  const nomes = params.get('nomes') ?? guardado.nomes ?? 'completo'
  const ativas = escolhidas ?? todas.map((s) => s.chave)
  const apresentacao = escolhaApresentacao ?? opcoes.data?.apresentacao_relatorio
  const consulta: Record<string, string> = { de, ate, nomes }
  if (escolhaApresentacao) consulta.apresentacao = JSON.stringify(escolhaApresentacao)
  const dados = useQuery<DadosRelatorio, ErroApi>({
    queryKey: ['angariacoes', id, 'relatorio', consulta],
    queryFn: () => relatorioApi.dados(id, consulta),
    enabled: !cmi.isLoading,
    placeholderData: keepPreviousData,
    retry: false,
  })
  const guardar = (novo: Guardado) => {
    try {
      localStorage.setItem(GUARDADO, JSON.stringify({ ...lerGuardado(), ...novo }))
    } catch {
      /* sem armazenamento: a escolha vale só nesta página */
    }
  }
  const mudarApresentacao = (a: Apresentacao | null) => {
    setApresentacao(a)
    guardar({ apresentacao: a ?? undefined })
  }
  const mudar = (k: string, v: string) =>
    setParams(
      (p) => {
        const n = new URLSearchParams(p)
        if (v) n.set(k, v)
        else n.delete(k)
        return n
      },
      { replace: true },
    )
  const qc = useQueryClient()
  const historicoMudou = () => qc.invalidateQueries({ queryKey: ['angariacoes', id, 'relatorio-historico'] })
  const imprimir = useMutation({
    mutationFn: () => relatorioApi.impresso(id, { de, ate, seccoes: ativas, nomes, apresentacao }),
    onSettled: () => {
      historicoMudou()
      window.print()
    },
  })
  const pdf = useMutation({
    mutationFn: () =>
      descarregar(`/api/angariacoes/${id}/relatorio-proprietario/`, {
        json: { de, ate, seccoes: ativas, mensagem, nomes, apresentacao },
      }),
    onSuccess: historicoMudou,
  })
  const erros = dados.error?.campos ?? {}

  return (
    <div className="relatorio-pagina">
      <aside className="relatorio-config" aria-label="Configurar o relatório">
        <Link to={`/angariacoes/${id}`} className="ligacao-secundaria">
          ← Voltar à angariação
        </Link>
        <h2>Configurar o relatório</h2>
        <CampoTexto
          rotulo="Desde"
          type="date"
          value={de}
          onChange={(e) => mudar('de', e.target.value)}
          erro={erros.de}
        />
        <CampoTexto
          rotulo="Até"
          type="date"
          value={ate}
          onChange={(e) => mudar('ate', e.target.value)}
          erro={erros.ate}
        />
        <CampoSelecao
          rotulo="Nomes dos interessados"
          value={nomes}
          onChange={(e) => {
            mudar('nomes', e.target.value)
            guardar({ nomes: e.target.value })
          }}
          opcoes={NOMES}
          ajuda="Nunca aparecem telefones, emails nem moradas."
        />
        <CampoMultiplo
          rotulo="Secções"
          opcoes={todas}
          valores={todas.filter((s) => ativas.includes(s.chave)).map((s) => s.id)}
          aoMudar={(ids) => {
            const novas = todas.filter((s) => ids.includes(s.id)).map((s) => s.chave)
            setEscolhidas(novas)
            guardar({ seccoes: novas })
          }}
        />
        {apresentacao && opcoes.data && (
          <>
            <EditorBlocos
              titulo="Quadros do Resumo: quais, ordem e cores"
              rotulo="Quadros visíveis"
              campo="quadros"
              catalogo={opcoes.data.quadros_relatorio ?? []}
              opcoes={opcoes.data}
              valor={apresentacao}
              padrao={opcoes.data.apresentacao_relatorio}
              aoMudar={mudarApresentacao}
              erro={erros.apresentacao?.join(' ')}
            />
            <EditorBlocos
              titulo="Atividade em destaque: quais, ordem e cores"
              rotulo="Cartões visíveis"
              campo="destaques"
              catalogo={opcoes.data.destaques_relatorio ?? []}
              opcoes={opcoes.data}
              valor={apresentacao}
              padrao={opcoes.data.apresentacao_relatorio}
              aoMudar={mudarApresentacao}
            />
          </>
        )}
        <CampoAreaTexto
          rotulo="Mensagem para os proprietários"
          rows={5}
          maxLength={3000}
          value={mensagem}
          onChange={(e) => setMensagem(e.target.value)}
          ajuda="Aparece no início. Por exemplo, um resumo e o próximo passo que sugere."
        />
        {apresentacao && (
          <CampoSelecao
            rotulo="Ao imprimir ou no PDF"
            value={apresentacao.extensao}
            opcoes={opcoes.data?.extensoes_relatorio ?? []}
            onChange={(e) =>
              mudarApresentacao({ ...apresentacao, extensao: e.target.value as Apresentacao['extensao'] })
            }
            ajuda="«Só a síntese» imprime a 1.ª parte (Resumo, gráficos e destaques). Os anexos continuam na ligação de consulta."
          />
        )}
        <div className="relatorio-botoes">
          <button
            className="botao-principal"
            disabled={!dados.data || imprimir.isPending}
            onClick={() => imprimir.mutate()}
          >
            Imprimir ou guardar em PDF
          </button>
          <button className="botao-secundario" disabled={pdf.isPending} onClick={() => pdf.mutate()}>
            {pdf.isPending ? 'A preparar…' : 'Descarregar PDF (o que segue no email)'}
          </button>
        </div>
        <p className="ajuda">
          Em «Imprimir», escolha a impressora ou <strong>Guardar como PDF</strong>. Leia o relatório antes de o enviar.
        </p>
        {pdf.error && <p className="erro">{pdf.error.message}</p>}
        <Partilhar
          id={id}
          config={{
            de: params.get('de') || null,
            ate: params.get('ate') || undefined,
            seccoes: ativas,
            nomes,
            mensagem,
            apresentacao,
          }}
        />
      </aside>

      <div className="relatorio-previsao">
        {dados.isError && !Object.keys(erros).length && <p className="erro">{dados.error.message}</p>}
        {!dados.data && !dados.isError && <p className="ajuda">A preparar o relatório…</p>}
        {dados.data && (
          <Folha
            d={dados.data}
            seccoes={ativas}
            mensagem={mensagem}
            fotografia={`/api/imoveis/${dados.data.titulo.imovel_id}/fotografia/?tamanho=miniatura`}
          />
        )}
      </div>
    </div>
  )
}

/** Quadros do Resumo (D-73) e cartões da «Atividade em destaque» (D-74): quais aparecem, por que ordem e com que
 * cor de fundo (lista configurável). */
function EditorBlocos({
  titulo,
  rotulo,
  campo,
  catalogo: lista,
  opcoes,
  valor,
  padrao,
  aoMudar,
  erro,
}: {
  titulo: string
  rotulo: string
  campo: 'quadros' | 'destaques'
  catalogo: { chave: string; nome: string }[]
  opcoes: OpcoesCmi
  valor: Apresentacao
  padrao?: Apresentacao
  aoMudar: (a: Apresentacao | null) => void
  erro?: string
}) {
  const catalogo = lista.map((q, i) => ({ id: i + 1, ...q }))
  const cores = (opcoes.cores_relatorio ?? []).map((c) => ({ valor: c.id, nome: c.nome }))
  const nome = (chave: string) => catalogo.find((q) => q.chave === chave)?.nome ?? chave
  const quadros = valor[campo] ?? padrao?.[campo] ?? []
  const alterar = (novos: Apresentacao['quadros']) => aoMudar({ ...valor, [campo]: novos })
  const alterado = padrao ? JSON.stringify(quadros) !== JSON.stringify(padrao[campo]) : false
  const mover = (i: number, passo: number) => {
    const novos = [...quadros]
    ;[novos[i], novos[i + passo]] = [novos[i + passo], novos[i]]
    alterar(novos)
  }
  return (
    <details className="relatorio-quadros">
      <summary>{titulo}</summary>
      <CampoMultiplo
        rotulo={rotulo}
        opcoes={catalogo}
        valores={catalogo.filter((q) => quadros.some((x) => x.chave === q.chave)).map((q) => q.id)}
        aoMudar={(ids) => {
          const escolhidos = catalogo.filter((q) => ids.includes(q.id)).map((q) => q.chave)
          const ficam = quadros.filter((q) => escolhidos.includes(q.chave))
          const novos = escolhidos
            .filter((c) => !ficam.some((q) => q.chave === c))
            .map((c) => ({ chave: c, cor: null }))
          alterar([...ficam, ...novos])
        }}
        erro={erro}
      />
      <ol className="relatorio-quadros-lista">
        {quadros.map((q, i) => (
          <li key={q.chave}>
            <span className="relatorio-quadro-nome">{nome(q.chave)}</span>
            <CampoSelecao
              rotulo={`Cor de «${nome(q.chave)}»`}
              value={q.cor ?? ''}
              vazio="Sem cor"
              opcoes={cores}
              onChange={(e) =>
                alterar(
                  quadros.map((x, k) => (k === i ? { ...x, cor: e.target.value ? Number(e.target.value) : null } : x)),
                )
              }
            />
            <span className="relatorio-quadro-ordem">
              <button
                type="button"
                className="botao-icone"
                aria-label={`Subir «${nome(q.chave)}»`}
                disabled={i === 0}
                onClick={() => mover(i, -1)}
              >
                ↑
              </button>
              <button
                type="button"
                className="botao-icone"
                aria-label={`Descer «${nome(q.chave)}»`}
                disabled={i === quadros.length - 1}
                onClick={() => mover(i, 1)}
              >
                ↓
              </button>
            </span>
          </li>
        ))}
      </ol>
      {alterado && padrao && (
        <button
          type="button"
          className="ligacao-secundaria"
          onClick={() => aoMudar({ ...valor, [campo]: padrao[campo] })}
        >
          {campo === 'quadros' ? 'Repor os quadros iniciais' : 'Repor os cartões iniciais'}
        </button>
      )}
    </details>
  )
}

function Seccao({ titulo, children, classe = '' }: { titulo: string; children: ReactNode; classe?: string }) {
  return (
    <section className={`rel-seccao ${classe}`}>
      <h2>{titulo}</h2>
      {children}
    </section>
  )
}

function Pares({ linhas }: { linhas: { rotulo: string; valor: string }[] }) {
  return (
    <dl className="rel-pares">
      {linhas.map((l) => (
        <div key={l.rotulo}>
          <dt>{l.rotulo}</dt>
          <dd>{l.valor}</dd>
        </div>
      ))}
    </dl>
  )
}

function Indicador({ valor, nome, detalhe, tom }: { valor: string; nome: string; detalhe?: string; tom: 1 | 2 | 3 }) {
  return (
    <div className={`rel-indicador tom-${tom}${valor.length > 9 ? ' longo' : ''}`}>
      <strong>{valor}</strong>
      <span>{nome}</span>
      {detalhe && <small>{detalhe}</small>}
    </div>
  )
}

const sim = (b: boolean) => (b ? 'Sim' : 'Não')

const TITULOS: Record<string, string> = {
  imovel: 'O imóvel',
  contrato: 'O contrato e o consultor',
  marketing: 'Ações de marketing realizadas',
  proximas: 'Próximas ações de marketing',
  tarefas: 'Outras tarefas',
  contactos: 'Contactos gerados',
  visitas: 'Visitas',
  opiniao: 'Opinião dos visitantes',
  propostas: 'Propostas recebidas',
}

export function Folha({
  d,
  seccoes,
  mensagem,
  fotografia,
  publico = false,
}: {
  d: DadosRelatorio
  seccoes: string[]
  mensagem: string
  /** Endereço da fotografia (no CRM ou na ligação pública). */
  fotografia: string
  /** Na ligação de consulta os anexos aparecem fechados; o proprietário abre-os se quiser. */
  publico?: boolean
}) {
  const i = d.indicadores
  const tem = (s: string) => seccoes.includes(s)
  const [semFoto, setSemFoto] = useState(false)
  const soSintese = d.apresentacao?.extensao === 'sintese'
  const recentes = d.recentes ?? 5
  const anexos = ANEXOS.filter(tem)
  const destaques =
    d.destaques ??
    LISTAS.filter(tem).map((chave) => ({ chave, nome: TITULOS[chave], cor: null, fundo: '#ffffff', texto: '#0b1f3a' }))
  const designacao = [d.titulo.designacao, d.titulo.local].filter((x) => x && x !== '—').join(' · ')

  const conteudoAnexos = <Anexos d={d} anexos={anexos} />
  return (
    <article
      className={`relatorio-folha${soSintese ? ' so-sintese' : ''}`}
      aria-label="Relatório para os proprietários"
    >
      <header className="rel-cabecalho">
        <img
          className="rel-logo"
          src="/marca/logotipo-320.webp"
          alt="Valor Máximo — Soluções Imobiliárias"
          width={120}
          height={94}
        />
        <div className="rel-titulos">
          <h1>{d.nome_relatorio ?? 'Relatório de atividade'}</h1>
          <p className="rel-imovel">{designacao || d.titulo.referencia_imovel}</p>
          <p className="rel-ref">
            {d.titulo.referencia_imovel}
            {d.titulo.proprietarios.length > 0 && <> · Para: {d.titulo.proprietarios.join(', ')}</>}
          </p>
        </div>
        {d.titulo.tem_fotografia && !semFoto && (
          <img className="rel-foto" src={fotografia} alt="Fotografia do imóvel" onError={() => setSemFoto(true)} />
        )}
      </header>

      {mensagem.trim() && <p className="rel-mensagem">{mensagem}</p>}

      {tem('resumo') && d.quadros?.length > 0 && (
        <Seccao titulo="Resumo">
          <div className="rel-quadros">
            {d.quadros.map((q) => (
              <div
                key={q.chave}
                className={`rel-quadro${q.valor.length > 6 ? ' longo' : ''}${q.fundo === '#ffffff' ? ' claro' : ''}`}
                style={{ background: q.fundo, color: q.texto }}
              >
                <strong>{q.valor}</strong>
                <span>{q.nome}</span>
                {q.detalhe && <small>{q.detalhe}</small>}
              </div>
            ))}
          </div>
        </Seccao>
      )}

      {tem('graficos') && (
        <Seccao titulo="Gráficos da atividade">
          <div className="rel-grelha-graficos">
            <div className="rel-cartao">
              <ColunasMensais
                titulo="Atividade mês a mês"
                linhas={d.mensal}
                series={[
                  { chave: 'contactos', nome: 'Contactos', cor: 1 },
                  { chave: 'visitas', nome: 'Visitas', cor: 2 },
                  { chave: 'propostas', nome: 'Propostas', cor: 3 },
                ]}
              />
              {i.marketing_previstas > 0 && (
                <>
                  <div className="rel-espaco" />
                  <Medidor
                    titulo="Plano de marketing no período"
                    feito={i.marketing_previstas_feitas}
                    total={i.marketing_previstas}
                    texto={`das ${i.marketing_previstas} ações previstas para o período estão feitas`}
                  />
                </>
              )}
            </div>
            <div className="rel-cartao">
              <BarrasHorizontais
                titulo="Do contacto à proposta"
                linhas={d.funil.map((f) => ({ nome: f.etapa, valor: f.total, texto: String(f.total) }))}
              />
              <div className="rel-espaco" />
              <BarraRepartida
                titulo="De onde vieram os contactos"
                partes={[
                  { nome: 'Nossa agência', valor: i.proprios, cor: 1 },
                  { nome: 'Agências parceiras', valor: i.partilha, cor: 2 },
                ]}
              />
            </div>
          </div>
        </Seccao>
      )}

      {destaques.length > 0 && (
        <Seccao titulo="Atividade em destaque">
          <div className="rel-destaques">
            {destaques.map((x, n) => (
              <Destaque
                key={x.chave}
                d={d}
                lista={x.chave}
                fundo={x.fundo}
                texto={x.texto}
                cor={((n % 3) + 1) as 1 | 2 | 3}
                recentes={recentes}
                soSintese={soSintese}
              />
            ))}
          </div>
        </Seccao>
      )}

      {tem('comparacao') && d.comparacao && <SeccaoComparacao c={d.comparacao} />}

      {anexos.length > 0 &&
        (publico ? (
          <details className="rel-anexos">
            <summary>
              <span>Anexos — registos completos</span>
              <small>Toque para abrir o detalhe de cada lista.</small>
            </summary>
            {conteudoAnexos}
          </details>
        ) : (
          <section className="rel-anexos" aria-label="Anexos">
            <h2 className="rel-anexos-titulo">Anexos — registos completos</h2>
            {soSintese && (
              <p className="rel-aviso-anexos">
                Com «Só a síntese», os anexos não são impressos nem vão no PDF; continuam disponíveis na ligação de
                consulta.
              </p>
            )}
            {conteudoAnexos}
          </section>
        ))}
      <footer className="rel-rodape">Valor Máximo — Soluções Imobiliárias · {dataPt(hoje())}</footer>
    </article>
  )
}

const LEGENDAS: Record<(typeof LISTAS)[number], string> = {
  marketing: 'ações realizadas',
  proximas: 'ações previstas',
  tarefas: 'tarefas',
  visitas: 'visitas no período',
  propostas: 'propostas no período',
}

const VAZIOS: Record<string, string> = {
  marketing: 'Nenhuma ação concluída neste período.',
  proximas: 'Sem ações previstas.',
  tarefas: 'Sem outras tarefas neste período.',
  contactos: 'Nenhum contacto novo neste período.',
  visitas: 'Nenhuma visita neste período.',
  opiniao: 'Sem opiniões registadas neste período.',
  propostas: 'Nenhuma proposta neste período.',
}

/** Cartão de uma lista na síntese (D-73): total, agrupamento em barras e os registos mais recentes. */
function Destaque({
  d,
  lista,
  cor,
  fundo,
  texto,
  recentes,
  soSintese,
}: {
  d: DadosRelatorio
  lista: (typeof LISTAS)[number]
  cor: 1 | 2 | 3
  fundo: string
  texto: string
  recentes: number
  soSintese: boolean
}) {
  const linhas: { data: string | null; texto: string }[] = {
    marketing: [...d.marketing].reverse().map((m) => ({ data: m.data, texto: m.titulo })),
    proximas: d.proximas.map((m) => ({ data: m.data, texto: m.titulo })),
    tarefas: [...d.tarefas].reverse().map((t) => ({ data: t.data, texto: `${t.titulo} · ${t.estado}` })),
    visitas: [...d.visitas].reverse().map((v) => ({ data: v.data, texto: `${v.nome} · ${v.estado}` })),
    propostas: [...d.propostas]
      .reverse()
      .map((p) => ({ data: p.data, texto: `${p.nome} · ${euros(p.valor)} · ${p.estado}` })),
  }[lista]
  const grupos = d.grupos?.[lista] ?? []
  const mais = linhas.length - recentes
  return (
    <div
      className={`rel-destaque destaque-${cor}${fundo === '#ffffff' ? '' : ' preenchido'}`}
      style={fundo === '#ffffff' ? undefined : ({ background: fundo, color: texto } as CSSProperties)}
    >
      <h3>{TITULOS[lista]}</h3>
      <p className="rel-destaque-total">
        <strong>{numero(linhas.length)}</strong> {LEGENDAS[lista]}
      </p>
      {linhas.length === 0 ? (
        <p className="ajuda">{VAZIOS[lista]}</p>
      ) : (
        <>
          {grupos.length > 0 && (
            <BarrasHorizontais
              titulo={
                {
                  marketing: 'Por tipo',
                  proximas: 'Por mês',
                  tarefas: 'Por estado',
                  visitas: 'Por estado',
                  propostas: 'Por estado',
                }[lista]
              }
              cor={cor}
              linhas={grupos.map((g) => ({ nome: g.nome, valor: g.total, texto: String(g.total) }))}
            />
          )}
          {recentes > 0 && (
            <>
              <p className="rel-destaque-sub">{lista === 'proximas' ? 'Próximas' : 'Mais recentes'}</p>
              <ul className="rel-recentes">
                {linhas.slice(0, recentes).map((l, k) => (
                  <li key={k}>
                    <time>{dataPt(l.data) ?? '—'}</time> {l.texto}
                  </li>
                ))}
              </ul>
              {mais > 0 && (
                <p className="rel-mais">
                  … e mais {mais}
                  {soSintese ? ' (na ligação de consulta).' : ' nos anexos.'}
                </p>
              )}
            </>
          )}
        </>
      )}
    </div>
  )
}

/** Registos completos de cada secção escolhida (D-73). */
function Anexos({ d, anexos }: { d: DadosRelatorio; anexos: string[] }) {
  const escala = d.opiniao_escala.length || 5
  return (
    <>
      {anexos.map((s) => (
        <Seccao key={s} titulo={TITULOS[s]} classe="rel-anexo">
          {s === 'imovel' && <Pares linhas={d.imovel} />}
          {s === 'contrato' && <Pares linhas={d.contrato} />}
          {s === 'marketing' && (
            <Lista
              vazio={VAZIOS.marketing}
              linhas={d.marketing.map((m) => [dataPt(m.data) ?? '', m.titulo])}
              cabecalho={['Data', 'Ação']}
            />
          )}
          {s === 'proximas' && (
            <Lista
              vazio={VAZIOS.proximas}
              linhas={d.proximas.map((m) => [dataPt(m.data) ?? '', m.titulo])}
              cabecalho={['Prevista para', 'Ação']}
            />
          )}
          {s === 'tarefas' && (
            <Lista
              vazio={VAZIOS.tarefas}
              linhas={d.tarefas.map((t) => [dataPt(t.data) ?? '—', t.titulo, t.estado])}
              cabecalho={['Data', 'Tarefa', 'Estado']}
            />
          )}
          {s === 'contactos' && (
            <Lista
              vazio={VAZIOS.contactos}
              cabecalho={['Nome', 'Origem', '1.º contacto', 'Visitas', 'Proposta', 'Mantém interesse']}
              linhas={d.contactos.map((k) => [
                k.nome,
                k.origem,
                dataPt(k.primeiro) ?? '',
                String(k.visitas),
                sim(k.proposta),
                k.interesse + (k.grau && k.interesse === 'Sim' ? ` (${k.grau})` : ''),
              ])}
              marcas={d.contactos.map((k) => (k.interesse === 'Sim' ? 'positivo' : ''))}
            />
          )}
          {s === 'visitas' && (
            <Lista
              vazio={VAZIOS.visitas}
              cabecalho={['Data', 'Visitante', 'Estado', 'Compraria']}
              linhas={d.visitas.map((v) => [dataPt(v.data) ?? '', v.nome, v.estado, v.compraria || '—'])}
            />
          )}
          {s === 'opiniao' && (
            <>
              <div className="rel-grelha-graficos">
                <BarrasHorizontais
                  titulo="Avaliação média por critério"
                  maximo={escala}
                  cor={2}
                  linhas={d.opiniao_media.map((o) => ({
                    nome: o.criterio,
                    valor: o.media,
                    texto: `${String(o.media).replace('.', ',')} · ${d.opiniao_escala[Math.round(o.media) - 1] ?? ''}`,
                  }))}
                  nota={
                    d.opiniao_escala.length
                      ? `Escala de 1 (${d.opiniao_escala[0]}) a ${escala} (${d.opiniao_escala[escala - 1]}).`
                      : undefined
                  }
                />
                <BarraRepartida
                  titulo="Compraria este imóvel?"
                  partes={[
                    { nome: 'Sim', valor: d.compraria.sim, cor: 3 },
                    { nome: 'Não', valor: d.compraria.nao, cor: 2 },
                    { nome: 'Sem resposta', valor: d.compraria.sem_resposta, cor: 1 },
                  ]}
                />
              </div>
              {d.visitas
                .filter((v) => v.realizada && (v.avaliacao.length || v.mais || v.menos))
                .map((v, n) => (
                  <div key={n} className="rel-opiniao">
                    <strong>
                      {dataPt(v.data)} · {v.nome}
                    </strong>
                    {v.avaliacao.length > 0 && <p>{v.avaliacao.map((a) => `${a.criterio}: ${a.valor}`).join(' · ')}</p>}
                    {v.mais && (
                      <p>
                        <b>Mais gostou:</b> {v.mais}
                      </p>
                    )}
                    {v.menos && (
                      <p>
                        <b>Menos gostou:</b> {v.menos}
                      </p>
                    )}
                  </div>
                ))}
            </>
          )}
          {s === 'propostas' && <AnexoPropostas d={d} />}
        </Seccao>
      ))}
    </>
  )
}

function AnexoPropostas({ d }: { d: DadosRelatorio }) {
  const preco = d.indicadores.preco ? Number(d.indicadores.preco) : null
  const comValor = d.propostas.filter((p) => p.valor)
  return (
    <>
      {comValor.length > 0 && (
        <BarrasHorizontais
          titulo="Último valor de cada proposta"
          linhas={comValor.map((p) => ({
            nome: `${p.nome} (${dataPt(p.data)})`,
            valor: Number(p.valor),
            texto: `${euros(p.valor)}${preco ? ` · ${Math.round((Number(p.valor) / preco) * 1000) / 10}%`.replace('.', ',') : ''}`,
          }))}
          referencia={preco ? { valor: preco, texto: `preço atual, ${euros(d.indicadores.preco)}` } : undefined}
        />
      )}
      <Lista
        vazio={VAZIOS.propostas}
        cabecalho={['Data', 'Proponente', 'Último valor', 'Última negociação', 'Estado']}
        linhas={d.propostas.map((p) => [dataPt(p.data) ?? '', p.nome, euros(p.valor), p.ultima, p.estado])}
      />
    </>
  )
}

function SeccaoComparacao({ c }: { c: Comparacao }) {
  if (!c.disponivel || !c.este || !c.a_venda || !c.vendidos)
    return (
      <Seccao titulo="Comparação com imóveis semelhantes">
        <p className="ajuda">{c.motivo}</p>
      </Seccao>
    )
  const { este, a_venda: venda, vendidos } = c
  const m2 = (v: string | null) => (v ? `${eurosInteiros(v)}/m²` : 'Dados insuficientes')
  const precos = [
    { nome: 'Este imóvel', valor: este.preco_m2 },
    { nome: `À venda agora (${venda.n})`, valor: venda.preco_m2 },
    { nome: `Vendidos (${vendidos.n})`, valor: vendidos.preco_m2 },
  ]
  const dias = [
    { nome: 'Este imóvel', valor: este.dias },
    { nome: `Vendidos (${vendidos.n})`, valor: vendidos.dias },
  ]
  return (
    <Seccao titulo="Comparação com imóveis semelhantes">
      <div className="rel-indicadores">
        <Indicador tom={1} valor={m2(este.preco_m2)} nome="preço por m² deste imóvel" />
        <Indicador tom={2} valor={m2(venda.preco_m2)} nome="semelhantes à venda agora" detalhe={`${venda.n} imóveis`} />
        <Indicador
          tom={3}
          valor={m2(vendidos.preco_m2)}
          nome={`semelhantes vendidos (${c.meses} meses)`}
          detalhe={`${vendidos.n} imóveis`}
        />
        <Indicador
          tom={3}
          valor={vendidos.dias === null ? '—' : numero(vendidos.dias)}
          nome="dias típicos até vender"
          detalhe={este.dias === null ? undefined : `este imóvel: ${este.dias} dias no mercado`}
        />
      </div>
      <div className="rel-grelha-graficos rel-espaco">
        <BarrasHorizontais
          titulo="Preço por m²"
          linhas={precos
            .filter((x) => x.valor)
            .map((x) => ({ nome: x.nome, valor: Number(x.valor), texto: m2(x.valor) }))}
        />
        <BarrasHorizontais
          titulo="Dias no mercado (este) e até vender (vendidos)"
          cor={3}
          linhas={dias
            .filter((x) => x.valor !== null)
            .map((x) => ({ nome: x.nome, valor: x.valor ?? 0, texto: `${x.valor} dias` }))}
        />
      </div>
      <p className="rel-nota">
        Imóveis semelhantes do nosso CRM: {c.criterios}. Valores típicos (metade dos imóveis está acima e metade
        abaixo), só quando há pelo menos {c.minimo} imóveis; nunca se mostra o preço de um imóvel concreto.
      </p>
    </Seccao>
  )
}

function Lista({
  cabecalho,
  linhas,
  vazio,
  marcas,
}: {
  cabecalho: string[]
  linhas: string[][]
  vazio: string
  marcas?: string[]
}) {
  if (!linhas.length) return <p className="ajuda">{vazio}</p>
  return (
    <table className="rel-tabela">
      <thead>
        <tr>
          {cabecalho.map((c) => (
            <th key={c}>{c}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {linhas.map((l, n) => (
          <tr key={n} className={marcas?.[n] ?? ''}>
            {l.map((c, k) => (
              <td key={k} data-rotulo={cabecalho[k]}>
                {c}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
