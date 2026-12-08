import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { ErroApi, pedido } from '../../api/cliente'
import { CampoAreaTexto, CampoCaixa, CampoMultiplo, CampoSelecao } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { CAMINHOS } from '../../componentes/personalizados'
import { DescricaoMovimento, DialogoDecisao, type Movimento, type Pessoa } from '../../componentes/Titularidade'

const nomePessoa = (p: Pessoa) => (p.equipa ? `${p.nome} (${p.equipa})` : p.nome)

type Pendente = Movimento & { ecra: string; registo_id: number; registo_titulo: string }
interface OpcoesMassa {
  pessoas: (Pessoa & { ativo: boolean })[]
  destinos: Pessoa[]
  previa: { ecra: string; nome: string; total: number }[] | null
}

/**
 * Pedidos e transferências (D-76): os pedidos de transferência ou partilha à espera de decisão, num só sítio, e
 * a transferência de todos os registos de uma pessoa (por exemplo, quem sai da empresa). Tudo validado no servidor.
 */
export function Responsaveis() {
  return (
    <section>
      <h2>Pedidos e transferências</h2>
      <PedidosPendentes />
      <TransferirTudo />
    </section>
  )
}

function PedidosPendentes() {
  const qc = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['titularidade', 'pendentes'],
    queryFn: () => pedido<Pendente[]>('/api/titularidade/pendentes/'),
  })
  const [aDecidir, setADecidir] = useState<{ m: Pendente; decisao: 'aprovar' | 'recusar' | 'cancelar' } | null>(null)
  return (
    <div className="cartao">
      <h3>Pedidos por decidir</h3>
      <p className="ajuda">
        Pedidos de transferência ou de partilha que pode autorizar ou recusar, e os que fez e ainda não foram decididos.
      </p>
      {isLoading && <p className="ajuda">A carregar…</p>}
      {data?.length === 0 && <p>Não há pedidos à espera de decisão.</p>}
      {!!data?.length && (
        <ul className="lista-movimentos">
          {data.map((m) => (
            <li key={m.id}>
              <p>
                {CAMINHOS[m.ecra] ? (
                  <Link to={`${CAMINHOS[m.ecra]}/${m.registo_id}`}>{m.registo_titulo}</Link>
                ) : (
                  m.registo_titulo
                )}
              </p>
              <DescricaoMovimento m={m} />
              <div className="botoes-linha">
                {m.pode_decidir && (
                  <>
                    <button className="botao-principal" onClick={() => setADecidir({ m, decisao: 'aprovar' })}>
                      Autorizar
                    </button>
                    <button className="botao-secundario" onClick={() => setADecidir({ m, decisao: 'recusar' })}>
                      Recusar
                    </button>
                  </>
                )}
                {m.pode_cancelar && (
                  <button className="botao-secundario" onClick={() => setADecidir({ m, decisao: 'cancelar' })}>
                    Cancelar o meu pedido
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {aDecidir && (
        <DialogoDecisao
          url={`/api/titularidade/${aDecidir.m.ecra}/${aDecidir.m.registo_id}/${aDecidir.m.id}/decidir/`}
          movimento={aDecidir.m}
          decisao={aDecidir.decisao}
          aoFechar={() => setADecidir(null)}
          aoGravar={() => {
            setADecidir(null)
            qc.invalidateQueries()
          }}
        />
      )}
    </div>
  )
}

function TransferirTudo() {
  const qc = useQueryClient()
  const [de, setDe] = useState('')
  const [para, setPara] = useState('')
  const [escolhidos, setEscolhidos] = useState<string[] | null>(null)
  const [motivo, setMotivo] = useState('')
  const [manter, setManter] = useState(false)
  const [confirmar, setConfirmar] = useState(false)
  const [erros, setErros] = useState<Record<string, string>>({})
  const [feito, setFeito] = useState<string | null>(null)
  const base = useQuery({
    queryKey: ['titularidade', 'em-massa', de],
    queryFn: () => pedido<OpcoesMassa>(`/api/titularidade/em-massa/${de ? `?de=${de}` : ''}`),
    retry: false,
  })
  const previa = base.data?.previa ?? []
  const ecras = escolhidos ?? previa.map((p) => p.ecra)
  const total = previa.filter((p) => ecras.includes(p.ecra)).reduce((s, p) => s + p.total, 0)
  const nome = (id: string) => base.data?.pessoas.find((p) => String(p.id) === id)?.nome ?? ''
  const gravar = useMutation({
    mutationFn: () =>
      pedido<{ total: number }>('/api/titularidade/em-massa/', {
        json: { de: Number(de), para: Number(para), ecras, motivo, manter_partilha: manter, confirmar_total: total },
      }),
    onSuccess: (r) => {
      setConfirmar(false)
      setFeito(`Foram transferidos ${r.total} registos de ${nome(de)} para ${nome(para)}.`)
      setEscolhidos(null)
      setMotivo('')
      qc.invalidateQueries()
    },
    onError: (e) => {
      setConfirmar(false)
      if (e instanceof ErroApi)
        setErros({
          ...Object.fromEntries(Object.entries(e.campos).map(([k, v]) => [k, v.join(' ')])),
          geral: e.message,
        })
      else setErros({ geral: 'Não foi possível transferir.' })
    },
  })
  // Sem permissão para transferir registos de outras pessoas: a secção não aparece.
  if (base.error) return null
  if (!base.data) return null
  const validar = () => {
    const e: Record<string, string> = {}
    if (!de) e.de = 'Escolha a pessoa.'
    if (!para) e.para = 'Escolha quem fica com os registos.'
    if (para && para === de) e.para = 'Escolha outra pessoa.'
    if (!ecras.length || !total) e.ecras = 'Não há registos para transferir.'
    if (motivo.trim().length < 3) e.motivo = 'Indique o motivo.'
    setErros(e)
    if (!Object.keys(e).length) setConfirmar(true)
  }
  return (
    <div className="cartao">
      <h3>Transferir todos os registos de uma pessoa</h3>
      <p className="ajuda">
        Por exemplo, quando alguém sai da empresa ou fica muito tempo ausente. Só passam os registos de que essa pessoa
        é a responsável e que pode transferir. Cada registo fica com o seu histórico e com a indicação de quem
        transferiu e porquê.
      </p>
      {feito && <p className="aviso-sucesso">{feito}</p>}
      <div className="grelha-campos">
        <CampoSelecao
          rotulo="De (pessoa que deixa os registos)"
          value={de}
          vazio="Escolha…"
          opcoes={base.data.pessoas.map((p) => ({
            valor: p.id,
            nome: `${nomePessoa(p)}${p.ativo ? '' : ' — inativo'}`,
          }))}
          onChange={(e) => {
            setDe(e.target.value)
            setEscolhidos(null)
            setFeito(null)
          }}
          erro={erros.de}
        />
        <CampoSelecao
          rotulo="Para (quem fica com os registos)"
          value={para}
          vazio="Escolha…"
          opcoes={base.data.destinos
            .filter((p) => String(p.id) !== de)
            .map((p) => ({ valor: p.id, nome: nomePessoa(p) }))}
          onChange={(e) => setPara(e.target.value)}
          erro={erros.para}
        />
      </div>
      {de && base.data.previa && (
        <>
          {previa.length === 0 ? (
            <p>Esta pessoa não tem registos que possa transferir.</p>
          ) : (
            <>
              <CampoMultiplo
                rotulo="Tipos de registo a transferir"
                opcoes={previa.map((p, i) => ({ id: i + 1, nome: `${p.nome} (${p.total})` }))}
                valores={previa.map((p, i) => (ecras.includes(p.ecra) ? i + 1 : 0)).filter(Boolean)}
                aoMudar={(ids) => setEscolhidos(previa.filter((_p, i) => ids.includes(i + 1)).map((p) => p.ecra))}
                erro={erros.ecras}
              />
              <CampoAreaTexto
                rotulo="Motivo"
                value={motivo}
                onChange={(e) => setMotivo(e.target.value)}
                erro={erros.motivo}
              />
              <CampoCaixa
                rotulo="Manter a pessoa anterior com acesso (partilha), quando o registo o permite"
                checked={manter}
                onChange={(e) => setManter(e.target.checked)}
              />
              {erros.geral && <p className="erro">{erros.geral}</p>}
              <button className="botao-principal" disabled={!total} onClick={validar}>
                Transferir {total} registos
              </button>
            </>
          )}
        </>
      )}
      {confirmar && (
        <Dialogo
          titulo="Confirmar a transferência"
          aberto
          aoFechar={() => setConfirmar(false)}
          acoes={
            <>
              <button className="botao-secundario" onClick={() => setConfirmar(false)}>
                Voltar
              </button>
              <button className="botao-principal" disabled={gravar.isPending} onClick={() => gravar.mutate()}>
                Confirmar e transferir
              </button>
            </>
          }
        >
          <p>
            Vai passar <strong>{total} registos</strong> de <strong>{nome(de)}</strong> para{' '}
            <strong>{nome(para)}</strong>:
          </p>
          <ul>
            {previa
              .filter((p) => ecras.includes(p.ecra))
              .map((p) => (
                <li key={p.ecra}>
                  {p.nome}: {p.total}
                </li>
              ))}
          </ul>
          <p className="ajuda">Os outros registos relacionados não mudam. Fica tudo registado na auditoria.</p>
        </Dialogo>
      )}
    </div>
  )
}
