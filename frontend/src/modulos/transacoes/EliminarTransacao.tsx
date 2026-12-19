import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { CampoAreaTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { transacoesApi, type Transacao } from './api'

/**
 * D-89: eliminar uma transação (vai para a lixeira) sempre com motivo. Com comissão ativa não se elimina; as
 * alterações feitas ao imóvel e ao CMI ao concluir só se desfazem se ficarem marcadas.
 */
export function EliminarTransacao({ t, aoFechar }: { t: Transacao; aoFechar: () => void }) {
  const qc = useQueryClient()
  const navegar = useNavigate()
  const [motivo, setMotivo] = useState('')
  const [desmarcados, setDesmarcados] = useState<string[]>([])
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const antes = useQuery({
    queryKey: ['transacoes', t.id, 'antes-de-eliminar'],
    queryFn: () => transacoesApi.antesDeEliminar(t.id),
    staleTime: 0,
  })
  const efeitos = antes.data?.efeitos ?? []
  const comissao = antes.data?.comissao
  const eliminar = useMutation({
    mutationFn: () =>
      transacoesApi.eliminar(t.id, {
        motivo,
        efeitos: efeitos.map((e) => e.chave).filter((c) => !desmarcados.includes(c)),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['transacoes'] })
      qc.invalidateQueries({ queryKey: ['propostas'] })
      navegar('/transacoes', { replace: true })
    },
    onError: (e) => setErros(e instanceof ErroApi ? e.campos : { detail: ['Não foi possível eliminar.'] }),
  })
  return (
    <Dialogo
      titulo={`Eliminar a transação ${t.referencia}?`}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button
            className="botao-perigo"
            disabled={eliminar.isPending || !antes.isSuccess || !!comissao || !motivo.trim()}
            onClick={() => eliminar.mutate()}
          >
            Enviar para a lixeira
          </button>
        </>
      }
    >
      <div className="formulario-dialogo">
        {comissao ? (
          <p className="aviso">
            Esta transação tem a comissão {comissao}. Para eliminar a transação, elimine primeiro a comissão.
          </p>
        ) : (
          <p className="ajuda">
            Se o negócio não avançou, prefira mudar o estado para «Cancelada». A transação vai para a lixeira (o
            Administrador pode restaurá-la) e o motivo fica registado na auditoria.
          </p>
        )}
        <CampoAreaTexto
          rotulo="Motivo"
          required
          value={motivo}
          onChange={(e) => setMotivo(e.target.value)}
          erro={erros.motivo}
        />
        {efeitos.length > 0 && (
          <fieldset className="efeitos-propostos">
            <legend>Alterações feitas ao concluir (só se desfazem as marcadas)</legend>
            {efeitos.map((e) => (
              <label key={e.chave} className="efeito-opcao">
                <input
                  type="checkbox"
                  checked={!desmarcados.includes(e.chave)}
                  onChange={(ev) =>
                    setDesmarcados((a) => (ev.target.checked ? a.filter((c) => c !== e.chave) : [...a, e.chave]))
                  }
                />
                <span>{e.descricao}</span>
              </label>
            ))}
          </fieldset>
        )}
        {[...(erros.detail ?? []), ...(erros.efeitos ?? [])].map((x) => (
          <p key={x} className="erro" role="alert">
            {x}
          </p>
        ))}
      </div>
    </Dialogo>
  )
}
