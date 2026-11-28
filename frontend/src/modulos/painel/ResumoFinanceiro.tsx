import { formatarEuros } from '../../componentes/formatar'
import type { Metricas } from './api'

function Indicador({ nome, valor, nota }: { nome: string; valor: string; nota?: string }) {
  return (
    <div className="indicador">
      <span className="indicador-nome">{nome}</span>
      <strong className="indicador-valor">{valor}</strong>
      {nota && <span className="indicador-nota">{nota}</span>}
    </div>
  )
}

const plural = (n: number, um: string, varios: string) => `${n} ${n === 1 ? um : varios}`

/** Métricas calculadas no servidor (D-03, Q03/Q05, D-56): vendas pela escritura; comissões sempre sem IVA. */
export function ResumoFinanceiro({ m, mostrarMes = true }: { m: Metricas; mostrarMes?: boolean }) {
  const c = m.comissoes
  const semDados = m.n_transacoes === 0
  return (
    <div className="indicadores" data-testid="resumo-financeiro">
      <Indicador
        nome="Volume Total"
        valor={formatarEuros(m.volume_total) ?? '—'}
        nota={semDados ? 'Sem vendas com escritura no período' : 'Vendas com escritura no período'}
      />
      <Indicador nome="N.º Transações" valor={String(m.n_transacoes)} nota="Vendas concluídas (escritura)" />
      <Indicador
        nome="Ticket Médio"
        valor={formatarEuros(m.ticket_medio) ?? '—'}
        nota={semDados ? 'Sem dados' : `Volume ÷ ${m.n_transacoes}`}
      />
      {mostrarMes && m.volume_este_mes !== undefined && (
        <Indicador nome="Volume Este Mês" valor={formatarEuros(m.volume_este_mes) ?? '—'} nota="Escrituras deste mês" />
      )}
      {c.acesso ? (
        <>
          <Indicador
            nome="Comissões apuradas (sem IVA)"
            valor={formatarEuros(c.apuradas) ?? '—'}
            nota={c.n_por_apurar ? `${plural(c.n_por_apurar, 'transação', 'transações')} por apurar (fora)` : undefined}
          />
          <Indicador
            nome="Comissão Média (sem IVA)"
            valor={formatarEuros(c.media) ?? '—'}
            nota={
              c.n_apuradas
                ? `Sobre ${plural(c.n_apuradas, 'transação apurada', 'transações apuradas')}` +
                  (c.n_zero ? `, ${c.n_zero} com 0 € confirmado` : '')
                : 'Sem comissões apuradas no período'
            }
          />
          <Indicador
            nome="Pagas aos consultores (sem IVA)"
            valor={formatarEuros(m.pagas_consultores) ?? '—'}
            nota="Pela data de cada pagamento"
          />
          {c.n_sem_acesso > 0 && (
            <p className="indicador-aviso">
              {plural(c.n_sem_acesso, 'transação tem', 'transações têm')} comissão que não pode consultar (fora da
              média).
            </p>
          )}
        </>
      ) : (
        <p className="indicador-aviso">Os valores de comissões só aparecem a quem pode consultar a Faturação.</p>
      )}
    </div>
  )
}
