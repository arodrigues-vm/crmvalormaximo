import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { useSessao } from '../../app/sessao'
import { Bloco } from '../../componentes/Bloco'
import { BlocosConfiguraveis } from '../../componentes/BlocosConfiguraveis'
import { CampoAreaTexto, Dado } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { CabecalhoRegisto, HistoricoRegisto } from '../../componentes/Ficha'
import { momentoPt } from '../../componentes/formatar'
import { comoRegistoCp } from '../../componentes/personalizados'
import { enviosApi, ETIQUETA_DESTINATARIO, ETIQUETA_ENVIO, NOMES_CAMPOS_ENVIO, type Envio, type Excesso } from './api'
import { AvisoModo, Consumo } from './Consumo'
import { ECRA_ENVIO } from './disposicao'

type Decisao = 'cancelar' | 'recusar' | null

export function EnvioConsulta() {
  const { id = '' } = useParams()
  const qc = useQueryClient()
  const { utilizador } = useSessao()
  const [aEnviar, setAEnviar] = useState(false)
  const [decisao, setDecisao] = useState<Decisao>(null)
  const [motivo, setMotivo] = useState('')
  const { data: x, error, isLoading } = useQuery({ queryKey: ['envios-email', id], queryFn: () => enviosApi.obter(id) })
  const dest = useQuery({
    queryKey: ['envios-email', id, 'destinatarios', x?.versao],
    queryFn: () => enviosApi.destinatarios(Number(id)),
    enabled: !!x,
  })
  const atualizar = (n: Envio) => {
    qc.setQueryData(['envios-email', id], n)
    qc.invalidateQueries({ queryKey: ['envios-email'] })
    qc.invalidateQueries({ queryKey: ['painel', 'widget'] })
  }
  const acao = useMutation({
    mutationFn: (f: () => Promise<Envio>) => f(),
    onSuccess: (n) => {
      atualizar(n)
      setDecisao(null)
      setMotivo('')
    },
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (error instanceof ErroApi && error.estado === 404)
    return <p className="aviso">Envio não encontrado ou sem acesso.</p>
  if (!x) return <p className="erro">Não foi possível carregar.</p>
  const e = x
  const meu = utilizador?.id === e.responsavel
  const r = e.resumo

  function campo(k: string): ReactNode {
    switch (k) {
      case 'tipo':
        return <Dado rotulo="Tipo">{e.tipo_nome}</Dado>
      case 'entidade':
        return e.entidade ? (
          <Dado rotulo="Entidade">
            <Link to={`/entidades/${e.entidade}`}>{e.entidade_nome}</Link>
          </Dado>
        ) : null
      case 'plano':
        return e.plano ? <Dado rotulo="Plano de Marketing de Entidades">{e.plano_nome}</Dado> : null
      case 'fundamento':
        return e.tipo === 'campanha' ? (
          <Dado rotulo="Fundamento (RGPD)">
            {e.fundamento === 'consentimento' ? 'Consentimento' : 'Interesse legítimo / relação contratual'}
          </Dado>
        ) : (
          <Dado rotulo="Fundamento (RGPD)">Comunicação do negócio (não é marketing)</Dado>
        )
      case 'remetente':
        return <Dado rotulo="Remetente">{e.remetente_nome}</Dado>
      case 'assunto':
        return <Dado rotulo="Assunto">{e.assunto}</Dado>
      case 'corpo':
        return (
          <Dado rotulo="Mensagem" largo>
            <span className="texto-livre">{e.corpo}</span>
          </Dado>
        )
      case 'estado':
        return (
          <Dado rotulo="Estado">
            {e.estado_nome}
            {e.submetido_em && <small className="ajuda"> · {momentoPt(e.submetido_em)}</small>}
            {e.motivo_cancelamento && <small className="ajuda"> · {e.motivo_cancelamento}</small>}
            {e.submetido_em && e.modo === 'simulacao' && <small className="ajuda"> · modo de ensaio</small>}
          </Dado>
        )
      case 'responsavel':
        return <Dado rotulo="Preparado por">{e.responsavel_nome}</Dado>
      case 'autorizacao':
        if (!e.pedido_em && !e.autorizado_em && !e.motivo_decisao) return null
        return (
          <Dado rotulo="Autorização" largo>
            {e.pedido_em && (
              <>
                Pedida por {e.pedido_por_nome} em {momentoPt(e.pedido_em)}: {e.motivo_pedido}
                <br />
              </>
            )}
            {e.autorizado_em ? (
              <>
                Autorizada por {e.autorizado_por_nome} em {momentoPt(e.autorizado_em)} ({e.autorizado_n} destinatários)
                {e.motivo_decisao && `: ${e.motivo_decisao}`}
              </>
            ) : (
              e.motivo_decisao && <>Recusada: {e.motivo_decisao}</>
            )}
          </Dado>
        )
    }
    return null
  }

  const podeEnviar = meu && e.acoes.editar && (e.estado === 'preparado' || e.estado === 'autorizado')
  const acoes = (
    <>
      {meu && e.acoes.editar && e.estado === 'preparado' && (
        <Link className="botao-secundario" to={`/comunicacao/${e.id}/editar`}>
          Alterar
        </Link>
      )}
      {e.acoes.editar && ['preparado', 'aguarda_autorizacao', 'autorizado'].includes(e.estado) && (
        <button className="botao-secundario" onClick={() => setDecisao('cancelar')}>
          Cancelar envio
        </button>
      )}
      {e.acoes.aprovar && e.estado === 'aguarda_autorizacao' && !meu && (
        <>
          <button className="botao-secundario" onClick={() => setDecisao('recusar')}>
            Recusar
          </button>
          <button
            className="botao-principal"
            disabled={acao.isPending}
            onClick={() => acao.mutate(() => enviosApi.autorizar(e.id))}
          >
            Autorizar
          </button>
        </>
      )}
      {podeEnviar && (
        <button className="botao-principal" onClick={() => setAEnviar(true)} disabled={r.por_enviar === 0}>
          Enviar…
        </button>
      )}
    </>
  )

  return (
    <div className="ficha">
      <CabecalhoRegisto
        modulo="Comunicação"
        caminho="/comunicacao"
        referencia={e.referencia}
        titulo={e.assunto}
        etiqueta={{ texto: e.estado_nome, tipo: ETIQUETA_ENVIO[e.estado] as 'neutra' }}
        acoes={acoes}
      />
      {e.estado !== 'submetido' && e.estado !== 'cancelado' && (
        <p className="aviso" role="note">
          <strong>Ainda não foi enviado.</strong> Preparado não é enviado: só fica enviado depois de carregar em
          «Enviar» e o fornecedor aceitar.
        </p>
      )}
      {acao.error instanceof ErroApi && (
        <p className="erro" role="alert">
          {acao.error.message}
        </p>
      )}
      <BlocosConfiguraveis def={ECRA_ENVIO} modo="ver" registo={comoRegistoCp(e)} campo={campo} />
      <Bloco titulo={`Destinatários (${r.total})`}>
        <ul className="lista-resumo" data-testid="resumo-destinatarios">
          {e.estado !== 'submetido' ? (
            <li>
              Vão receber: <strong>{r.por_enviar}</strong>
            </li>
          ) : (
            <>
              <li>Entregues: {r.estados.entregue}</li>
              <li>Aceites pelo fornecedor (à espera de confirmação de entrega): {r.estados.aceite}</li>
              <li>Sem resposta do fornecedor: {r.estados.submetido}</li>
              <li>Falhados: {r.estados.falhou}</li>
            </>
          )}
          {r.excluidos > 0 && (
            <li>
              Excluídos: {r.excluidos}
              <ul>
                {r.motivos_exclusao.map((m) => (
                  <li key={m.motivo}>
                    {m.motivo} — {m.n}
                  </li>
                ))}
              </ul>
            </li>
          )}
        </ul>
        {r.avisos.map((a) => (
          <p key={a} className="aviso">
            {a}
          </p>
        ))}
        <div className="botoes-linha">
          {meu && e.estado === 'preparado' && e.tipo === 'campanha' && (
            <button
              className="botao-secundario"
              disabled={acao.isPending}
              onClick={() => acao.mutate(() => enviosApi.recalcular(e.id))}
            >
              Recalcular destinatários
            </button>
          )}
          {meu && e.estado === 'submetido' && r.estados.falhou > 0 && (
            <button
              className="botao-secundario"
              disabled={acao.isPending}
              onClick={() => acao.mutate(() => enviosApi.repetir(e.id))}
            >
              Tentar outra vez os falhados
            </button>
          )}
        </div>
        {dest.data && dest.data.length > 0 && (
          <div className="tabela-rolar">
            <table className="tabela tabela-compacta">
              <thead>
                <tr>
                  <th>Nome</th>
                  <th>Email</th>
                  <th>Estado</th>
                  <th>Detalhe</th>
                </tr>
              </thead>
              <tbody>
                {dest.data.map((d) => (
                  <tr key={d.id}>
                    <td>
                      <Link to={`/entidades/${d.entidade}`}>{d.nome}</Link>
                    </td>
                    <td>{d.email || '—'}</td>
                    <td>
                      <span className={`etiqueta etiqueta-${ETIQUETA_DESTINATARIO[d.estado]}`}>{d.estado_nome}</span>
                    </td>
                    <td className="ajuda">
                      {[
                        d.motivo_exclusao,
                        d.ultimo_erro,
                        d.tentativas > 1 ? `${d.tentativas} tentativas` : '',
                        d.aberto_em ? `aberto em ${momentoPt(d.aberto_em)}` : '',
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Bloco>
      <Bloco titulo="Histórico" abertoInicial={false}>
        {() => (
          <HistoricoRegisto
            chave={['envios-email', e.id, 'historico']}
            obter={() => enviosApi.historico(e.id)}
            nomesCampos={NOMES_CAMPOS_ENVIO}
          />
        )}
      </Bloco>
      {aEnviar && <DialogoEnviar envio={e} aoFechar={() => setAEnviar(false)} aoEnviar={atualizar} />}
      <Dialogo
        titulo={decisao === 'cancelar' ? 'Cancelar este envio' : 'Recusar a autorização'}
        aberto={decisao !== null}
        aoFechar={() => setDecisao(null)}
        acoes={
          <>
            <button className="botao-secundario" onClick={() => setDecisao(null)}>
              Voltar
            </button>
            <button
              className="botao-principal"
              disabled={acao.isPending}
              onClick={() =>
                acao.mutate(() =>
                  decisao === 'cancelar' ? enviosApi.cancelar(e.id, motivo) : enviosApi.recusar(e.id, motivo),
                )
              }
            >
              {decisao === 'cancelar' ? 'Cancelar envio' : 'Recusar'}
            </button>
          </>
        }
      >
        <CampoAreaTexto rotulo="Motivo" value={motivo} onChange={(ev) => setMotivo(ev.target.value)} />
        {acao.error instanceof ErroApi && (
          <p className="erro" role="alert">
            {Object.values(acao.error.campos).flat().join(' ') || acao.error.message}
          </p>
        )}
      </Dialogo>
    </div>
  )
}

/** Confirmação expressa: mostra quantos vão receber e os limites. Se ultrapassar um limite interno, quem pode
 * aprovar indica o motivo e excede; os outros pedem autorização. O limite do fornecedor nunca se ultrapassa. */
function DialogoEnviar({
  envio,
  aoFechar,
  aoEnviar,
}: {
  envio: Envio
  aoFechar: () => void
  aoEnviar: (e: Envio) => void
}) {
  const qc = useQueryClient()
  const [n, setN] = useState(envio.resumo.por_enviar)
  const [motivo, setMotivo] = useState('')
  const [bloqueio, setBloqueio] = useState<{
    codigo: string
    mensagem: string
    excessos: Excesso[]
    podeExceder: boolean
  } | null>(null)
  const opcoes = useQuery({ queryKey: ['envios-email', 'opcoes'], queryFn: enviosApi.opcoes })
  const enviar = useMutation({
    mutationFn: (exceder: boolean) => enviosApi.enviar(envio.id, { confirmar_n: n, exceder, motivo }),
    onSuccess: (r) => {
      aoEnviar(r)
      qc.invalidateQueries({ queryKey: ['envios-email', 'opcoes'] })
      aoFechar()
    },
    onError: (err) => {
      if (!(err instanceof ErroApi) || err.estado !== 409) return
      const c = err.corpo as { codigo?: string; n?: number; excessos?: Excesso[]; pode_exceder?: boolean }
      if (c.codigo === 'confirmar' && typeof c.n === 'number') setN(c.n)
      setBloqueio({
        codigo: c.codigo ?? '',
        mensagem: err.message,
        excessos: c.excessos ?? [],
        podeExceder: !!c.pode_exceder,
      })
    },
  })
  const pedir = useMutation({
    mutationFn: () => enviosApi.pedirAutorizacao(envio.id, motivo),
    onSuccess: (r) => {
      aoEnviar(r)
      aoFechar()
    },
  })
  const interno = bloqueio?.codigo === 'limite_interno'
  const fornecedor = bloqueio?.codigo === 'limite_fornecedor'
  return (
    <Dialogo
      titulo="Confirmar o envio"
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Voltar
          </button>
          {interno && !bloqueio.podeExceder && (
            <button className="botao-principal" disabled={pedir.isPending} onClick={() => pedir.mutate()}>
              Pedir autorização
            </button>
          )}
          {interno && bloqueio.podeExceder && (
            <button className="botao-principal" disabled={enviar.isPending} onClick={() => enviar.mutate(true)}>
              Exceder o limite e enviar
            </button>
          )}
          {!interno && !fornecedor && (
            <button
              className="botao-principal"
              disabled={enviar.isPending || n === 0}
              onClick={() => enviar.mutate(false)}
            >
              {enviar.isPending ? 'A enviar…' : `Enviar ${n === 1 ? '1 email' : `${n} emails`}`}
            </button>
          )}
        </>
      }
    >
      {opcoes.data && <AvisoModo modo={opcoes.data.modo} />}
      <p>
        Vai enviar <strong>{n === 1 ? '1 email' : `${n} emails`}</strong> de <strong>{envio.remetente_nome}</strong>.
        Depois de enviado não se desfaz.
      </p>
      {bloqueio && (
        <div className="aviso" role="alert">
          <p>{bloqueio.mensagem}</p>
          {bloqueio.excessos.length > 0 && (
            <ul>
              {bloqueio.excessos.map((x) => (
                <li key={x.limite}>
                  {x.limite}: {x.valor} (já usados {x.usado}, este envio {x.pedido})
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {interno && (
        <CampoAreaTexto
          rotulo={bloqueio.podeExceder ? 'Motivo para exceder o limite' : 'Motivo do pedido de autorização'}
          value={motivo}
          onChange={(ev) => setMotivo(ev.target.value)}
        />
      )}
      {opcoes.data && <Consumo c={opcoes.data.consumo} />}
      {(enviar.error instanceof ErroApi && enviar.error.estado !== 409) || pedir.error instanceof ErroApi ? (
        <p className="erro" role="alert">
          {(() => {
            const er = (pedir.error ?? enviar.error) as ErroApi
            return Object.values(er.campos).flat().join(' ') || er.message
          })()}
        </p>
      ) : null}
    </Dialogo>
  )
}
