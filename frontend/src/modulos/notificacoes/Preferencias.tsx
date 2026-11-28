import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { momentoPt } from '../../componentes/formatar'
import { notificacoesApi, type Canais } from './api'
import { ativarNesteAparelho, pushSuportado } from './push'

const CANAIS: [keyof Canais, string][] = [
  ['sino', 'Sino'],
  ['email', 'Email'],
  ['push', 'Telemóvel / computador'],
]

/** «A minha conta → Notificações»: o que recebe e por onde; aparelhos autorizados; teste. */
export function PreferenciasNotificacoes() {
  const qc = useQueryClient()
  const { data } = useQuery({ queryKey: ['notificacoes', 'preferencias'], queryFn: notificacoesApi.preferencias })
  const [msg, setMsg] = useState('')
  const guardar = useMutation({
    mutationFn: notificacoesApi.guardarPreferencias,
    onSuccess: (r) => qc.setQueryData(['notificacoes', 'preferencias'], r),
  })
  const ativar = useMutation({
    mutationFn: ativarNesteAparelho,
    onSuccess: () => {
      setMsg('Este aparelho passa a receber notificações.')
      qc.invalidateQueries({ queryKey: ['notificacoes', 'preferencias'] })
    },
    onError: (e: Error) => setMsg(e.message),
  })
  const remover = useMutation({
    mutationFn: notificacoesApi.removerAparelho,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['notificacoes', 'preferencias'] }),
  })
  const testar = useMutation({
    mutationFn: notificacoesApi.testar,
    onSuccess: (n) => {
      qc.invalidateQueries({ queryKey: ['notificacoes'] })
      const externos = n.entregas.map((e) => `${e.canal === 'email' ? 'Email' : 'Telemóvel'}: ${e.estado_nome}`)
      setMsg(['Notificação de teste criada no sino.', ...externos].join(' · '))
    },
    onError: (e) => setMsg(e instanceof ErroApi ? e.message : 'Não foi possível testar.'),
  })
  if (!data) return null
  return (
    <section className="bloco">
      <div className="bloco-conteudo">
        <h3>Notificações</h3>
        <p className="ajuda">
          Escolha o que quer receber e por onde. As que o Administrador tornou obrigatórias não se podem mudar. Abrir
          uma notificação não quer dizer que já tratou o assunto.
        </p>
        <div className="tabela-rolar">
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th>Notificação</th>
                {CANAIS.map(([c, n]) => (
                  <th key={c}>{n}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.tipos.map((t) => (
                <tr key={t.tipo}>
                  <td>
                    {t.nome}
                    <br />
                    <small className="ajuda">
                      {t.descricao}
                      {t.obrigatorio && ' · obrigatória'}
                      {!t.ativo && ' · desligada pelo Administrador'}
                    </small>
                  </td>
                  {CANAIS.map(([c, n]) => (
                    <td key={c}>
                      <input
                        type="checkbox"
                        aria-label={`${t.nome}: ${n}`}
                        checked={t.canais[c]}
                        disabled={t.obrigatorio || !t.ativo || guardar.isPending || (c === 'email' && !data.tem_email)}
                        onChange={(e) => guardar.mutate({ [t.tipo]: { [c]: e.target.checked } })}
                      />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h4>Aparelhos que recebem notificações</h4>
        {data.aparelhos.length === 0 && <p className="ajuda">Nenhum aparelho autorizado.</p>}
        <ul className="lista-relacoes">
          {data.aparelhos.map((a) => (
            <li key={a.id}>
              <span>{a.aparelho || 'Aparelho'}</span>
              <span className="relacao-tipo">desde {momentoPt(a.criada_em)}</span>
              <button className="ligacao-botao" onClick={() => remover.mutate(a.id)}>
                Remover
              </button>
            </li>
          ))}
        </ul>
        <div className="botoes-linha">
          {pushSuportado() ? (
            <button className="botao-secundario" disabled={ativar.isPending} onClick={() => ativar.mutate()}>
              Receber notificações neste aparelho
            </button>
          ) : (
            <p className="ajuda">
              Este navegador não permite notificações. No iPhone, instale primeiro o CRM no ecrã principal (Partilhar →
              Adicionar ao ecrã principal).
            </p>
          )}
          <button className="botao-secundario" disabled={testar.isPending} onClick={() => testar.mutate()}>
            Enviar notificação de teste
          </button>
        </div>
        {msg && (
          <p className="aviso" role="status">
            {msg}
          </p>
        )}
      </div>
    </section>
  )
}
