import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'

import { descarregar, ErroApi } from '../../../api/cliente'
import { CampoAreaTexto, CampoMultiplo, CampoSelecao, CampoTexto } from '../../../componentes/campos'
import { dataPt } from '../../../componentes/formatar'
import { cmiApi, relatorioApi, type Comparacao, type DadosRelatorio } from '../api'
import { BarraRepartida, BarrasHorizontais, ColunasMensais, Medidor } from './Graficos'
import { euros, eurosInteiros, numero } from './formato'
import { Partilhar } from './Partilhar'

/*
 * Relatório da angariação para os proprietários no ecrã (D-71). Os números e as listas vêm já calculados do
 * servidor (`relatorio-proprietario/dados/`), com as mesmas regras do PDF simples (D-70): nunca contactos dos
 * interessados. O consultor configura à esquerda e vê o resultado à direita; «Imprimir» usa a impressão do
 * browser (escolher «Guardar como PDF») e fica registado na auditoria.
 */

const hoje = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Lisbon' })
const GUARDADO = 'relatorio-proprietarios:config'
const NOMES = [
  { valor: 'completo', nome: 'Nome completo' },
  { valor: 'anonimo', nome: 'Anónimos («Interessado 1»…)' },
]

function lerGuardado(): { seccoes?: string[]; nomes?: string } {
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
  const [mensagem, setMensagem] = useState('')
  const de = params.get('de') ?? cmi.data?.data_inicio ?? ''
  const ate = params.get('ate') ?? hoje()
  const nomes = params.get('nomes') ?? guardado.nomes ?? 'completo'
  const ativas = escolhidas ?? todas.map((s) => s.chave)
  const consulta = { de, ate, nomes }
  const dados = useQuery<DadosRelatorio, ErroApi>({
    queryKey: ['angariacoes', id, 'relatorio', consulta],
    queryFn: () => relatorioApi.dados(id, consulta),
    enabled: !cmi.isLoading,
    placeholderData: keepPreviousData,
    retry: false,
  })
  const guardar = (novo: { seccoes?: string[]; nomes?: string }) => {
    try {
      localStorage.setItem(GUARDADO, JSON.stringify({ ...lerGuardado(), ...novo }))
    } catch {
      /* sem armazenamento: a escolha vale só nesta página */
    }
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
    mutationFn: () => relatorioApi.impresso(id, { de, ate, seccoes: ativas, nomes }),
    onSettled: () => {
      historicoMudou()
      window.print()
    },
  })
  const pdfSimples = useMutation({
    mutationFn: () =>
      descarregar(`/api/angariacoes/${id}/relatorio-proprietario/`, {
        json: { de, ate, seccoes: ativas, mensagem, nomes },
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
        <CampoAreaTexto
          rotulo="Mensagem para os proprietários"
          rows={6}
          maxLength={3000}
          value={mensagem}
          onChange={(e) => setMensagem(e.target.value)}
          ajuda="Aparece no início. Por exemplo, um resumo e o próximo passo que sugere."
        />
        <div className="relatorio-botoes">
          <button
            className="botao-principal"
            disabled={!dados.data || imprimir.isPending}
            onClick={() => imprimir.mutate()}
          >
            Imprimir ou guardar em PDF
          </button>
          <button className="botao-secundario" disabled={pdfSimples.isPending} onClick={() => pdfSimples.mutate()}>
            {pdfSimples.isPending ? 'A preparar…' : 'PDF simples (sem gráficos)'}
          </button>
        </div>
        <p className="ajuda">
          Em «Imprimir», escolha a impressora ou <strong>Guardar como PDF</strong>. Leia o relatório antes de o enviar.
        </p>
        {pdfSimples.error && <p className="erro">{pdfSimples.error.message}</p>}
        <Partilhar
          id={id}
          config={{
            de: params.get('de') || null,
            ate: params.get('ate') || undefined,
            seccoes: ativas,
            nomes,
            mensagem,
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

function Seccao({ titulo, children, quebra = false }: { titulo: string; children: ReactNode; quebra?: boolean }) {
  return (
    <section className={`rel-seccao${quebra ? ' rel-quebra' : ''}`}>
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

export function Folha({
  d,
  seccoes,
  mensagem,
  fotografia,
}: {
  d: DadosRelatorio
  seccoes: string[]
  mensagem: string
  /** Endereço da fotografia (no CRM ou na ligação pública). */
  fotografia: string
}) {
  const i = d.indicadores
  const tem = (s: string) => seccoes.includes(s)
  const [semFoto, setSemFoto] = useState(false)
  const escala = d.opiniao_escala.length || 5
  const preco = i.preco ? Number(i.preco) : null
  const comValor = d.propostas.filter((p) => p.valor)
  return (
    <article className="relatorio-folha" aria-label="Relatório para os proprietários">
      <header className="rel-cabecalho">
        <img src="/marca/logotipo-320.webp" alt="Valor Máximo — Soluções Imobiliárias" width={120} height={94} />
        <div>
          <h1>Relatório da angariação</h1>
          <p>
            {d.titulo.referencia_imovel} · de {dataPt(d.de)} a {dataPt(d.ate)}
          </p>
          {d.titulo.proprietarios.length > 0 && <p>Para: {d.titulo.proprietarios.join(', ')}</p>}
        </div>
        {d.titulo.tem_fotografia && !semFoto && (
          <img className="rel-foto" src={fotografia} alt="Fotografia do imóvel" onError={() => setSemFoto(true)} />
        )}
      </header>

      {mensagem.trim() && <p className="rel-mensagem">{mensagem}</p>}

      {tem('resumo') && (
        <Seccao titulo="Resumo em números">
          <div className="rel-indicadores">
            <Indicador tom={1} valor={numero(i.dias_no_mercado)} nome="dias no mercado" />
            <Indicador
              tom={1}
              valor={numero(i.contactos)}
              nome="contactos gerados"
              detalhe={`${i.proprios} da nossa agência · ${i.partilha} de parceiras`}
            />
            <Indicador tom={3} valor={numero(i.mantem_interesse)} nome="mantêm interesse" />
            <Indicador
              tom={1}
              valor={numero(i.visitas_realizadas)}
              nome="visitas realizadas"
              detalhe={i.visitas_agendadas ? `${i.visitas_agendadas} agendadas` : undefined}
            />
            <Indicador
              tom={2}
              valor={numero(i.propostas)}
              nome="propostas"
              detalhe={
                i.melhor_proposta
                  ? `melhor: ${euros(i.melhor_proposta)}${i.melhor_proposta_pct ? ` (${i.melhor_proposta_pct.replace('.', ',')}% do preço)` : ''}`
                  : undefined
              }
            />
            <Indicador
              tom={3}
              valor={numero(i.marketing_realizadas)}
              nome="ações de marketing"
              detalhe={
                i.marketing_previstas
                  ? `${i.marketing_previstas_feitas} de ${i.marketing_previstas} previstas`
                  : undefined
              }
            />
            <Indicador tom={2} valor={euros(i.preco)} nome="preço atual" />
            <Indicador
              tom={1}
              valor={i.dias_para_fim === null ? '—' : numero(Math.max(i.dias_para_fim, 0))}
              nome="dias até ao fim do contrato"
            />
          </div>
        </Seccao>
      )}

      {tem('graficos') && (
        <Seccao titulo="Gráficos da atividade">
          <div className="rel-grelha-graficos">
            <ColunasMensais
              titulo="Atividade mês a mês"
              linhas={d.mensal}
              series={[
                { chave: 'contactos', nome: 'Contactos', cor: 1 },
                { chave: 'visitas', nome: 'Visitas', cor: 2 },
                { chave: 'propostas', nome: 'Propostas', cor: 3 },
              ]}
            />
            <BarrasHorizontais
              titulo="Do contacto à proposta"
              linhas={d.funil.map((f) => ({ nome: f.etapa, valor: f.total, texto: String(f.total) }))}
            />
            <BarraRepartida
              titulo="De onde vieram os contactos"
              partes={[
                { nome: 'Nossa agência', valor: i.proprios, cor: 1 },
                { nome: 'Agências parceiras', valor: i.partilha, cor: 2 },
              ]}
            />
            <Medidor
              titulo="Plano de marketing no período"
              feito={i.marketing_previstas_feitas}
              total={i.marketing_previstas}
              texto={`das ${i.marketing_previstas} ações previstas para o período estão feitas`}
            />
          </div>
        </Seccao>
      )}

      {tem('comparacao') && d.comparacao && <SeccaoComparacao c={d.comparacao} />}

      {tem('imovel') && (
        <Seccao titulo="O imóvel">
          <Pares linhas={d.imovel} />
        </Seccao>
      )}
      {tem('contrato') && (
        <Seccao titulo="O contrato e o consultor">
          <Pares linhas={d.contrato} />
        </Seccao>
      )}

      {tem('marketing') && (
        <Seccao titulo="Ações de marketing realizadas">
          <Lista
            vazio="Nenhuma ação concluída neste período."
            linhas={d.marketing.map((m) => [dataPt(m.data) ?? '', m.titulo])}
            cabecalho={['Data', 'Ação']}
          />
        </Seccao>
      )}
      {tem('proximas') && (
        <Seccao titulo="Próximas ações de marketing">
          <Lista
            vazio="Sem ações previstas."
            linhas={d.proximas.map((m) => [dataPt(m.data) ?? '', m.titulo])}
            cabecalho={['Prevista para', 'Ação']}
          />
        </Seccao>
      )}
      {tem('tarefas') && (
        <Seccao titulo="Outras tarefas">
          <Lista
            vazio="Sem outras tarefas neste período."
            linhas={d.tarefas.map((t) => [dataPt(t.data) ?? '—', t.titulo, t.estado])}
            cabecalho={['Data', 'Tarefa', 'Estado']}
          />
        </Seccao>
      )}

      {tem('contactos') && (
        <Seccao titulo="Contactos gerados">
          <Lista
            vazio="Nenhum contacto novo neste período."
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
        </Seccao>
      )}
      {tem('visitas') && (
        <Seccao titulo="Visitas">
          <Lista
            vazio="Nenhuma visita neste período."
            cabecalho={['Data', 'Visitante', 'Estado', 'Compraria']}
            linhas={d.visitas.map((v) => [dataPt(v.data) ?? '', v.nome, v.estado, v.compraria || '—'])}
          />
        </Seccao>
      )}
      {tem('opiniao') && (
        <Seccao titulo="Opinião dos visitantes">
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
        </Seccao>
      )}
      {tem('propostas') && (
        <Seccao titulo="Propostas recebidas">
          {comValor.length > 0 && (
            <BarrasHorizontais
              titulo="Último valor de cada proposta"
              linhas={comValor.map((p) => ({
                nome: `${p.nome} (${dataPt(p.data)})`,
                valor: Number(p.valor),
                texto: `${euros(p.valor)}${preco ? ` · ${Math.round((Number(p.valor) / preco) * 1000) / 10}%`.replace('.', ',') : ''}`,
              }))}
              referencia={preco ? { valor: preco, texto: `preço atual, ${euros(i.preco)}` } : undefined}
            />
          )}
          <Lista
            vazio="Nenhuma proposta neste período."
            cabecalho={['Data', 'Proponente', 'Último valor', 'Última ronda', 'Estado']}
            linhas={d.propostas.map((p) => [dataPt(p.data) ?? '', p.nome, euros(p.valor), p.ultima, p.estado])}
          />
        </Seccao>
      )}
      <footer className="rel-rodape">Valor Máximo — Soluções Imobiliárias · {dataPt(hoje())}</footer>
    </article>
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
