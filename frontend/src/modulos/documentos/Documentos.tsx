import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { momentoPt } from '../../componentes/formatar'
import { Paginacao } from '../../componentes/Paginacao'
import { CAMINHOS } from '../../componentes/personalizados'
import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { documentosApi, type Documento, type OpcoesDocumentos } from './api'

/**
 * Documentos (D-26, D-63): lista central das ligações (OneDrive…) guardadas nas fichas. Cada pessoa vê só as das
 * fichas a que tem acesso. As ligações novas acrescentam-se na própria ficha; aqui podem ser corrigidas ou removidas.
 */
export function Documentos() {
  const { params, mudar, termo, setTermo, pagina, consulta } = useListaFiltrada()
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: ['documentos', 'opcoes'], queryFn: documentosApi.opcoes, staleTime: 60_000 })
  const lista = useQuery({
    queryKey: ['documentos', 'lista', consulta],
    queryFn: () => documentosApi.listar(consulta),
    placeholderData: keepPreviousData,
  })
  const [aEditar, setAEditar] = useState<Documento | null>(null)
  const [aRemover, setARemover] = useState<Documento | null>(null)
  const remover = useMutation({
    mutationFn: (id: number) => documentosApi.remover(id),
    onSuccess: () => {
      setARemover(null)
      qc.invalidateQueries({ queryKey: ['documentos'] })
      qc.invalidateQueries({ queryKey: ['ligacoes'] })
    },
  })
  const filtro = (chave: string, rotulo: string, todos: string, valores?: { id: number | string; nome: string }[]) => (
    <select
      aria-label={rotulo}
      value={params.get(chave) ?? ''}
      onChange={(e) => mudar({ [chave]: e.target.value, page: '' })}
    >
      <option value="">{todos}</option>
      {valores?.map((x) => (
        <option key={x.id} value={x.id}>
          {x.nome}
        </option>
      ))}
    </select>
  )
  return (
    <div className="pagina-lista">
      <p className="ajuda">
        Todas as ligações para pastas e ficheiros externos (OneDrive…) guardadas nas fichas a que tem acesso. Para
        acrescentar uma ligação, abra a ficha e use o bloco «Ligações externas».
      </p>
      <div className="barra-lista">
        <input
          type="search"
          className="pesquisa"
          aria-label="Pesquisar documentos"
          placeholder="Pesquisar no título ou no endereço"
          value={termo}
          onChange={(e) => setTermo(e.target.value)}
        />
        {filtro('ecra', 'Ficha de origem', 'Todas as fichas', opcoes.data?.ecras)}
        {filtro('tipo', 'Tipo', 'Todos os tipos', opcoes.data?.tipos)}
        {filtro('tipo_documento', 'Documento do negócio', 'Todos os documentos', opcoes.data?.tipos_documento)}
        <input
          type="date"
          aria-label="Desde"
          title="Desde"
          value={params.get('desde') ?? ''}
          onChange={(e) => mudar({ desde: e.target.value, page: '' })}
        />
        <input
          type="date"
          aria-label="Até"
          title="Até"
          value={params.get('ate') ?? ''}
          onChange={(e) => mudar({ ate: e.target.value, page: '' })}
        />
      </div>
      {lista.error instanceof ErroApi && <p className="erro">{lista.error.message}</p>}
      {lista.data?.count === 0 && <p className="vazio-lista">Nenhum documento encontrado.</p>}
      {lista.data && lista.data.count > 0 && (
        <table className="tabela">
          <thead>
            <tr>
              <th>Título</th>
              <th>Tipo</th>
              <th>Ficha</th>
              <th>Acrescentado</th>
              <th aria-label="Ações" />
            </tr>
          </thead>
          <tbody>
            {lista.data.results.map((d) => (
              <tr key={d.id}>
                <td data-rotulo="Título" className="celula-principal">
                  <a href={d.url} target="_blank" rel="noopener noreferrer">
                    {d.titulo} ↗
                  </a>
                </td>
                <td data-rotulo="Tipo">
                  {d.tipo_nome}
                  {d.tipo_documento_nome && <span className="ajuda"> · {d.tipo_documento_nome}</span>}
                </td>
                <td data-rotulo="Ficha">
                  <span className="ajuda">{d.ecra_nome}: </span>
                  {CAMINHOS[d.ecra] ? (
                    <Link to={`${CAMINHOS[d.ecra]}/${d.registo_id}`}>{d.registo_titulo}</Link>
                  ) : (
                    d.registo_titulo
                  )}
                </td>
                <td data-rotulo="Acrescentado">
                  {momentoPt(d.criado_em)}
                  {d.criado_por_nome && <span className="ajuda"> · {d.criado_por_nome}</span>}
                </td>
                <td data-rotulo="Ações">
                  {d.pode_editar && (
                    <>
                      <button
                        type="button"
                        className="ligacao-botao"
                        aria-label={`Corrigir ${d.titulo}`}
                        onClick={() => setAEditar(d)}
                      >
                        Corrigir
                      </button>
                      <button
                        type="button"
                        className="botao-icone"
                        aria-label={`Remover ${d.titulo}`}
                        onClick={() => setARemover(d)}
                      >
                        ✕
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {lista.data && (
        <Paginacao
          pagina={pagina}
          total={lista.data.count}
          porPagina={25}
          aoMudar={(p) => mudar({ page: p > 1 ? String(p) : '' })}
        />
      )}
      {aEditar && opcoes.data && (
        <EditarDocumento d={aEditar} opcoes={opcoes.data} aoFechar={() => setAEditar(null)} key={aEditar.id} />
      )}
      <Dialogo
        titulo="Remover ligação"
        aberto={!!aRemover}
        aoFechar={() => setARemover(null)}
        acoes={
          <>
            <button className="botao-secundario" onClick={() => setARemover(null)}>
              Cancelar
            </button>
            <button className="botao-perigo" onClick={() => aRemover && remover.mutate(aRemover.id)}>
              Remover
            </button>
          </>
        }
      >
        <p>
          Remover a ligação «{aRemover?.titulo}» da ficha {aRemover?.registo_titulo}? A pasta ou o ficheiro no OneDrive
          não são apagados.
        </p>
      </Dialogo>
    </div>
  )
}

function EditarDocumento({ d, opcoes, aoFechar }: { d: Documento; opcoes: OpcoesDocumentos; aoFechar: () => void }) {
  const qc = useQueryClient()
  const [v, setV] = useState({
    tipo: String(d.tipo),
    tipo_documento: d.tipo_documento ? String(d.tipo_documento) : '',
    titulo: d.titulo,
    url: d.url,
  })
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const gravar = useMutation({
    mutationFn: () =>
      documentosApi.atualizar(d.id, {
        tipo: Number(v.tipo),
        tipo_documento: v.tipo_documento ? Number(v.tipo_documento) : null,
        titulo: v.titulo,
        url: v.url.trim(),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['documentos'] })
      qc.invalidateQueries({ queryKey: ['ligacoes'] })
      aoFechar()
    },
    onError: (e) => setErros(e instanceof ErroApi ? e.campos : { url: ['Não foi possível gravar.'] }),
  })
  function submeter(e: FormEvent) {
    e.preventDefault()
    gravar.mutate()
  }
  const mudar = (k: keyof typeof v) => (e: { target: { value: string } }) =>
    setV((a) => ({ ...a, [k]: e.target.value }))
  return (
    <Dialogo
      titulo="Corrigir ligação"
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" form="editar-documento" type="submit" disabled={gravar.isPending}>
            Guardar
          </button>
        </>
      }
    >
      <form id="editar-documento" className="grelha-campos" onSubmit={submeter}>
        <CampoSelecao
          rotulo="Tipo"
          value={v.tipo}
          onChange={mudar('tipo')}
          opcoes={opcoes.tipos.map((t) => ({ valor: t.id, nome: t.nome }))}
          erro={erros.tipo}
        />
        <CampoSelecao
          rotulo="Documento do negócio"
          vazio="— (nenhum em particular)"
          value={v.tipo_documento}
          onChange={mudar('tipo_documento')}
          opcoes={opcoes.tipos_documento.map((t) => ({ valor: t.id, nome: t.nome }))}
          erro={erros.tipo_documento}
        />
        <CampoTexto rotulo="Título" value={v.titulo} onChange={mudar('titulo')} erro={erros.titulo} largo />
        <CampoTexto rotulo="Endereço (link)" type="url" value={v.url} onChange={mudar('url')} erro={erros.url} largo />
      </form>
    </Dialogo>
  )
}
