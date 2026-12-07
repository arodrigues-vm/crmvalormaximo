import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../../api/cliente'
import { CampoAreaTexto, CampoMultiplo, CampoSelecao, CampoTexto } from '../../../componentes/campos'
import { Dialogo } from '../../../componentes/Dialogo'
import { dataPt, momentoPt } from '../../../componentes/formatar'
import { relatorioApi, type ConfigRelatorio, type LigacaoRelatorio } from '../api'

/*
 * Partilhar o relatório com os proprietários (D-72): enviar por email (mensagem, ligação e PDF em anexo), criar
 * uma ligação de consulta sempre atualizada e ver o histórico do que já foi impresso, descarregado ou enviado.
 */

const NOMES_FORMA: Record<string, string> = {
  impresso: 'Impresso / PDF do ecrã',
  pdf: 'PDF simples',
  email: 'Email',
  ligacao: 'Ligação criada',
}

async function copiar(texto: string) {
  try {
    await navigator.clipboard.writeText(texto)
    return true
  } catch {
    return false
  }
}

export function Partilhar({ id, config }: { id: string; config: ConfigRelatorio }) {
  const qc = useQueryClient()
  const [janela, setJanela] = useState<'email' | 'ligacao' | null>(null)
  const historico = useQuery({
    queryKey: ['angariacoes', id, 'relatorio-historico'],
    queryFn: () => relatorioApi.historico(id),
  })
  const atualizar = () => qc.invalidateQueries({ queryKey: ['angariacoes', id, 'relatorio-historico'] })
  const ligacoes = historico.data?.ligacoes ?? []
  const lista = historico.data?.historico ?? []
  // Todas as ligações que ainda funcionam (para as poder desligar) e só as 3 últimas que já não funcionam.
  const visiveis = [...ligacoes.filter((l) => l.disponivel), ...ligacoes.filter((l) => !l.disponivel).slice(0, 3)]

  return (
    <section className="relatorio-partilhar" aria-label="Partilhar com os proprietários">
      <h2>Partilhar com os proprietários</h2>
      <div className="relatorio-botoes">
        <button className="botao-secundario" onClick={() => setJanela('email')}>
          Enviar por email…
        </button>
        <button className="botao-secundario" onClick={() => setJanela('ligacao')}>
          Criar ligação de consulta…
        </button>
      </div>

      {ligacoes.length > 0 && (
        <>
          <h3>Ligações de consulta</h3>
          <ul className="relatorio-lista">
            {visiveis.map((l) => (
              <Ligacao key={l.id} id={id} l={l} aoMudar={atualizar} />
            ))}
          </ul>
        </>
      )}

      <h3>Histórico</h3>
      {historico.isError && <p className="erro">{historico.error.message}</p>}
      {lista.length === 0 && !historico.isLoading && <p className="ajuda">Ainda não foi impresso nem enviado.</p>}
      <ul className="relatorio-lista">
        {lista.slice(0, 15).map((h) => (
          <li key={h.id}>
            <strong>{NOMES_FORMA[h.forma] ?? h.forma_nome}</strong> · {momentoPt(h.criado_em)}
            <small>
              {h.criado_por}
              {h.de && ` · ${dataPt(h.de)} a ${h.ate ? dataPt(h.ate) : 'hoje'}`}
              {h.nomes === 'anonimo' && ' · anónimo'}
            </small>
            {h.envios.map((e) => (
              <small key={e.referencia + e.nome}>
                {e.nome}: {e.estado}
              </small>
            ))}
          </li>
        ))}
      </ul>

      {janela === 'email' && (
        <EnviarEmail
          id={id}
          config={config}
          aoFechar={() => setJanela(null)}
          aoEnviar={() => {
            atualizar()
          }}
        />
      )}
      {janela === 'ligacao' && (
        <NovaLigacao
          id={id}
          config={config}
          aoFechar={() => setJanela(null)}
          aoCriar={() => {
            atualizar()
          }}
        />
      )}
    </section>
  )
}

