import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { descarregar, ErroApi } from '../../api/cliente'
import { CampoAreaTexto, CampoMultiplo, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'

const hoje = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Lisbon' })

/**
 * Relatório da angariação para os proprietários (D-70): o consultor escolhe o período, as secções e escreve uma
 * mensagem; o servidor junta os dados (sem contactos dos interessados) e devolve o PDF. Nada é gravado.
 */
export function RelatorioProprietario({
  id,
  inicio,
  seccoes,
  aberto,
  aoFechar,
}: {
  id: number
  inicio: string | null
  seccoes: { id: number; chave: string; nome: string }[]
  aberto: boolean
  aoFechar: () => void
}) {
  const [de, setDe] = useState(inicio ?? '')
  const [ate, setAte] = useState(hoje())
  const [escolhidas, setEscolhidas] = useState<number[]>(() => seccoes.map((s) => s.id))
  const [mensagem, setMensagem] = useState('')
  const gerar = useMutation({
    mutationFn: () =>
      descarregar(`/api/angariacoes/${id}/relatorio-proprietario/`, {
        json: {
          de: de || null,
          ate: ate || null,
          mensagem,
          seccoes: seccoes.filter((s) => escolhidas.includes(s.id)).map((s) => s.chave),
        },
      }),
    onSuccess: aoFechar,
  })
  const erros: Record<string, string[]> = gerar.error instanceof ErroApi ? gerar.error.campos : {}
  const erro = (k: string) => erros[k]
  return (
    <Dialogo
      titulo="Relatório para os proprietários"
      aberto={aberto}
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Fechar
          </button>
          <button
            className="botao-principal"
            disabled={gerar.isPending || escolhidas.length === 0}
            onClick={() => gerar.mutate()}
          >
            {gerar.isPending ? 'A preparar…' : 'Gerar PDF'}
          </button>
        </>
      }
    >
      <p className="ajuda">
        Junta o que foi feito pelo imóvel no período: ações de marketing, tarefas, contactos (da nossa agência e de
        parceiras), quem mantém interesse, visitas, opinião dos visitantes e propostas. Os interessados aparecem com o
        nome, nunca com telefone ou email. Reveja o PDF antes de o enviar.
      </p>
      <div className="grelha-campos">
        <CampoTexto rotulo="Desde" type="date" value={de} onChange={(e) => setDe(e.target.value)} erro={erro('de')} />
        <CampoTexto rotulo="Até" type="date" value={ate} onChange={(e) => setAte(e.target.value)} erro={erro('ate')} />
      </div>
      <CampoMultiplo
        rotulo="Secções do relatório"
        opcoes={seccoes}
        valores={escolhidas}
        aoMudar={setEscolhidas}
        erro={erro('seccoes')}
      />
      <CampoAreaTexto
        rotulo="Mensagem para os proprietários (opcional)"
        maxLength={3000}
        rows={5}
        value={mensagem}
        onChange={(e) => setMensagem(e.target.value)}
        ajuda="Aparece no início do relatório. Por exemplo, um resumo do mês e o próximo passo que sugere."
        erro={erro('mensagem')}
      />
      {gerar.error && !Object.keys(erros).length && <p className="erro">{gerar.error.message}</p>}
    </Dialogo>
  )
}
