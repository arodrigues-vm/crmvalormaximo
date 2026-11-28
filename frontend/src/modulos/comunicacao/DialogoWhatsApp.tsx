import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi, pedido } from '../../api/cliente'
import { CampoAreaTexto, CampoSelecao } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'

/**
 * WhatsApp por ligação direta (D-08, D-58): escolher uma mensagem-modelo (já preenchida), abrir a conversa e, no fim,
 * perguntar se enviou. Só com «Sim» fica um contacto registado na ficha — abrir não é enviar.
 */
export function DialogoWhatsApp({
  entidade,
  telefone,
  tipos,
  podeRegistar,
  aoFechar,
}: {
  entidade: number
  telefone: number
  tipos: { id: number; nome: string }[]
  podeRegistar: boolean
  aoFechar: () => void
}) {
  const qc = useQueryClient()
  const [modelo, setModelo] = useState('')
  const [texto, setTexto] = useState('')
  const [aberta, setAberta] = useState(false)
  const omissao = tipos.find((t) => t.nome.toLowerCase() === 'whatsapp') ?? tipos[0]
  const [tipo, setTipo] = useState(omissao ? String(omissao.id) : '')
  const modelos = useQuery({
    queryKey: ['whatsapp', 'modelos', entidade],
    queryFn: () =>
      pedido<{ id: number; nome: string; texto: string }[]>(`/api/comunicacao/whatsapp/modelos/?entidade=${entidade}`),
  })
  const abrir = useMutation({
    mutationFn: () =>
      pedido<{ url: string }>('/api/comunicacao/whatsapp/', {
        json: { entidade, telefone, texto, modelo: modelo ? Number(modelo) : null },
      }),
    onMutate: () => {
      // Abre já a janela (no clique) para o navegador não a bloquear; o endereço chega a seguir.
      const janela = window.open('', '_blank')
      return { janela }
    },
    onSuccess: (r, _v, ctx) => {
      if (ctx?.janela) ctx.janela.location.href = r.url
      else window.location.assign(r.url)
      setAberta(true)
    },
    onError: (_e, _v, ctx) => ctx?.janela?.close(),
  })
  const registar = useMutation({
    mutationFn: () =>
      pedido(`/api/entidades/${entidade}/interacoes/`, {
        json: {
          tipo: Number(tipo),
          momento: new Date().toISOString(),
          resumo: texto.trim() ? `WhatsApp: ${texto.trim()}` : 'Mensagem enviada por WhatsApp.',
        },
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['interacoes'] })
      aoFechar()
    },
  })
  const erro = (abrir.error ?? registar.error) as ErroApi | null

  return (
    <Dialogo
      titulo={aberta ? 'Enviou a mensagem?' : 'Abrir conversa no WhatsApp'}
      aberto
      aoFechar={aoFechar}
      acoes={
        aberta ? (
          <>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Não enviei
            </button>
            {podeRegistar && (
              <button
                type="button"
                className="botao-principal"
                disabled={!tipo || registar.isPending}
                onClick={() => registar.mutate()}
              >
                Sim, registar o contacto
              </button>
            )}
          </>
        ) : (
          <>
            <button type="button" className="botao-secundario" onClick={aoFechar}>
              Cancelar
            </button>
            <button type="button" className="botao-principal" disabled={abrir.isPending} onClick={() => abrir.mutate()}>
              Abrir WhatsApp
            </button>
          </>
        )
      }
    >
      {!aberta ? (
        <>
          <CampoSelecao
            rotulo="Mensagem-modelo"
            vazio={modelos.data?.length ? 'Sem mensagem (escrever no WhatsApp)' : 'Não há mensagens-modelo'}
            value={modelo}
            onChange={(e) => {
              setModelo(e.target.value)
              setTexto(modelos.data?.find((m) => String(m.id) === e.target.value)?.texto ?? '')
            }}
            opcoes={(modelos.data ?? []).map((m) => ({ valor: m.id, nome: m.nome }))}
          />
          <CampoAreaTexto
            rotulo="Mensagem"
            rows={6}
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            ajuda="Pode alterar o texto. A mensagem só é enviada quando carregar em enviar no WhatsApp."
          />
        </>
      ) : (
        <>
          <p>Abrir o WhatsApp não quer dizer que a mensagem foi enviada.</p>
          {podeRegistar ? (
            <>
              <p>Se enviou, registe o contacto na ficha da entidade.</p>
              {tipos.length > 1 && (
                <CampoSelecao
                  rotulo="Tipo de contacto"
                  value={tipo}
                  onChange={(e) => setTipo(e.target.value)}
                  opcoes={tipos.map((t) => ({ valor: t.id, nome: t.nome }))}
                />
              )}
            </>
          ) : (
            <p className="ajuda">Não tem permissão para registar contactos nesta entidade.</p>
          )}
        </>
      )}
      {erro instanceof ErroApi && (
        <p className="erro" role="alert">
          {Object.values(erro.campos).flat().join(' ') || erro.message}
        </p>
      )}
    </Dialogo>
  )
}
