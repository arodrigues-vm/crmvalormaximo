import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { notificacoesApi, type TipoNotificacao } from './api'

const COLUNAS: [keyof TipoNotificacao, string][] = [
  ['ativo', 'Ligada'],
  ['sino', 'Sino'],
  ['email', 'Email'],
  ['push', 'Telemóvel'],
  ['obrigatorio', 'Obrigatória'],
]

const ESTADOS: Record<string, string> = {
  pendente: 'por enviar',
  emitida: 'emitidas',
  entregue: 'entregues',
  falhou: 'falhadas',
  sem_meio: 'sem meio',
  limite: 'no limite',
}

/** Configurações → Notificações (D-59): o que vem ligado por omissão e o que é obrigatório. */
export function ConfigNotificacoes() {
  const qc = useQueryClient()
  const { data } = useQuery({ queryKey: ['notificacoes', 'configuracao'], queryFn: notificacoesApi.configuracao })
  const [tipos, setTipos] = useState<TipoNotificacao[]>([])
  useEffect(() => {
    if (data) setTipos(data.tipos)
  }, [data])
  const guardar = useMutation({
    mutationFn: () => notificacoesApi.guardarConfiguracao(tipos),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notificacoes'] }),
  })
  if (!data) return <p className="a-carregar">A carregar…</p>
  const alterado = JSON.stringify(tipos) !== JSON.stringify(data.tipos)
  return (
    <section className="quadro-painel">
      <h2>Notificações</h2>
      <p className="ajuda">
        Escolha o que vem ligado para todos. Cada pessoa muda as suas na página «A minha conta», exceto as obrigatórias.
        O email usa o remetente central e conta para o limite do Brevo. As notificações no telemóvel só chegam aos
        aparelhos que cada pessoa autorizou.
      </p>
      <div className="tabela-rolar">
        <table className="tabela tabela-compacta">
          <thead>
            <tr>
              <th>Notificação</th>
              {COLUNAS.map(([, n]) => (
                <th key={n}>{n}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tipos.map((t, i) => (
              <tr key={t.tipo}>
                <td>
                  {t.nome}
                  <br />
                  <small className="ajuda">{t.descricao}</small>
                </td>
                {COLUNAS.map(([c, n]) => (
                  <td key={c}>
                    <input
                      type="checkbox"
                      aria-label={`${t.nome}: ${n}`}
                      checked={Boolean(t[c])}
                      onChange={(e) => setTipos(tipos.map((x, j) => (j === i ? { ...x, [c]: e.target.checked } : x)))}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="botoes-linha">
        <button className="botao-principal" disabled={!alterado || guardar.isPending} onClick={() => guardar.mutate()}>
          Guardar
        </button>
      </div>
      {guardar.error instanceof ErroApi && (
        <p className="erro" role="alert">
          {guardar.error.message}
        </p>
      )}
      <p className="ajuda">
        Envios de hoje:{' '}
        {Object.entries(data.hoje)
          .filter(([, n]) => n > 0)
          .map(([e, n]) => `${n} ${ESTADOS[e] ?? e}`)
          .join(' · ') || 'nenhum'}
      </p>
    </section>
  )
}
