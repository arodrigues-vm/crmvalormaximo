import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import { ErroApi, pedido } from '../api/cliente'
import { Bloco } from './Bloco'
import { CampoAreaTexto, CampoCaixa, CampoSelecao } from './campos'
import { Dialogo } from './Dialogo'
import { momentoPt } from './formatar'

export type Pessoa = { id: number; nome: string; equipa: string | null }
type Tipo = 'transferencia' | 'partilha' | 'fim_partilha'

export interface Movimento {
  id: number
  tipo: Tipo
  tipo_nome: string
  estado: 'pendente' | 'executado' | 'recusado' | 'cancelado'
  estado_nome: string
  de: Pessoa | null
  para: Pessoa
  motivo: string
  requerente: Pessoa
  pedido_em: string
  decidido_por: Pessoa | null
  decidido_em: string | null
  motivo_decisao: string
  pode_decidir: boolean
  pode_cancelar: boolean
}

export interface EstadoTitularidade {
  responsavel: Pessoa | null
  partilhada_com: Pessoa[]
  partilha_disponivel: boolean
  pode_transferir: boolean
  pode_partilhar: boolean
  pode_pedir: boolean
  destinos_transferir: Pessoa[]
  destinos_partilhar: Pessoa[]
  movimentos: Movimento[]
}

const nomePessoa = (p: Pessoa | null) => (p ? (p.equipa ? `${p.nome} (${p.equipa})` : p.nome) : '—')

/**
 * Responsável e partilhas de um registo (F1-06, D-65). Quem tem a permissão transfere ou partilha logo; quem só
 * edita o registo faz um pedido, que quem pode autorizar aprova ou recusa. Tudo validado no servidor.
 */
