import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { CampoAreaTexto, CampoMultiplo, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { momentoPt } from '../../componentes/formatar'
import { automacoesApi, type Automacao } from './api'

const NOVA: Partial<Automacao> = {
  nome: '',
  descricao: '',
  gatilho: 'oportunidade_criada',
  acao: 'notificar',
  condicoes: { listas: {} },
  parametros: { titulo: '', texto: '', destinatario: 'responsavel', prazo_dias: 1 },
  ativo: false,
}

/** Configurações → Automações (D-59): «quando … (e …), criar tarefa ou avisar». Ligar/desligar; ver execuções. */
export function Automacoes() {
  const qc = useQueryClient()
  const lista = useQuery({ queryKey: ['automacoes'], queryFn: automacoesApi.listar })
  const [edicao, setEdicao] = useState<Partial<Automacao> | null>(null)
  const [verExec, setVerExec] = useState<Automacao | null>(null)
  const ligar = useMutation({
    mutationFn: (a: Automacao) => automacoesApi.atualizar(a.id, { ativo: !a.ativo }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['automacoes'] }),
  })
  return (
    <section className="quadro-painel">
      <h2>Automações</h2>
      <p className="ajuda">
        Cada automação faz uma coisa quando algo acontece: <strong>criar uma tarefa</strong> ou <strong>avisar</strong>{' '}
        alguém. Só reage ao que acontecer depois de a ligar, nunca repete o mesmo acontecimento e não dá acesso a
        registos que a pessoa não pode ver. Corre de 5 em 5 minutos.
      </p>
      <div className="botoes-linha">
        <button className="botao-principal" onClick={() => setEdicao({ ...NOVA })}>
          Nova automação
        </button>
      </div>
      <table className="tabela tabela-compacta">
        <thead>
          <tr>
            <th>Nome</th>
            <th>Quando</th>
            <th>Faz</th>
            <th>Execuções</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          {(lista.data ?? []).map((a) => (
            <tr key={a.id}>
              <td>
                <button type="button" className="ligacao-botao" onClick={() => setEdicao(a)}>
                  {a.nome}
                </button>
                {a.descricao && <small className="ajuda"> · {a.descricao}</small>}
              </td>
              <td>
                {a.gatilho_nome}
                {a.condicoes.dias !== undefined && ` (${a.condicoes.dias} dias)`}
              </td>
              <td>{a.acao_nome}</td>
              <td>
                <button type="button" className="ligacao-botao" onClick={() => setVerExec(a)}>
                  {a.resumo.feita ?? 0} feitas · {a.resumo.ignorada ?? 0} ignoradas · {a.resumo.falhou ?? 0} falhas
                </button>
              </td>
              <td>
                <label className="caixa">
                  <input
                    type="checkbox"
                    checked={a.ativo}
                    aria-label={`Ligar ${a.nome}`}
                    onChange={() => ligar.mutate(a)}
                  />
                  {a.ativo ? 'Ligada' : 'Desligada'}
                </label>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {edicao && <DialogoAutomacao inicial={edicao} aoFechar={() => setEdicao(null)} />}
      {verExec && <DialogoExecucoes a={verExec} aoFechar={() => setVerExec(null)} />}
    </section>
  )
}

function DialogoAutomacao({ inicial, aoFechar }: { inicial: Partial<Automacao>; aoFechar: () => void }) {
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: ['automacoes', 'opcoes'], queryFn: automacoesApi.opcoes })
  const [a, setA] = useState<Partial<Automacao>>(inicial)
  const g = opcoes.data?.gatilhos.find((x) => x.valor === a.gatilho)
  const p = a.parametros ?? { titulo: '', destinatario: 'responsavel' as const }
  const listas = a.condicoes?.listas ?? {}
  const mudarP = (x: Partial<typeof p>) => setA({ ...a, parametros: { ...p, ...x } })
  const gravar = useMutation({
    mutationFn: () => {
      const corpo = {
        nome: a.nome,
        descricao: a.descricao,
        gatilho: a.gatilho,
        acao: a.acao,
        condicoes: a.condicoes,
        parametros: a.parametros,
      }
      return a.id ? automacoesApi.atualizar(a.id, corpo) : automacoesApi.criar(corpo)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['automacoes'] })
      aoFechar()
    },
  })
  const erros = gravar.error instanceof ErroApi ? gravar.error.campos : {}
  return (
    <Dialogo
      titulo={a.id ? 'Alterar automação' : 'Nova automação'}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" disabled={gravar.isPending} onClick={() => gravar.mutate()}>
            Guardar
          </button>
        </>
      }
    >
      <div className="grelha-campos">
        <CampoTexto
          rotulo="Nome"
          value={a.nome ?? ''}
          onChange={(e) => setA({ ...a, nome: e.target.value })}
          erro={erros.nome}
        />
        <CampoSelecao
          rotulo="Quando"
          value={a.gatilho}
          onChange={(e) => {
            const novo = opcoes.data?.gatilhos.find((x) => x.valor === e.target.value)
            setA({
              ...a,
              gatilho: e.target.value,
              acao: novo?.pode_criar_tarefa ? a.acao : 'notificar',
              condicoes: { listas: {}, ...(novo?.dias ? { dias: 0 } : {}) },
            })
          }}
          opcoes={(opcoes.data?.gatilhos ?? []).map((x) => ({ valor: x.valor, nome: `${x.nome} (${x.modulo})` }))}
          erro={erros.gatilho}
        />
        {g?.dias && (
          <CampoTexto
            rotulo={`Dias: ${g.dias}`}
            type="number"
            min={0}
            max={365}
            value={a.condicoes?.dias ?? 0}
            onChange={(e) => setA({ ...a, condicoes: { ...a.condicoes, dias: Number(e.target.value) } })}
          />
        )}
        {(g?.listas ?? [])
          .filter((l) => l.chave in listas)
          .map((l) => (
            <CampoMultiplo
              key={l.chave}
              rotulo={`Só se ${l.nome}`}
              opcoes={l.opcoes}
              valores={listas[l.chave] ?? []}
              aoMudar={(v) => setA({ ...a, condicoes: { ...a.condicoes, listas: { ...listas, [l.chave]: v } } })}
            />
          ))}
        {(g?.listas ?? []).some((l) => !(l.chave in listas)) && (
          <CampoSelecao
            rotulo="Acrescentar condição (opcional)"
            vazio="— nenhuma —"
            value=""
            onChange={(e) =>
              e.target.value &&
              setA({ ...a, condicoes: { ...a.condicoes, listas: { ...listas, [e.target.value]: [] } } })
            }
            opcoes={(g?.listas ?? [])
              .filter((l) => !(l.chave in listas))
              .map((l) => ({ valor: l.chave, nome: l.nome }))}
          />
        )}
        <CampoSelecao
          rotulo="Fazer"
          value={a.acao}
          onChange={(e) => setA({ ...a, acao: e.target.value })}
          opcoes={(opcoes.data?.acoes ?? []).filter((x) => x.valor !== 'criar_tarefa' || g?.pode_criar_tarefa)}
          erro={erros.acao}
        />
        <CampoSelecao
          rotulo={a.acao === 'criar_tarefa' ? 'Responsável da tarefa' : 'Avisar'}
          value={String(p.destinatario)}
          onChange={(e) =>
            mudarP({ destinatario: e.target.value === 'responsavel' ? 'responsavel' : Number(e.target.value) })
          }
          opcoes={[
            { valor: 'responsavel', nome: 'O responsável do registo' },
            ...(opcoes.data?.pessoas ?? []).map((x) => ({ valor: x.id, nome: x.nome })),
          ]}
        />
        {a.acao === 'criar_tarefa' && (
          <CampoTexto
            rotulo="Prazo da tarefa (dias depois)"
            type="number"
            min={0}
            max={365}
            value={p.prazo_dias ?? 0}
            onChange={(e) => mudarP({ prazo_dias: Number(e.target.value) })}
          />
        )}
      </div>
      <CampoTexto
        rotulo={a.acao === 'criar_tarefa' ? 'Título da tarefa' : 'Título do aviso'}
        largo
        value={p.titulo}
        onChange={(e) => mudarP({ titulo: e.target.value })}
        ajuda="Pode usar {nome} e {referencia} do registo."
      />
      <CampoAreaTexto
        rotulo="Texto (opcional)"
        value={p.texto ?? ''}
        onChange={(e) => mudarP({ texto: e.target.value })}
      />
      <CampoAreaTexto
        rotulo="Descrição (para o Administrador)"
        value={a.descricao ?? ''}
        onChange={(e) => setA({ ...a, descricao: e.target.value })}
      />
      {gravar.error instanceof ErroApi && (
        <p className="erro" role="alert">
          {Object.values(erros).flat().join(' ') || gravar.error.message}
        </p>
      )}
    </Dialogo>
  )
}

function DialogoExecucoes({ a, aoFechar }: { a: Automacao; aoFechar: () => void }) {
  const { data = [] } = useQuery({
    queryKey: ['automacoes', a.id, 'execucoes'],
    queryFn: () => automacoesApi.execucoes(a.id),
  })
  return (
    <Dialogo
      titulo={`Execuções: ${a.nome}`}
      aberto
      aoFechar={aoFechar}
      acoes={
        <button className="botao-principal" onClick={aoFechar}>
          Fechar
        </button>
      }
    >
      {data.length === 0 && <p className="ajuda">Ainda não correu.</p>}
      <ul className="lista-relacoes">
        {data.map((e) => (
          <li key={e.id}>
            <span>{momentoPt(e.momento)}</span>
            <span
              className={`etiqueta etiqueta-${e.resultado === 'feita' ? 'sucesso' : e.resultado === 'falhou' ? 'perigo' : 'neutra'}`}
            >
              {e.resultado_nome}
            </span>
            <small className="ajuda">{e.detalhe}</small>
          </li>
        ))}
      </ul>
    </Dialogo>
  )
}
