import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'

import { momentoPt } from '../../componentes/formatar'
import { notificacoesApi } from './api'

/** Sino das notificações (D-59): as notificações desta pessoa, guardadas no servidor (sem repetições). */
export function Sino() {
  const qc = useQueryClient()
  const [aberto, setAberto] = useState(false)
  const caixa = useRef<HTMLDivElement>(null)
  const { data } = useQuery({
    queryKey: ['notificacoes'],
    queryFn: () => notificacoesApi.listar(),
    refetchInterval: 2 * 60_000,
    staleTime: 30_000,
  })
  const atualizar = () => qc.invalidateQueries({ queryKey: ['notificacoes'] })
  const lida = useMutation({ mutationFn: notificacoesApi.lida, onSuccess: atualizar })
  const todas = useMutation({ mutationFn: notificacoesApi.todasLidas, onSuccess: atualizar })
  useEffect(() => {
    const fora = (e: MouseEvent) => {
      if (caixa.current && !caixa.current.contains(e.target as Node)) setAberto(false)
    }
    document.addEventListener('mousedown', fora)
    return () => document.removeEventListener('mousedown', fora)
  }, [])
  const n = data?.por_ler ?? 0
  const itens = data?.itens ?? []
  return (
    <div className="avisos" ref={caixa}>
      <button
        className="botao-secundario avisos-botao"
        aria-label={`Notificações (${n})`}
        aria-expanded={aberto}
        onClick={() => setAberto((a) => !a)}
      >
        <span aria-hidden>🔔</span>
        {n > 0 && <span className="avisos-numero">{n > 99 ? '99+' : n}</span>}
      </button>
      {aberto && (
        <div className="avisos-painel" role="dialog" aria-label="Notificações">
          {itens.length === 0 && <p className="ajuda">Sem notificações por ler.</p>}
          <ul>
            {itens.map((a) => (
              <li key={a.id}>
                <Link
                  to={a.caminho || '#'}
                  onClick={() => {
                    lida.mutate(a.id)
                    setAberto(false)
                  }}
                >
                  <strong>{a.titulo}</strong>
                  <small className="ajuda">
                    {a.texto ? `${a.texto} · ` : ''}
                    {momentoPt(a.criada_em)}
                  </small>
                </Link>
                <button
                  className="botao-icone"
                  aria-label={`Marcar como lida: ${a.titulo}`}
                  onClick={() => lida.mutate(a.id)}
                >
                  ✕
                </button>
              </li>
            ))}
          </ul>
          <div className="botoes-linha">
            {itens.length > 0 && (
              <button className="ligacao-botao" onClick={() => todas.mutate()}>
                Marcar todas como lidas
              </button>
            )}
            <Link to="/conta" className="ligacao-botao" onClick={() => setAberto(false)}>
              Preferências
            </Link>
          </div>
        </div>
      )}
    </div>
  )
}
