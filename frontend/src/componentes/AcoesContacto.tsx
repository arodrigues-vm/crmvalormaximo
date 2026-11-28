import { useState } from 'react'

import { DialogoWhatsApp } from '../modulos/comunicacao/DialogoWhatsApp'

/** Ligações para contacto. Abrir a ligação NÃO significa que a mensagem foi enviada. */
export function AcoesTelefone({
  e164,
  entidade,
  telefone,
  tipos,
  podeRegistar = false,
}: {
  e164: string
  /** Com a entidade e o telefone, o WhatsApp abre com mensagens-modelo e pergunta se enviou (D-58). */
  entidade?: number
  telefone?: number
  tipos?: { id: number; nome: string }[]
  podeRegistar?: boolean
}) {
  const [aberto, setAberto] = useState(false)
  const digitos = e164.replace(/\D/g, '')
  return (
    <span className="acoes-contacto">
      <a href={`tel:${e164}`} className="acao-contacto" aria-label={`Ligar para ${e164}`}>
        Ligar
      </a>
      {entidade && telefone ? (
        <button
          type="button"
          className="acao-contacto"
          aria-label={`Abrir conversa WhatsApp com ${e164}`}
          onClick={() => setAberto(true)}
        >
          WhatsApp
        </button>
      ) : (
        <a
          href={`https://wa.me/${digitos}`}
          target="_blank"
          rel="noopener noreferrer"
          className="acao-contacto"
          aria-label={`Abrir conversa WhatsApp com ${e164}`}
        >
          WhatsApp
        </a>
      )}
      {aberto && entidade && telefone && (
        <DialogoWhatsApp
          entidade={entidade}
          telefone={telefone}
          tipos={tipos ?? []}
          podeRegistar={podeRegistar}
          aoFechar={() => setAberto(false)}
        />
      )}
    </span>
  )
}

export function AcaoEmail({ email }: { email: string }) {
  return (
    <span className="acoes-contacto">
      <a href={`mailto:${email}`} className="acao-contacto" aria-label={`Escrever para ${email}`}>
        Email
      </a>
    </span>
  )
}