function Ligacao({ id, l, aoMudar }: { id: string; l: LigacaoRelatorio; aoMudar: () => void }) {
  const [copiado, setCopiado] = useState(false)
  const mudar = useMutation({
    mutationFn: (ativa: boolean) => relatorioApi.alterarLigacao(id, l.id, { ativa }),
    onSuccess: aoMudar,
  })
  return (
    <li className={l.disponivel ? '' : 'relatorio-inativa'}>
      <strong>{l.disponivel ? 'Ativa' : l.ativa ? 'Contrato terminado' : 'Desligada'}</strong> · criada{' '}
      {momentoPt(l.criado_em)}
      <small>
        {l.acessos === 1 ? 'Aberta 1 vez' : `Aberta ${l.acessos} vezes`}
        {l.ultimo_acesso && ` (última: ${momentoPt(l.ultimo_acesso)})`}
        {l.disponivel && l.valida_ate && ` · funciona até ${dataPt(l.valida_ate)}`}
      </small>
      <div className="relatorio-acoes-linha">
        {l.disponivel && (
          <button
            className="botao-ligacao"
            onClick={async () => setCopiado(await copiar(l.url))}
            aria-label={`Copiar a ligação criada em ${momentoPt(l.criado_em)}`}
          >
            {copiado ? 'Copiada ✓' : 'Copiar ligação'}
          </button>
        )}
        <button className="botao-ligacao" disabled={mudar.isPending} onClick={() => mudar.mutate(!l.ativa)}>
          {l.ativa ? 'Desligar' : 'Voltar a ligar'}
        </button>
      </div>
      {mudar.error && <small className="erro">{mudar.error.message}</small>}
    </li>
  )
}

function NovaLigacao({
  id,
  config,
  aoFechar,
  aoCriar,
}: {
  id: string
  config: ConfigRelatorio
  aoFechar: () => void
  aoCriar: () => void
}) {
  const [copiado, setCopiado] = useState(false)
  const criar = useMutation({
    mutationFn: () => relatorioApi.criarLigacao(id, { ...config, ate: undefined }),
    onSuccess: aoCriar,
  })
  const feita = criar.data
  return (
    <Dialogo
      titulo="Ligação de consulta para os proprietários"
      aberto
      aoFechar={aoFechar}
      acoes={
        feita ? (
          <button className="botao-principal" onClick={aoFechar}>
            Fechar
          </button>
        ) : (
          <>
            <button className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button className="botao-principal" disabled={criar.isPending} onClick={() => criar.mutate()}>
              Criar ligação
            </button>
          </>
        )
      }
    >
      {!feita && (
        <>
          <p>
            Os proprietários abrem a ligação sem entrar no CRM e veem este relatório <strong>sempre atualizado</strong>,
            com as secções, os nomes e a mensagem escolhidos agora, desde {config.de ? dataPt(config.de) : 'o início'}{' '}
            até ao dia em que a abrem.
          </p>
          <p className="ajuda">
            Funciona enquanto o contrato estiver em vigor. Pode desligá-la a qualquer momento. Quem tiver a ligação vê o
            relatório: envie-a só aos proprietários.
          </p>
        </>
      )}
      {criar.error && <p className="erro">{criar.error.message}</p>}
      {feita && (
        <>
          <p>Ligação criada. Copie-a e envie-a aos proprietários (por exemplo, por WhatsApp).</p>
          <CampoTexto rotulo="Ligação" readOnly value={feita.url} onFocus={(e) => e.target.select()} />
          <button className="botao-secundario" onClick={async () => setCopiado(await copiar(feita.url))}>
            {copiado ? 'Copiada ✓' : 'Copiar ligação'}
          </button>
        </>
      )}
    </Dialogo>
  )
}

