import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { CampoAreaTexto, CampoCaixa, CampoMultiplo, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { momentoPt } from '../../componentes/formatar'
import { limitesApi, modelosMensagemApi, remetentesApi, type ModeloMensagem, type Remetente } from './api'
import { AvisoModo } from './Consumo'

const VAZIO: Partial<Remetente> = { tipo: 'individual', nome: '', email: '', responder_para: '', todos: false }

/** Configurações → Emails (F4-07, D-57): ligação ao Brevo, remetentes autorizados e limites por pessoa. */
export function ConfigEmails() {
  const qc = useQueryClient()
  const estado = useQuery({ queryKey: ['emails', 'estado'], queryFn: remetentesApi.estado })
  const remetentes = useQuery({ queryKey: ['emails', 'remetentes'], queryFn: remetentesApi.listar })
  const limites = useQuery({ queryKey: ['emails', 'limites'], queryFn: limitesApi.obter })
  const [edicao, setEdicao] = useState<Partial<Remetente> | null>(null)
  const verificar = useMutation({
    mutationFn: remetentesApi.verificar,
    onSuccess: (r) => qc.setQueryData(['emails', 'remetentes'], r),
  })
  const pessoas = limites.data?.utilizadores ?? []
  const s = estado.data
  return (
    <div className="config-emails">
      <section className="quadro-painel">
        <h2>Ligação ao Brevo</h2>
        {s && <AvisoModo modo={s.modo} />}
        {s && (
          <ul className="lista-resumo">
            <li>Chave do Brevo no servidor: {s.chave_configurada ? 'configurada' : 'não configurada'}</li>
            <li>Avisos de entrega do Brevo: {s.avisos_configurados ? 'ligados' : 'desligados'}</li>
            {s.creditos !== null && <li>Envios ainda disponíveis no plano: {s.creditos}</li>}
            {s.dominios.map((d) => (
              <li key={d.dominio}>
                Domínio {d.dominio}: {d.autenticado ? 'autenticado (SPF/DKIM)' : 'por autenticar'} ·{' '}
                {d.verificado ? 'verificado' : 'por verificar'}
              </li>
            ))}
            {s.erro && s.modo === 'brevo' && <li className="erro">{s.erro}</li>}
          </ul>
        )}
        <p className="ajuda">
          Os limites gerais (empresa, cada pessoa e o limite real do plano do Brevo) mudam-se em{' '}
          <Link to="/configuracoes/parametros">Parâmetros</Link>.
        </p>
      </section>

      <section className="quadro-painel">
        <h2>Remetentes</h2>
        <p className="ajuda">
          O remetente central é o da empresa; cada consultor pode ter o seu remetente individual. Com o Brevo ligado, só
          se envia de remetentes confirmados.
        </p>
        <div className="botoes-linha">
          <button className="botao-principal" onClick={() => setEdicao({ ...VAZIO })}>
            Novo remetente
          </button>
          <button className="botao-secundario" disabled={verificar.isPending} onClick={() => verificar.mutate()}>
            Verificar no Brevo
          </button>
        </div>
        {verificar.error instanceof ErroApi && (
          <p className="erro" role="alert">
            {verificar.error.message}
          </p>
        )}
        <div className="tabela-rolar">
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th>Nome</th>
                <th>Email</th>
                <th>Tipo</th>
                <th>Quem usa</th>
                <th>Brevo</th>
                <th>Ativo</th>
              </tr>
            </thead>
            <tbody>
              {(remetentes.data ?? []).map((r) => (
                <tr key={r.id} onClick={() => setEdicao(r)} className="linha-clicavel">
                  <td>
                    <button type="button" className="ligacao-botao">
                      {r.nome}
                    </button>
                  </td>
                  <td>{r.email}</td>
                  <td>{r.tipo === 'central' ? 'Central' : 'Individual'}</td>
                  <td>
                    {r.tipo === 'individual'
                      ? r.utilizador_nome
                      : r.todos
                        ? 'Todos'
                        : r.autorizados_nomes.join(', ') || '—'}
                  </td>
                  <td title={r.detalhe_verificacao}>
                    {r.verificacao_nome}
                    {r.verificado_em && <small className="ajuda"> · {momentoPt(r.verificado_em)}</small>}
                  </td>
                  <td>{r.ativo ? 'Sim' : 'Não'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="quadro-painel">
        <h2>Limites por pessoa</h2>
        <p className="ajuda">
          Deixe vazio para usar o limite geral de Parâmetros. Escreva 0 para impedir os envios dessa pessoa.
        </p>
        <div className="tabela-rolar">
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th>Pessoa</th>
                <th>Por dia</th>
                <th>Por mês</th>
                <th>Usados (hoje / mês)</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {pessoas.map((p) => (
                <LinhaLimite key={`${p.id}-${p.dia}-${p.mes}`} p={p} />
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <MensagensModelo />
      {edicao && (
        <DialogoRemetente
          inicial={edicao}
          pessoas={pessoas.map((p) => ({ id: p.id, nome: p.nome }))}
          aoFechar={() => setEdicao(null)}
        />
      )}
    </div>
  )
}

function LinhaLimite({ p }: { p: NonNullable<Awaited<ReturnType<typeof limitesApi.obter>>['utilizadores']>[number] }) {
  const qc = useQueryClient()
  const [dia, setDia] = useState(p.dia === null ? '' : String(p.dia))
  const [mes, setMes] = useState(p.mes === null ? '' : String(p.mes))
  const gravar = useMutation({
    mutationFn: () =>
      limitesApi.definir(p.id, { dia: dia === '' ? null : Number(dia), mes: mes === '' ? null : Number(mes) }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['emails', 'limites'] }),
  })
  const alterado = dia !== (p.dia === null ? '' : String(p.dia)) || mes !== (p.mes === null ? '' : String(p.mes))
  return (
    <tr>
      <td>{p.nome}</td>
      <td>
        <input
          aria-label={`Limite diário de ${p.nome}`}
          type="number"
          min={0}
          value={dia}
          placeholder={String(p.uso.dia.limite ?? '')}
          onChange={(e) => setDia(e.target.value)}
        />
      </td>
      <td>
        <input
          aria-label={`Limite mensal de ${p.nome}`}
          type="number"
          min={0}
          value={mes}
          placeholder={String(p.uso.mes.limite ?? '')}
          onChange={(e) => setMes(e.target.value)}
        />
      </td>
      <td>
        {p.uso.dia.usado} / {p.uso.mes.usado}
      </td>
      <td>
        {alterado && (
          <button className="botao-secundario" disabled={gravar.isPending} onClick={() => gravar.mutate()}>
            Guardar
          </button>
        )}
        {gravar.error instanceof ErroApi && <span className="erro">{gravar.error.message}</span>}
      </td>
    </tr>
  )
}

function DialogoRemetente({
  inicial,
  pessoas,
  aoFechar,
}: {
  inicial: Partial<Remetente>
  pessoas: { id: number; nome: string }[]
  aoFechar: () => void
}) {
  const qc = useQueryClient()
  const [r, setR] = useState<Partial<Remetente>>({ autorizados: [], ...inicial })
  const mudar = <K extends keyof Remetente>(k: K, v: Remetente[K]) => setR((a) => ({ ...a, [k]: v }))
  const gravar = useMutation({
    mutationFn: () => {
      const corpo = {
        tipo: r.tipo,
        nome: r.nome,
        email: r.email,
        responder_para: r.responder_para ?? '',
        utilizador: r.tipo === 'individual' ? (r.utilizador ?? null) : null,
        todos: r.tipo === 'central' ? !!r.todos : false,
        autorizados: r.tipo === 'central' ? (r.autorizados ?? []) : [],
        ativo: r.ativo ?? true,
      }
      return r.id ? remetentesApi.atualizar(r.id, corpo) : remetentesApi.criar(corpo)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['emails', 'remetentes'] })
      qc.invalidateQueries({ queryKey: ['envios-email', 'opcoes'] })
      aoFechar()
    },
  })
  const erros = gravar.error instanceof ErroApi ? gravar.error.campos : {}
  return (
    <Dialogo
      titulo={r.id ? 'Alterar remetente' : 'Novo remetente'}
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
        {!r.id && (
          <CampoSelecao
            rotulo="Tipo"
            value={r.tipo}
            onChange={(e) => mudar('tipo', e.target.value as Remetente['tipo'])}
            opcoes={[
              { valor: 'individual', nome: 'Individual (de um consultor)' },
              { valor: 'central', nome: 'Central (da empresa)' },
            ]}
          />
        )}
        <CampoTexto
          rotulo="Nome que aparece"
          value={r.nome ?? ''}
          onChange={(e) => mudar('nome', e.target.value)}
          erro={erros.nome}
        />
        <CampoTexto
          rotulo="Email"
          type="email"
          value={r.email ?? ''}
          onChange={(e) => mudar('email', e.target.value)}
          erro={erros.email}
          ajuda="Tem de estar registado e confirmado como remetente no Brevo."
        />
        <CampoTexto
          rotulo="Responder para (opcional)"
          type="email"
          value={r.responder_para ?? ''}
          onChange={(e) => mudar('responder_para', e.target.value)}
          erro={erros.responder_para}
        />
        {r.tipo === 'individual' ? (
          <CampoSelecao
            rotulo="Consultor"
            vazio="— escolha —"
            value={r.utilizador ?? ''}
            onChange={(e) => mudar('utilizador', e.target.value ? Number(e.target.value) : null)}
            opcoes={pessoas.map((p) => ({ valor: p.id, nome: p.nome }))}
            erro={erros.utilizador}
          />
        ) : (
          <>
            <CampoCaixa
              rotulo="Todos podem usar"
              checked={!!r.todos}
              onChange={(e) => mudar('todos', e.target.checked)}
            />
            {!r.todos && (
              <CampoMultiplo
                rotulo="Quem pode usar"
                opcoes={pessoas}
                valores={r.autorizados ?? []}
                aoMudar={(v) => mudar('autorizados', v)}
              />
            )}
          </>
        )}
        {r.id && (
          <CampoCaixa rotulo="Ativo" checked={r.ativo ?? true} onChange={(e) => mudar('ativo', e.target.checked)} />
        )}
      </div>
      {gravar.error instanceof ErroApi && !Object.keys(erros).length && (
        <p className="erro" role="alert">
          {gravar.error.message}
        </p>
      )}
    </Dialogo>
  )
}

/** Mensagens-modelo do WhatsApp (D-58): {nome}, {nome_completo} e {consultor} são trocados ao abrir a conversa. */
function MensagensModelo() {
  const qc = useQueryClient()
  const lista = useQuery({ queryKey: ['mensagens-modelo'], queryFn: modelosMensagemApi.listar })
  const [edicao, setEdicao] = useState<Partial<ModeloMensagem> | null>(null)
  const gravar = useMutation({
    mutationFn: (m: Partial<ModeloMensagem>) =>
      m.id ? modelosMensagemApi.atualizar(m.id, m) : modelosMensagemApi.criar({ ...m, canal: 'whatsapp' }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['mensagens-modelo'] })
      qc.invalidateQueries({ queryKey: ['whatsapp'] })
      setEdicao(null)
    },
  })
  const erros = gravar.error instanceof ErroApi ? gravar.error.campos : {}
  return (
    <section className="quadro-painel">
      <h2>Mensagens-modelo do WhatsApp</h2>
      <p className="ajuda">
        Textos prontos para escolher ao abrir uma conversa. Use {'{nome}'}, {'{nome_completo}'} e {'{consultor}'} para o
        CRM preencher. Para deixar de usar uma mensagem, tire o visto de «Ativa».
      </p>
      <div className="botoes-linha">
        <button className="botao-principal" onClick={() => setEdicao({ nome: '', texto: '', ativo: true })}>
          Nova mensagem
        </button>
      </div>
      <ul className="lista-relacoes">
        {(lista.data ?? []).map((m) => (
          <li key={m.id}>
            <button type="button" className="ligacao-botao" onClick={() => setEdicao(m)}>
              {m.nome}
            </button>
            <span className="relacao-tipo">{m.texto.slice(0, 80)}</span>
            {!m.ativo && <span className="etiqueta etiqueta-neutra">Desativada</span>}
          </li>
        ))}
      </ul>
      {lista.data?.length === 0 && <p className="ajuda">Ainda não há mensagens-modelo.</p>}
      {edicao && (
        <Dialogo
          titulo={edicao.id ? 'Alterar mensagem-modelo' : 'Nova mensagem-modelo'}
          aberto
          aoFechar={() => setEdicao(null)}
          acoes={
            <>
              <button className="botao-secundario" onClick={() => setEdicao(null)}>
                Cancelar
              </button>
              <button className="botao-principal" disabled={gravar.isPending} onClick={() => gravar.mutate(edicao)}>
                Guardar
              </button>
            </>
          }
        >
          <CampoTexto
            rotulo="Nome"
            value={edicao.nome ?? ''}
            onChange={(e) => setEdicao({ ...edicao, nome: e.target.value })}
            erro={erros.nome}
          />
          <CampoAreaTexto
            rotulo="Mensagem"
            rows={6}
            value={edicao.texto ?? ''}
            onChange={(e) => setEdicao({ ...edicao, texto: e.target.value })}
            erro={erros.texto}
          />
          {edicao.id && (
            <CampoCaixa
              rotulo="Ativa"
              checked={edicao.ativo ?? true}
              onChange={(e) => setEdicao({ ...edicao, ativo: e.target.checked })}
            />
          )}
        </Dialogo>
      )}
    </section>
  )
}
