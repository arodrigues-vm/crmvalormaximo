import { useMutation, useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { CampoSelecao, CampoTexto } from '../../componentes/campos'
import { momentoPt } from '../../componentes/formatar'
import { ficheirosDaSessao, importacaoApi, NOMES_ESTADO_LINHA } from './api'

/** F5-01: lista de lotes e carregamento de um ficheiro novo. */
export function Importacao() {
  const navegar = useNavigate()
  const lotes = useQuery({ queryKey: ['importacao', 'lotes'], queryFn: importacaoApi.listar })
  const destinos = useQuery({ queryKey: ['importacao', 'destinos'], queryFn: importacaoApi.destinos })
  const [destino, setDestino] = useState('')
  const [origem, setOrigem] = useState('')
  const [ficheiro, setFicheiro] = useState<File | null>(null)
  const carregar = useMutation({
    mutationFn: () => importacaoApi.carregar(destino, ficheiro!, origem),
    onSuccess: (l) => {
      ficheirosDaSessao.set(l.id, ficheiro!)
      navegar(`/importacao/${l.id}`)
    },
  })
  const erro =
    carregar.error instanceof ErroApi
      ? Object.values(carregar.error.campos).flat().join(' ') || carregar.error.message
      : null

  function enviar(e: FormEvent) {
    e.preventDefault()
    carregar.mutate()
  }

  return (
    <div className="pagina-lista importacao">
      <section className="quadro-painel">
        <h2>Importar dados</h2>
        <p className="ajuda">
          Escolha um ficheiro Excel (.xlsx) ou CSV (por exemplo, os contactos exportados do Outlook). Nada é gravado até
          confirmar: primeiro escolhe as colunas, vê a prévia e decide os possíveis duplicados. A importação nunca dá
          autorização de marketing.
        </p>
        <form className="grelha-campos" onSubmit={enviar}>
          <CampoSelecao
            rotulo="Importar para"
            required
            vazio="— escolha —"
            value={destino}
            onChange={(e) => setDestino(e.target.value)}
            opcoes={(destinos.data ?? []).filter((d) => d.pode).map((d) => ({ valor: d.valor, nome: d.nome }))}
          />
          <CampoTexto
            rotulo="Origem dos dados"
            value={origem}
            onChange={(e) => setOrigem(e.target.value)}
            placeholder="ex.: Excel de clientes 2019-2024"
          />
          <div className="campo">
            <label htmlFor="ficheiro-importacao">Ficheiro</label>
            <input
              id="ficheiro-importacao"
              type="file"
              accept=".xlsx,.csv,.txt"
              onChange={(e) => setFicheiro(e.target.files?.[0] ?? null)}
            />
          </div>
          <div className="campo">
            <button className="botao-principal" disabled={!destino || !ficheiro || carregar.isPending}>
              {carregar.isPending ? 'A ler o ficheiro…' : 'Carregar'}
            </button>
          </div>
        </form>
        {erro && (
          <p className="erro" role="alert">
            {erro}
          </p>
        )}
      </section>
      <section className="quadro-painel">
        <h2>Lotes</h2>
        <div className="tabela-rolar">
          <table className="tabela tabela-compacta">
            <thead>
              <tr>
                <th>Lote</th>
                <th>Destino</th>
                <th>Ficheiro / origem</th>
                <th>Linhas</th>
                <th>Estado</th>
                <th>Resultado</th>
                <th>Carregado</th>
              </tr>
            </thead>
            <tbody>
              {(lotes.data ?? []).map((l) => (
                <tr key={l.id}>
                  <td>
                    <Link to={`/importacao/${l.id}`}>{l.referencia}</Link>
                  </td>
                  <td>{l.destino_nome}</td>
                  <td>
                    {l.nome_ficheiro}
                    {l.origem_descricao && <small className="ajuda"> · {l.origem_descricao}</small>}
                  </td>
                  <td>{l.total_linhas}</td>
                  <td>{l.estado_nome}</td>
                  <td>
                    {Object.entries(l.resumo)
                      .map(([k, n]) => `${NOMES_ESTADO_LINHA[k] ?? k}: ${n}`)
                      .join(' · ')}
                  </td>
                  <td>
                    {momentoPt(l.criado_em)} · {l.responsavel_nome}
                  </td>
                </tr>
              ))}
              {lotes.data?.length === 0 && (
                <tr>
                  <td colSpan={7}>Ainda não há lotes.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
