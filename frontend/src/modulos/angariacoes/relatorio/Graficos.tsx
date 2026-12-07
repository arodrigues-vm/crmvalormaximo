import { nomeMes } from './formato'

/*
 * Gráficos do relatório para os proprietários (D-71), em HTML e CSS (imprimem bem e não precisam de bibliotecas).
 * Cores validadas (azul, dourado, verde: lightness, croma, separação para daltonismo e contraste) em
 * `.relatorio-folha` no estilos.css; cada série tem legenda e os números aparecem sempre escritos.
 */

export interface Serie {
  chave: string
  nome: string
  cor: 1 | 2 | 3
}

/** Colunas agrupadas por mês (uma cor por série, com legenda). */
export function ColunasMensais({
  titulo,
  linhas,
  series,
}: {
  titulo: string
  linhas: Record<string, number | string>[]
  series: Serie[]
}) {
  const max = Math.max(1, ...linhas.flatMap((l) => series.map((s) => Number(l[s.chave]) || 0)))
  const vazio = linhas.every((l) => series.every((s) => !Number(l[s.chave])))
  return (
    <figure className="rel-grafico">
      <figcaption>{titulo}</figcaption>
      <Legenda series={series} />
      {vazio ? (
        <p className="ajuda">Sem atividade registada no período.</p>
      ) : (
        <div className="rel-colunas" role="img" aria-label={`${titulo}: ver os números na tabela por baixo`}>
          {linhas.map((l) => (
            <div key={String(l.mes)} className="rel-mes" tabIndex={0}>
              <div className="rel-mes-barras">
                {series.map((s) => {
                  const v = Number(l[s.chave]) || 0
                  return (
                    <div key={s.chave} className={`rel-barra cor-${s.cor}`} style={{ height: `${(v / max) * 100}%` }}>
                      {v > 0 && <span className="rel-barra-valor">{v}</span>}
                    </div>
                  )
                })}
              </div>
              <span className="rel-mes-nome">{nomeMes(String(l.mes))}</span>
              <span className="rel-dica" role="tooltip">
                {nomeMes(String(l.mes))}: {series.map((s) => `${s.nome} ${Number(l[s.chave]) || 0}`).join(' · ')}
              </span>
            </div>
          ))}
        </div>
      )}
      {!vazio && (
        <details className="rel-tabela-numeros">
          <summary>Ver os números</summary>
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th>Mês</th>
                {series.map((s) => (
                  <th key={s.chave}>{s.nome}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {linhas.map((l) => (
                <tr key={String(l.mes)}>
                  <td>{nomeMes(String(l.mes))}</td>
                  {series.map((s) => (
                    <td key={s.chave}>{Number(l[s.chave]) || 0}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      )}
    </figure>
  )
}

export function Legenda({ series }: { series: Serie[] }) {
  if (series.length < 2) return null
  return (
    <ul className="rel-legenda">
      {series.map((s) => (
        <li key={s.chave}>
          <span className={`rel-marca cor-${s.cor}`} aria-hidden /> {s.nome}
        </li>
      ))}
    </ul>
  )
}

/** Barras horizontais de uma só série (funil, opinião, propostas), com o valor escrito. */
export function BarrasHorizontais({
  titulo,
  linhas,
  maximo,
  referencia,
  cor = 1,
  nota,
}: {
  titulo: string
  linhas: { nome: string; valor: number; texto: string }[]
  maximo?: number
  referencia?: { valor: number; texto: string }
  cor?: 1 | 2 | 3
  nota?: string
}) {
  const max = Math.max(maximo ?? 0, referencia?.valor ?? 0, ...linhas.map((l) => l.valor), 1)
  return (
    <figure className="rel-grafico">
      <figcaption>{titulo}</figcaption>
      {linhas.length === 0 ? (
        <p className="ajuda">Sem dados no período.</p>
      ) : (
        <div className="rel-hbarras">
          {linhas.map((l) => (
            <div key={l.nome} className="rel-hlinha">
              <span className="rel-hnome">{l.nome}</span>
              <span className="rel-htrilho">
                <span className={`rel-hbarra cor-${cor}`} style={{ width: `${(l.valor / max) * 100}%` }} />
                {referencia && (
                  <span className="rel-referencia" style={{ left: `${(referencia.valor / max) * 100}%` }} aria-hidden />
                )}
              </span>
              <span className="rel-hvalor">{l.texto}</span>
            </div>
          ))}
        </div>
      )}
      {referencia && linhas.length > 0 && <p className="rel-nota">Linha tracejada: {referencia.texto}</p>}
      {nota && <p className="rel-nota">{nota}</p>}
    </figure>
  )
}

/** Uma barra repartida em duas partes (ex.: contactos da nossa agência e de parceiras). */
export function BarraRepartida({
  titulo,
  partes,
}: {
  titulo: string
  partes: { nome: string; valor: number; cor: 1 | 2 | 3 }[]
}) {
  const total = partes.reduce((a, p) => a + p.valor, 0)
  return (
    <figure className="rel-grafico">
      <figcaption>{titulo}</figcaption>
      {total === 0 ? (
        <p className="ajuda">Sem contactos no período.</p>
      ) : (
        <>
          <div className="rel-repartida" role="img" aria-label={partes.map((p) => `${p.nome}: ${p.valor}`).join(', ')}>
            {partes
              .filter((p) => p.valor > 0)
              .map((p) => (
                <span key={p.nome} className={`cor-${p.cor}`} style={{ flexGrow: p.valor }} />
              ))}
          </div>
          <ul className="rel-legenda">
            {partes.map((p) => (
              <li key={p.nome}>
                <span className={`rel-marca cor-${p.cor}`} aria-hidden /> {p.nome}: <strong>{p.valor}</strong> (
                {Math.round((p.valor / total) * 100)}%)
              </li>
            ))}
          </ul>
        </>
      )}
    </figure>
  )
}

/** Medidor de progresso (ex.: ações de marketing previstas no período e feitas). */
export function Medidor({
  titulo,
  feito,
  total,
  texto,
}: {
  titulo: string
  feito: number
  total: number
  texto: string
}) {
  const pct = total ? Math.round((feito / total) * 100) : null
  return (
    <figure className="rel-grafico">
      <figcaption>{titulo}</figcaption>
      {pct === null ? (
        <p className="ajuda">Sem ações previstas no período.</p>
      ) : (
        <>
          <div className="rel-medidor" role="img" aria-label={`${pct}%`}>
            <span className="cor-3" style={{ width: `${pct}%` }} />
          </div>
          <p className="rel-medidor-texto">
            <strong>{pct}%</strong> {texto}
          </p>
        </>
      )}
    </figure>
  )
}
