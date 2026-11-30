import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { useSessao } from '../../app/sessao'
import { formatarEuros } from '../../componentes/formatar'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { painelApi, periodoRapido, type Estatisticas as Dados } from './api'
import { ResumoFinanceiro } from './ResumoFinanceiro'

const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez']
const nomeMes = (m: string) => `${MESES[Number(m.slice(5, 7)) - 1]} ${m.slice(2, 4)}`

/** Barras de uma só série (um eixo), com o valor ao passar o rato ou focar. */
function Barras({ titulo, linhas }: { titulo: string; linhas: { mes: string; valor: number | null }[] }) {
  const [foco, setFoco] = useState<number | null>(null)
  const max = Math.max(0, ...linhas.map((l) => l.valor ?? 0))
  const fmt = (v: number | null) => (v === null ? 'Sem acesso' : (formatarEuros(String(v)) ?? '—'))
  return (
    <figure className="grafico">
      <figcaption>
        {titulo}
        {max > 0 && <span className="ajuda"> · barra mais alta: {fmt(max)}</span>}
      </figcaption>
      <div className="grafico-area" role="img" aria-label={`${titulo}: ver a tabela «Mês a mês»`}>
        {linhas.map((l, i) => (
          <div
            key={l.mes}
            className="grafico-coluna"
            tabIndex={0}
            onMouseEnter={() => setFoco(i)}
            onMouseLeave={() => setFoco(null)}
            onFocus={() => setFoco(i)}
            onBlur={() => setFoco(null)}
          >
            {foco === i && (
              <span className="grafico-dica" role="tooltip">
                {nomeMes(l.mes)}: {fmt(l.valor)}
              </span>
            )}
            <div className="grafico-barra" style={{ height: max ? `${((l.valor ?? 0) / max) * 100}%` : '0%' }} />
            <span className="grafico-rotulo">{nomeMes(l.mes)}</span>
          </div>
        ))}
      </div>
      {max === 0 && <p className="ajuda">Sem valores no período.</p>}
    </figure>
  )
}

export function Estatisticas() {
  const { params, mudar, consulta } = useListaFiltrada()
  const { pode } = useSessao()
  const omissao = periodoRapido('ano')
  const filtro = { inicio: omissao.inicio, fim: omissao.fim, ...consulta }
  const { data, isError, error } = useQuery<Dados, Error>({
    queryKey: ['estatisticas', filtro],
    queryFn: () => painelApi.estatisticas(filtro),
    placeholderData: keepPreviousData,
  })

  return (
    <div className="pagina-lista estatisticas">
      <div className="barra-lista">
        <label>
          De <input type="date" value={filtro.inicio} onChange={(e) => mudar({ inicio: e.target.value })} />
        </label>
        <label>
          a <input type="date" value={filtro.fim} onChange={(e) => mudar({ fim: e.target.value })} />
        </label>
        <div className="botoes-periodo" role="group" aria-label="Período rápido">
          {(
            [
              ['mes', 'Este mês'],
              ['ano', 'Este ano'],
              ['12meses', 'Últimos 12 meses'],
            ] as const
          ).map(([v, n]) => (
            <button key={v} type="button" onClick={() => mudar(periodoRapido(v))}>
              {n}
            </button>
          ))}
        </div>
        {data && data.filtros.equipas.length > 0 && (
          <select
            aria-label="Equipa"
            value={params.get('equipa') ?? ''}
            onChange={(e) => mudar({ equipa: e.target.value })}
          >
            <option value="">Todas as equipas</option>
            {data.filtros.equipas.map((e) => (
              <option key={e.id} value={e.id}>
                {e.nome}
              </option>
            ))}
          </select>
        )}
        {data && data.filtros.pessoas.length > 1 && (
          <select
            aria-label="Responsável"
            value={params.get('responsavel') ?? ''}
            onChange={(e) => mudar({ responsavel: e.target.value })}
          >
            <option value="">Todos os responsáveis</option>
            {data.filtros.pessoas.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nome}
              </option>
            ))}
          </select>
        )}
      </div>
      {pode('apoio-angariacao') && (
        <p className="ajuda">
          Contactos, reuniões, acordos e rácios da angariação:{' '}
          <Link to="/angariacao/estatisticas">Apoio à Angariação → Estatísticas</Link>.
        </p>
      )}
      {isError && <p className="erro">{error.message}</p>}
      {data && (
        <>
          <section className="quadro-painel">
            <h2>Resumo financeiro</h2>
            <ResumoFinanceiro m={data.metricas} />
            <p className="ajuda">
              Vendas contadas pela data da escritura. Comissões sempre sem IVA; as «por apurar» ficam fora da média.
            </p>
          </section>
          <div className="grelha-painel">
            <section className="quadro-painel">
              <Barras
                titulo="Volume de vendas por mês"
                linhas={data.evolucao.map((m) => ({ mes: m.mes, valor: Number(m.volume_total) }))}
              />
            </section>
            <section className="quadro-painel">
              <Barras
                titulo="Comissões apuradas por mês (sem IVA)"
                linhas={data.evolucao.map((m) => ({
                  mes: m.mes,
                  valor: m.comissoes.apuradas === null ? null : Number(m.comissoes.apuradas),
                }))}
              />
            </section>
          </div>
          <section className="quadro-painel">
            <h2>Mês a mês</h2>
            <div className="tabela-rolar">
              <table className="tabela">
                <thead>
                  <tr>
                    <th>Mês</th>
                    <th>N.º</th>
                    <th>Volume</th>
                    <th>Ticket Médio</th>
                    <th>Comissões apuradas</th>
                    <th>Comissão Média</th>
                    <th>Pagas aos consultores</th>
                  </tr>
                </thead>
                <tbody>
                  {data.evolucao.map((m) => (
                    <tr key={m.mes}>
                      <td>{nomeMes(m.mes)}</td>
                      <td>{m.n_transacoes}</td>
                      <td>{formatarEuros(m.volume_total)}</td>
                      <td>{formatarEuros(m.ticket_medio) ?? '—'}</td>
                      <td>{formatarEuros(m.comissoes.apuradas) ?? '—'}</td>
                      <td>
                        {formatarEuros(m.comissoes.media) ?? '—'}
                        {m.comissoes.n_apuradas > 0 && <span className="ajuda"> (÷ {m.comissoes.n_apuradas})</span>}
                      </td>
                      <td>{formatarEuros(m.pagas_consultores) ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <h2>Situação atual por estado</h2>
          <div className="grelha-painel">
            {data.contagens.map((c) => (
              <section key={c.chave} className="quadro-painel">
                <h3>
                  <Link to={c.caminho}>{c.nome}</Link> <span className="ajuda">({c.total})</span>
                </h3>
                {c.linhas.length ? (
                  <table className="tabela tabela-compacta">
                    <tbody>
                      {c.linhas.map((l) => (
                        <tr key={l.nome}>
                          <td>{l.nome}</td>
                          <td className="numero">{l.n}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <p className="ajuda">Sem registos.</p>
                )}
              </section>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
