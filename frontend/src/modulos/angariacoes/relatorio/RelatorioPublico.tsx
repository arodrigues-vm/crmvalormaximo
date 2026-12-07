import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'

import { ErroApi } from '../../../api/cliente'
import { relatorioApi } from '../api'
import { Folha } from './RelatorioAngariacao'

/*
 * Página pública do relatório (D-72): o proprietário abre a ligação sem entrar no CRM e vê o relatório com os dados
 * do dia. Só de leitura; pode imprimir ou guardar em PDF.
 */
export function RelatorioPublico() {
  const { codigo = '' } = useParams()
  const dados = useQuery({
    queryKey: ['relatorio-publico', codigo],
    queryFn: () => relatorioApi.publico(codigo),
    retry: false,
  })
  const d = dados.data
  return (
    <main className="relatorio-publico">
      {dados.isLoading && <p className="ajuda">A abrir o relatório…</p>}
      {dados.isError && (
        <div className="relatorio-indisponivel">
          <img src="/marca/logotipo-320.webp" alt="Valor Máximo — Soluções Imobiliárias" width={160} height={125} />
          <p>
            {dados.error instanceof ErroApi && dados.error.estado === 404
              ? 'Esta ligação já não está disponível. Peça uma nova ao seu consultor.'
              : 'Não foi possível abrir o relatório. Tente mais tarde.'}
          </p>
        </div>
      )}
      {d && (
        <>
          <div className="relatorio-publico-barra">
            <button className="botao-principal" onClick={() => window.print()}>
              Imprimir ou guardar em PDF
            </button>
          </div>
          <Folha
            d={d}
            seccoes={d.seccoes ?? []}
            mensagem={d.mensagem ?? ''}
            fotografia={`/api/publico/relatorio/${encodeURIComponent(codigo)}/fotografia/`}
            publico
          />
        </>
      )}
    </main>
  )
}
