import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { useSessao } from '../../app/sessao'
import { Bloco } from '../../componentes/Bloco'
import { CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { rgpdApi } from './api'

const texto = (e: unknown) => (e instanceof ErroApi ? Object.values(e.campos).flat().join(' ') || e.message : null)

/** F5-05: direitos da pessoa (cópia dos dados) e anonimização controlada, na ficha da entidade. */
export function ProtecaoDadosEntidade({ id, referencia }: { id: number; referencia: string }) {
  const { pode } = useSessao()
  const qc = useQueryClient()
  const admin = pode('configuracoes', 'editar')
  const [aberto, setAberto] = useState(false)
  const [conf, setConf] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const estado = useQuery({
    queryKey: ['rgpd', 'anonimizacao', id],
    queryFn: () => rgpdApi.anonimizacao(id),
    enabled: admin && pode('entidades', 'eliminar'),
  })
  const anonimizar = useMutation({
    mutationFn: () => rgpdApi.anonimizar(id, conf),
    onSuccess: () => {
      setAberto(false)
      qc.invalidateQueries({ queryKey: ['entidades'] })
      qc.invalidateQueries({ queryKey: ['rgpd'] })
    },
  })
  if (!pode('entidades', 'exportar') && !admin) return null
  const a = estado.data
  return (
    <Bloco titulo="Direitos da pessoa (RGPD)" abertoInicial={false}>
      <p className="ajuda">
        Quando a pessoa pede uma cópia dos seus dados (direito de acesso ou portabilidade), descarregue o ficheiro e
        entregue-lho por um meio seguro. O pedido fica registado na auditoria.
      </p>
      {pode('entidades', 'exportar') && (
        <button
          type="button"
          className="botao-secundario"
          onClick={() => void rgpdApi.exportar(id).catch((e) => setErro(texto(e)))}
        >
          Descarregar os dados pessoais
        </button>
      )}
      {a && (
        <>
          <h3>Anonimizar</h3>
          {!a.ativa ? (
            <p className="ajuda">
              Desligada até os procedimentos de anonimização serem validados juridicamente (Configurações → Parâmetros).
            </p>
          ) : Object.keys(a.bloqueios).length ? (
            <p className="aviso">
              Não se pode anonimizar: há obrigação de conservar (
              {Object.entries(a.bloqueios)
                .map(([k, n]) => `${k}: ${n}`)
                .join(', ')}
              ).
            </p>
          ) : (
            <button type="button" className="botao-perigo" onClick={() => setAberto(true)}>
              Anonimizar esta entidade…
            </button>
          )}
        </>
      )}
      {erro && <p className="erro">{erro}</p>}
      <Dialogo
        titulo="Anonimizar a entidade"
        aberto={aberto}
        aoFechar={() => setAberto(false)}
        acoes={
          <>
            <button type="button" className="botao-secundario" onClick={() => setAberto(false)}>
              Cancelar
            </button>
            <button
              type="button"
              className="botao-perigo"
              disabled={conf.trim().toUpperCase() !== referencia || anonimizar.isPending}
              onClick={() => anonimizar.mutate()}
            >
              Anonimizar
            </button>
          </>
        }
      >
        <p>
          O nome, os contactos, a morada, o NIF, as relações e o histórico de alterações desta pessoa são apagados.{' '}
          <strong>Não se pode desfazer.</strong> Os registos ligados ficam, mas sem dados pessoais
          {a &&
            Object.keys(a.ligados).length > 0 &&
            ` (${Object.entries(a.ligados)
              .map(([k, n]) => `${k}: ${n}`)
              .join(', ')})`}
          .
        </p>
        <CampoTexto
          rotulo={`Escreva ${referencia} para confirmar`}
          value={conf}
          onChange={(e) => setConf(e.target.value)}
        />
        {texto(anonimizar.error) && <p className="erro">{texto(anonimizar.error)}</p>}
      </Dialogo>
    </Bloco>
  )
}
