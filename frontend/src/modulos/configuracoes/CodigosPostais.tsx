import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { codigosPostaisApi } from '../../componentes/codigosPostais'

/** Configurações → Códigos postais (D-82): carregar o ficheiro oficial dos CTT (todos_cp.zip). */
export function CodigosPostais() {
  const qc = useQueryClient()
  const [ficheiro, setFicheiro] = useState<File | null>(null)
  const estado = useQuery({ queryKey: ['codigos-postais', 'estado'], queryFn: codigosPostaisApi.estado })
  const importar = useMutation({
    mutationFn: (f: File) => codigosPostaisApi.importar(f),
    onSuccess: (d) => {
      qc.setQueryData(['codigos-postais', 'estado'], d)
      qc.invalidateQueries({ queryKey: ['codigos-postais'] })
      setFicheiro(null)
    },
  })
  const erro =
    importar.error instanceof ErroApi
      ? Object.values(importar.error.campos).flat().join(' ') || importar.error.message
      : importar.error
        ? 'Não foi possível importar o ficheiro.'
        : null
  const e = estado.data
  return (
    <section className="bloco configuracao-lista">
      <div className="bloco-conteudo">
        <h2 className="ficha-titulo">Códigos postais (CTT)</h2>
        <p>
          Com a lista dos CTT carregada, nos campos <strong>Código postal</strong> das moradas (Entidades, Imóveis e
          Agências) basta escrever o código, a rua ou a localidade e escolher: o CRM preenche a localidade, o distrito e
          o concelho (fica a faltar só a freguesia).
        </p>
        {e && (
          <p role="status">
            {e.total > 0 ? (
              <>
                <strong>{e.total.toLocaleString('pt-PT')}</strong> códigos postais carregados
                {e.importado_em && <> em {new Date(e.importado_em).toLocaleString('pt-PT')}</>}.
              </>
            ) : (
              'Ainda não há códigos postais carregados.'
            )}
          </p>
        )}
        {e?.pode_importar && (
          <>
            <h3>Carregar ou atualizar</h3>
            <ol>
              <li>
                No site dos CTT, entre na sua conta e abra a página de descarga dos códigos postais (área «Códigos
                Postais» → «Descarregar ficheiros»).
              </li>
              <li>
                Descarregue o ficheiro <strong>todos_cp.zip</strong> (não precisa de o abrir).
              </li>
              <li>Escolha-o aqui e carregue em «Importar». Demora cerca de meio minuto.</li>
            </ol>
            <div className="barra-lista">
              <input
                type="file"
                accept=".zip,.txt"
                aria-label="Ficheiro dos CTT"
                onChange={(ev) => setFicheiro(ev.target.files?.[0] ?? null)}
              />
              <button
                type="button"
                className="botao-principal"
                disabled={!ficheiro || importar.isPending}
                onClick={() => ficheiro && importar.mutate(ficheiro)}
              >
                {importar.isPending ? 'A importar…' : 'Importar'}
              </button>
            </div>
            <p className="ajuda">
              Importar de novo substitui a lista anterior. As moradas já gravadas não mudam. Se o ficheiro não for
              válido, a lista atual mantém-se.
            </p>
            {importar.isSuccess && <p role="status">Importação concluída.</p>}
            {erro && (
              <p className="erro" role="alert">
                {erro}
              </p>
            )}
          </>
        )}
      </div>
    </section>
  )
}