export function Titularidade({ ecra, id }: { ecra: string; id: number }) {
  const qc = useQueryClient()
  const chave = ['titularidade', ecra, id]
  const base = `/api/titularidade/${ecra}/${id}/`
  const { data } = useQuery({ queryKey: chave, queryFn: () => pedido<EstadoTitularidade>(base) })
  const [aPedir, setAPedir] = useState<{ tipo: Tipo; para?: Pessoa } | null>(null)
  const [aDecidir, setADecidir] = useState<{ m: Movimento; decisao: 'aprovar' | 'recusar' | 'cancelar' } | null>(null)
  if (!data) return null
  const atualizar = (novo: EstadoTitularidade) => {
    qc.setQueryData(chave, novo)
    // O registo mudou (responsável, versão): recarregar a ficha e as listas do módulo.
    qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== 'titularidade' })
  }
  const pendentes = data.movimentos.filter((m) => m.estado === 'pendente')
  const feitos = data.movimentos.filter((m) => m.estado !== 'pendente')
  const podePartilha = data.partilha_disponivel && (data.pode_partilhar || data.pode_pedir)
  const resumo = [
    nomePessoa(data.responsavel),
    data.partilhada_com.length ? `partilhado com ${data.partilhada_com.length}` : '',
    pendentes.length ? `${pendentes.length} pedido(s) por decidir` : '',
  ]
    .filter(Boolean)
    .join(' · ')

  return (
    <Bloco titulo="Responsável e partilhas" abertoInicial={pendentes.some((m) => m.pode_decidir)} resumo={resumo}>
      {/* D-77: os dois campos no mesmo formato das fichas — o nome em cima e os dados por baixo. */}
      <dl className="grelha-dados titularidade">
        <div className="dado">
          <dt>Responsável</dt>
          <dd>{nomePessoa(data.responsavel)}</dd>
        </div>
        {data.partilha_disponivel && (
          <div className="dado">
            <dt>Partilhado com</dt>
            <dd>
              {data.partilhada_com.length === 0 && 'Ninguém'}
              {data.partilhada_com.map((p) => (
                <div key={p.id} className="titularidade-pessoa">
                  {nomePessoa(p)}
                  {podePartilha && (
                    <button
                      type="button"
                      className="ligacao-botao"
                      onClick={() => setAPedir({ tipo: 'fim_partilha', para: p })}
                    >
                      {data.pode_partilhar ? 'Deixar de partilhar' : 'Pedir para deixar de partilhar'}
                    </button>
                  )}
                </div>
              ))}
            </dd>
          </div>
        )}
      </dl>
      <div className="acoes-formulario">
        {(data.pode_transferir || data.pode_pedir) && (
          <button type="button" className="botao-secundario" onClick={() => setAPedir({ tipo: 'transferencia' })}>
            {data.pode_transferir ? 'Transferir…' : 'Pedir transferência…'}
          </button>
        )}
        {podePartilha && (
          <button type="button" className="botao-secundario" onClick={() => setAPedir({ tipo: 'partilha' })}>
            {data.pode_partilhar ? 'Partilhar…' : 'Pedir partilha…'}
          </button>
        )}
      </div>
      {pendentes.length > 0 && (
        <>
          <h3 className="subtitulo-bloco">À espera de autorização</h3>
          <ul className="lista-movimentos">
            {pendentes.map((m) => (
              <li key={m.id}>
                <DescricaoMovimento m={m} />
                <div className="acoes-formulario">
                  {m.pode_decidir && (
                    <>
                      <button
                        type="button"
                        className="botao-principal"
                        onClick={() => setADecidir({ m, decisao: 'aprovar' })}
                      >
                        Autorizar
                      </button>
                      <button
                        type="button"
                        className="botao-secundario"
                        onClick={() => setADecidir({ m, decisao: 'recusar' })}
                      >
                        Recusar
                      </button>
                    </>
                  )}
                  {m.pode_cancelar && (
                    <button
                      type="button"
                      className="botao-secundario"
                      onClick={() => setADecidir({ m, decisao: 'cancelar' })}
                    >
                      Cancelar pedido
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      {feitos.length > 0 && (
        <>
          <h3 className="subtitulo-bloco">Registo de transferências e partilhas</h3>
          <ul className="lista-movimentos">
            {feitos.map((m) => (
              <li key={m.id}>
                <DescricaoMovimento m={m} />
              </li>
            ))}
          </ul>
        </>
      )}
      {aPedir && (
        <DialogoPedido
          base={base}
          estado={data}
          tipo={aPedir.tipo}
          paraFixo={aPedir.para}
          aoFechar={() => setAPedir(null)}
          aoGravar={(n) => {
            atualizar(n)
            setAPedir(null)
          }}
        />
      )}
      {aDecidir && (
        <DialogoDecisao
          url={`${base}${aDecidir.m.id}/decidir/`}
          movimento={aDecidir.m}
          decisao={aDecidir.decisao}
          aoFechar={() => setADecidir(null)}
          aoGravar={(n) => {
            atualizar(n)
            setADecidir(null)
          }}
        />
      )}
    </Bloco>
  )
}

export function DescricaoMovimento({ m }: { m: Movimento }) {
  const destino = m.tipo === 'transferencia' ? `${nomePessoa(m.de)} → ${nomePessoa(m.para)}` : nomePessoa(m.para)
  return (
    <div>
      <strong>{m.tipo_nome}</strong>: {destino}{' '}
      <span
        className={`etiqueta etiqueta-${m.estado === 'executado' ? 'sucesso' : m.estado === 'pendente' ? 'aviso' : 'neutra'}`}
      >
        {m.estado_nome}
      </span>
      <p className="ajuda">
        Pedido por {m.requerente.nome} em {momentoPt(m.pedido_em)}
        {m.decidido_por &&
          m.decidido_em &&
          m.estado !== 'cancelado' &&
          ` · ${m.estado === 'recusado' ? 'recusado' : 'autorizado'} por ${m.decidido_por.nome} em ${momentoPt(m.decidido_em)}`}
      </p>
      <p className="texto-livre">Motivo: {m.motivo}</p>
      {m.motivo_decisao && <p className="texto-livre">Decisão: {m.motivo_decisao}</p>}
    </div>
  )
}

const TITULOS: Record<Tipo, [string, string]> = {
  transferencia: ['Transferir para outra pessoa', 'Pedir transferência'],
  partilha: ['Partilhar com outra pessoa', 'Pedir partilha'],
  fim_partilha: ['Deixar de partilhar', 'Pedir para deixar de partilhar'],
}

function DialogoPedido({
  base,
  estado,
  tipo,
  paraFixo,
  aoFechar,
  aoGravar,
}: {
  base: string
  estado: EstadoTitularidade
  tipo: Tipo
  paraFixo?: Pessoa
  aoFechar: () => void
  aoGravar: (n: EstadoTitularidade) => void
}) {
  const direto = tipo === 'transferencia' ? estado.pode_transferir : estado.pode_partilhar
  const candidatos = (tipo === 'transferencia' ? estado.destinos_transferir : estado.destinos_partilhar).filter(
    (p) =>
      p.id !== estado.responsavel?.id && (tipo !== 'partilha' || !estado.partilhada_com.some((x) => x.id === p.id)),
  )
  const requerentes = [
    ...new Map(
      [estado.responsavel, ...estado.destinos_transferir, ...estado.destinos_partilhar]
        .filter((p): p is Pessoa => !!p)
        .map((p) => [p.id, p]),
    ).values(),
  ]
  const [para, setPara] = useState(paraFixo ? String(paraFixo.id) : '')
  const [motivo, setMotivo] = useState('')
  const [manter, setManter] = useState(false)
  const [aPedidoDe, setAPedidoDe] = useState('')
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const gravar = useMutation({
    mutationFn: () =>
      pedido<EstadoTitularidade>(base, {
        json: {
          tipo,
          para: Number(para),
          motivo,
          manter_partilha: manter,
          ...(direto && aPedidoDe ? { a_pedido_de: Number(aPedidoDe) } : {}),
        },
      }),
    onSuccess: aoGravar,
    onError: (e) =>
      setErros(
        e instanceof ErroApi && Object.keys(e.campos).length
          ? e.campos
          : { motivo: [e instanceof ErroApi ? e.message : 'Não foi possível gravar.'] },
      ),
  })
  function submeter(e: FormEvent) {
    e.preventDefault()
    const faltam: Record<string, string[]> = {}
    if (!para) faltam.para = ['Escolha a pessoa.']
    if (motivo.trim().length < 3) faltam.motivo = ['Indique o motivo.']
    if (Object.keys(faltam).length) setErros(faltam)
    else gravar.mutate()
  }
  const [tituloDireto, tituloPedido] = TITULOS[tipo]
  return (
    <Dialogo
      titulo={direto ? tituloDireto : tituloPedido}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" type="submit" form="pedido-titularidade" disabled={gravar.isPending}>
            {direto ? 'Confirmar' : 'Enviar pedido'}
          </button>
        </>
      }
    >
      <form id="pedido-titularidade" className="grelha-campos" onSubmit={submeter} noValidate>
        {!direto && (
          <p className="ajuda largo">
            Não tem autorização para fazer isto diretamente: o pedido vai para quem pode autorizar (Administrador ou
            Responsável de Equipa), que é avisado.
          </p>
        )}
        {paraFixo ? (
          <p className="largo">
            Pessoa: <strong>{nomePessoa(paraFixo)}</strong>
          </p>
        ) : (
          <CampoSelecao
            rotulo={tipo === 'transferencia' ? 'Novo responsável' : 'Partilhar com'}
            vazio="—"
            value={para}
            onChange={(e) => setPara(e.target.value)}
            opcoes={candidatos.map((p) => ({ valor: p.id, nome: nomePessoa(p) }))}
            erro={erros.para}
            largo
          />
        )}
        <CampoAreaTexto
          rotulo="Motivo"
          value={motivo}
          onChange={(e) => setMotivo(e.target.value)}
          erro={erros.motivo ?? erros.detail}
          largo
        />
        {tipo === 'transferencia' && (
          <div className="largo">
            <CampoCaixa
              rotulo="Continuar a partilhar com o responsável atual"
              checked={manter}
              onChange={(e) => setManter(e.target.checked)}
            />
          </div>
        )}
        {direto && (
          <CampoSelecao
            rotulo="A pedido de"
            vazio="Eu próprio"
            value={aPedidoDe}
            onChange={(e) => setAPedidoDe(e.target.value)}
            opcoes={requerentes.map((p) => ({ valor: p.id, nome: nomePessoa(p) }))}
            erro={erros.a_pedido_de}
            ajuda="Se outra pessoa lhe pediu esta alteração, indique-a para ficar registado."
            largo
          />
        )}
        <p className="ajuda largo">Só este registo muda: os registos relacionados ficam como estão.</p>
      </form>
    </Dialogo>
  )
}

export function DialogoDecisao({
  url,
  movimento,
  decisao,
  aoFechar,
  aoGravar,
}: {
  url: string
  movimento: Movimento
  decisao: 'aprovar' | 'recusar' | 'cancelar'
  aoFechar: () => void
  aoGravar: (n: EstadoTitularidade) => void
}) {
  const [motivo, setMotivo] = useState('')
  const [erro, setErro] = useState<string | undefined>()
  const gravar = useMutation({
    mutationFn: () => pedido<EstadoTitularidade>(url, { json: { decisao, motivo } }),
    onSuccess: aoGravar,
    onError: (e) => setErro(e instanceof ErroApi ? (e.campos.motivo?.join(' ') ?? e.message) : 'Não foi possível.'),
  })
  const titulo = { aprovar: 'Autorizar pedido', recusar: 'Recusar pedido', cancelar: 'Cancelar pedido' }[decisao]
  return (
    <Dialogo
      titulo={titulo}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Voltar
          </button>
          <button
            className={decisao === 'aprovar' ? 'botao-principal' : 'botao-perigo'}
            disabled={gravar.isPending}
            onClick={() => {
              if (decisao === 'recusar' && motivo.trim().length < 3) setErro('Indique o motivo da recusa.')
              else gravar.mutate()
            }}
          >
            {titulo}
          </button>
        </>
      }
    >
      <DescricaoMovimento m={movimento} />
      <CampoAreaTexto
        rotulo={decisao === 'recusar' ? 'Motivo da recusa' : 'Observação (opcional)'}
        value={motivo}
        onChange={(e) => setMotivo(e.target.value)}
        erro={erro}
      />
    </Dialogo>
  )
}
