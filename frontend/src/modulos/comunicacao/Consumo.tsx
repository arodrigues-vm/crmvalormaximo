import type { BlocoLimite, Consumo as Dados } from './api'

function celula(u: { limite: number | null; usado: number }, alerta: number) {
  if (u.limite === null) return <>{u.usado} (sem limite)</>
  const perto = u.limite > 0 && u.usado * 100 >= u.limite * alerta
  return (
    <>
      {u.usado} de {u.limite}
      {perto && <span className="etiqueta etiqueta-aviso"> quase no limite</span>}
    </>
  )
}

/** Uso dos limites de emails (o servidor calcula; aqui só se mostra). */
export function Consumo({ c, mostrarEmpresa = true }: { c: Dados; mostrarEmpresa?: boolean }) {
  const linhas: BlocoLimite[] = [c.utilizador, ...(mostrarEmpresa ? [c.empresa, c.fornecedor] : [])]
  return (
    <table className="tabela tabela-compacta" aria-label="Limites de emails">
      <thead>
        <tr>
          <th>Limite</th>
          <th>Hoje</th>
          <th>Este mês</th>
        </tr>
      </thead>
      <tbody>
        {linhas.map((l) => (
          <tr key={l.nome}>
            <td>
              {l.nome}
              {l.excecao && <small className="ajuda"> (limite próprio)</small>}
            </td>
            <td>{celula(l.dia, c.alerta_percentagem)}</td>
            <td>{celula(l.mes, c.alerta_percentagem)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function AvisoModo({ modo }: { modo: 'simulacao' | 'brevo' }) {
  if (modo === 'brevo') return null
  return (
    <p className="aviso" role="note">
      <strong>Modo de ensaio:</strong> o CRM ainda não está ligado ao Brevo. Os envios são simulados e nenhum email é
      enviado de verdade.
    </p>
  )
}
