import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { Dialogo } from '../../componentes/Dialogo'
import { transacoesApi } from './api'

/**
 * D-88: quando a proposta de origem foi corrigida depois de gerar a transação, mostra as diferenças e aplica à
 * transação só as que ficarem marcadas. Nada muda sem «Atualizar a transação».
 */
export function AtualizarDaProposta({
  transacao,
  referencia,
  aberto,
  aoFechar,
}: {
  transacao: number
  referencia: string
  aberto: boolean
  aoFechar: () => void
}) {
  const qc = useQueryClient()
  const difs = useQuery({
    queryKey: ['transacoes', transacao, 'diferencas-proposta'],
    queryFn: () => transacoesApi.diferencasProposta(transacao),
    enabled: aberto,
    staleTime: 0,
  })
  const [desmarcados, setDesmarcados] = useState<string[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const lista = difs.data ?? []
  const semDiferencas = aberto && difs.isSuccess && lista.length === 0
  useEffect(() => {
    if (semDiferencas) aoFechar()
  }, [semDiferencas, aoFechar])
  const atualizar = useMutation({
    mutationFn: () =>
      transacoesApi.atualizarDaProposta(
        transacao,
        lista.map((d) => d.chave).filter((c) => !desmarcados.includes(c)),
      ),
    onSuccess: (t) => {
      qc.setQueryData(['transacoes', String(transacao)], t)
      qc.invalidateQueries({ queryKey: ['transacoes'] })
      aoFechar()
    },
    onError: (e) => {
      const campos = e instanceof ErroApi ? Object.values(e.campos).flat() : []
      setErro(campos.length ? campos.join(' ') : 'Não foi possível atualizar a transação.')
    },
  })
  if (!aberto || lista.length === 0) return null
  const escolhidos = lista.filter((d) => !desmarcados.includes(d.chave))
  return (
    <Dialogo
      titulo={`Atualizar a transação ${referencia}?`}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Agora não
          </button>
          <button
            className="botao-principal"
            disabled={atualizar.isPending || escolhidos.length === 0}
            onClick={() => atualizar.mutate()}
          >
            Atualizar a transação
          </button>
        </>
      }
    >
      <div className="formulario-dialogo">
        <p className="ajuda">
          A proposta tem dados diferentes da transação. Só se alteram na transação os que ficarem marcados; os valores
          anteriores ficam no histórico.
        </p>
        <fieldset className="efeitos-propostos">
          <legend>Dados da proposta a copiar para a transação</legend>
          {lista.map((d) => (
            <label key={d.chave} className="efeito-opcao">
              <input
                type="checkbox"
                checked={!desmarcados.includes(d.chave)}
                onChange={(ev) =>
                  setDesmarcados((a) => (ev.target.checked ? a.filter((c) => c !== d.chave) : [...a, d.chave]))
                }
              />
              <span>
                <strong>{d.nome}:</strong> {d.transacao} → {d.proposta}
              </span>
            </label>
          ))}
        </fieldset>
        {erro && <p className="erro">{erro}</p>}
      </div>
    </Dialogo>
  )
}
