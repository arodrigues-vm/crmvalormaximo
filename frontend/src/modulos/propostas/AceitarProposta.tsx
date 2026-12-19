import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { dataPt, hojeIso } from '../../componentes/formatar'
import { propostasApi, type Proposta } from './api'

/** D-89: botão «Aceitar» — passa a proposta ao estado «Aceite» com a data de aceitação (por omissão, hoje). */
export function AceitarProposta({
  proposta,
  estadoAceite,
  aoFechar,
}: {
  proposta: Proposta
  estadoAceite: number
  aoFechar: () => void
}) {
  const qc = useQueryClient()
  const hoje = hojeIso()
  const [data, setData] = useState(hoje)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const validade = proposta.rondas.at(-1)?.validade
  const aceitar = useMutation({
    mutationFn: () =>
      propostasApi.atualizar(proposta.id, {
        estado: estadoAceite,
        data_aceitacao: data || null,
        versao: proposta.versao,
      }),
    onSuccess: (p) => {
      qc.setQueryData(['propostas', String(proposta.id)], p)
      qc.invalidateQueries({ queryKey: ['propostas', 'lista'] })
      aoFechar()
    },
    onError: (e) => setErros(e instanceof ErroApi ? e.campos : { detail: ['Não foi possível aceitar a proposta.'] }),
  })
  return (
    <Dialogo
      titulo={`Aceitar a proposta ${proposta.referencia}?`}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" disabled={aceitar.isPending} onClick={() => aceitar.mutate()}>
            Aceitar
          </button>
        </>
      }
    >
      <div className="formulario-dialogo">
        <p className="ajuda">
          A proposta passa a «Aceite» com o valor e as condições da última proposta/contraproposta. Depois disso já não
          se acrescentam propostas nem contrapropostas.
        </p>
        <CampoTexto
          rotulo="Data de aceitação"
          type="date"
          max={hoje}
          value={data}
          onChange={(e) => setData(e.target.value)}
          ajuda="O CPCV e a escritura não podem ser anteriores a esta data."
          erro={erros.data_aceitacao}
        />
        {validade && validade < (data || hoje) && (
          <p className="aviso-duplicados" role="alert">
            Atenção: a validade da última proposta/contraproposta terminou a {dataPt(validade)}. Pode aceitar na mesma,
            se o proprietário e o comprador o confirmaram.
          </p>
        )}
        {[...(erros.detail ?? []), ...(erros.estado ?? []), ...(erros.versao ?? [])].map((x) => (
          <p key={x} className="erro">
            {x}
          </p>
        ))}
      </div>
    </Dialogo>
  )
}