function EnviarEmail({
  id,
  config,
  aoFechar,
  aoEnviar,
}: {
  id: string
  config: ConfigRelatorio
  aoFechar: () => void
  aoEnviar: () => void
}) {
  const opcoes = useQuery({
    queryKey: ['angariacoes', id, 'relatorio-envio'],
    queryFn: () => relatorioApi.opcoesEnvio(id),
  })
  const o = opcoes.data
  const [destinatarios, setDestinatarios] = useState<number[] | null>(null)
  const [remetente, setRemetente] = useState('')
  const [assunto, setAssunto] = useState<string | null>(null)
  const [texto, setTexto] = useState<string | null>(null)
  const escolhidos = destinatarios ?? o?.destinatarios.map((d) => d.id) ?? []
  const rem = remetente || o?.remetentes[0]?.valor || ''
  const enviar = useMutation<Awaited<ReturnType<typeof relatorioApi.enviar>>, ErroApi>({
    mutationFn: () =>
      relatorioApi.enviar(id, {
        ...config,
        destinatarios: escolhidos,
        remetente: Number(rem),
        assunto: assunto ?? o?.assunto ?? '',
        texto: texto ?? o?.texto ?? '',
      }),
    onSuccess: aoEnviar,
  })
  const erros = enviar.error?.campos ?? {}
  const feito = enviar.data
  const pronto = o && o.pode_enviar && o.destinatarios.length > 0 && o.remetentes.length > 0

  return (
    <Dialogo
      titulo="Enviar o relatório por email"
      aberto
      aoFechar={aoFechar}
      acoes={
        feito ? (
          <button className="botao-principal" onClick={aoFechar}>
            Fechar
          </button>
        ) : (
          <>
            <button className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button
              className="botao-principal"
              disabled={!pronto || !escolhidos.length || enviar.isPending}
              onClick={() => enviar.mutate()}
            >
              {enviar.isPending ? 'A enviar…' : `Enviar a ${escolhidos.length} proprietário(s)`}
            </button>
          </>
        )
      }
    >
      {opcoes.isLoading && <p className="ajuda">A preparar…</p>}
      {opcoes.error && <p className="erro">{opcoes.error.message}</p>}
      {o && !o.pode_enviar && <p className="erro">Não tem permissão para enviar emails (módulo Comunicação).</p>}
      {o && o.pode_enviar && o.destinatarios.length === 0 && (
        <p className="erro">Nenhum proprietário deste contrato tem email. Acrescente-o na ficha da entidade.</p>
      )}
      {o && o.pode_enviar && o.remetentes.length === 0 && (
        <p className="erro">Não tem nenhum remetente de email autorizado. Peça ao Administrador.</p>
      )}
      {o && o.modo === 'simulacao' && (
        <p className="aviso">Modo de ensaio: o email fica registado mas não é enviado de verdade.</p>
      )}
      {o && pronto && !feito && (
        <>
          <CampoMultiplo
            rotulo="Para"
            opcoes={o.destinatarios.map((d) => ({ id: d.id, nome: `${d.nome} <${d.email}>` }))}
            valores={escolhidos}
            aoMudar={setDestinatarios}
            erro={erros.destinatarios}
          />
          <CampoSelecao
            rotulo="De"
            value={rem}
            onChange={(e) => setRemetente(e.target.value)}
            opcoes={o.remetentes}
            erro={erros.remetente}
          />
          <CampoTexto
            rotulo="Assunto"
            value={assunto ?? o.assunto}
            maxLength={200}
            onChange={(e) => setAssunto(e.target.value)}
            erro={erros.assunto}
          />
          <CampoAreaTexto
            rotulo="Texto do email"
            rows={9}
            value={texto ?? o.texto}
            onChange={(e) => setTexto(e.target.value)}
            erro={erros.texto}
            ajuda="{nome} = primeiro nome do proprietário; {mensagem} = a mensagem do relatório; {ligacao} = a ligação de consulta (obrigatória); {consultor} = o seu nome. O PDF simples segue em anexo."
          />
          {erros.seccoes && <p className="erro">{erros.seccoes}</p>}
          {enviar.error && !Object.keys(erros).length && <p className="erro">{enviar.error.message}</p>}
        </>
      )}
      {feito && (
        <>
          <p>Email enviado com o PDF em anexo e uma ligação de consulta nova.</p>
          <ul className="relatorio-lista">
            {feito.historico.envios.map((e) => (
              <li key={e.referencia + e.nome}>
                {e.nome}: <strong>{e.estado}</strong>
              </li>
            ))}
          </ul>
          {feito.erros.map((x) => (
            <p key={x} className="erro">
              {x}
            </p>
          ))}
          <p className="ajuda">O estado de entrega aparece no Histórico e no módulo Comunicação.</p>
        </>
      )}
    </Dialogo>
  )
}
