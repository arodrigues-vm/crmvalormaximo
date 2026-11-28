import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { CampoAreaTexto, CampoCaixa, CampoMultiplo, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { opcoesAngariacao, principiosApi, type Principio, erroTexto } from './api'
import { HistoricoConteudo } from './comum'

/** Método: princípios de comunicação (PNL), de prospeção e serviço, e o que não aplicar. */
export function Metodo() {
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const editor = !!opcoes.data?.pode_editar
  const { data = [] } = useQuery({
    queryKey: ['angariacao', 'principios', editor],
    queryFn: () => principiosApi.listar(editor ? { inativos: '1' } : {}),
  })
  const [edicao, setEdicao] = useState<Partial<Principio> | null>(null)
  return (
    <>
      {opcoes.data?.pode_criar && (
        <div className="botoes-linha">
          <button
            className="botao-principal"
            onClick={() => setEdicao({ titulo: '', texto: '', fontes: [], ativo: true, ordem: 0 })}
          >
            Novo princípio
          </button>
        </div>
      )}
      {(opcoes.data?.grupos ?? []).map((g) => {
        const lista = data.filter((p) => p.grupo === g.id)
        if (!lista.length) return null
        return (
          <section key={g.id} className="quadro-painel">
            <h2>{g.nome}</h2>
            <ul className="lista-cartoes">
              {lista.map((p) => (
                <li key={p.id} className={g.categoria === 'nao_aplicar' ? 'cartao-perigo' : ''}>
                  <strong>{p.titulo}</strong> {!p.ativo && <span className="etiqueta etiqueta-neutra">Desativado</span>}
                  <span>{p.texto}</span>
                  {p.fontes_nomes.length > 0 && <small className="ajuda">Fontes: {p.fontes_nomes.join(', ')}</small>}
                  {p.acoes.editar && (
                    <button className="ligacao-botao" onClick={() => setEdicao(p)}>
                      Editar
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </section>
        )
      })}
      {edicao && <DialogoPrincipio inicial={edicao} aoFechar={() => setEdicao(null)} />}
    </>
  )
}

function DialogoPrincipio({ inicial, aoFechar }: { inicial: Partial<Principio>; aoFechar: () => void }) {
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const [p, setP] = useState(inicial)
  const gravar = useMutation({
    mutationFn: () => {
      const corpo = {
        grupo: p.grupo,
        titulo: p.titulo,
        texto: p.texto,
        fontes: p.fontes,
        ativo: p.ativo,
        ordem: p.ordem,
      }
      return p.id ? principiosApi.atualizar(p.id, { ...corpo, versao: p.versao! }) : principiosApi.criar(corpo)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['angariacao', 'principios'] })
      aoFechar()
    },
  })
  return (
    <Dialogo
      titulo={p.id ? 'Editar princípio' : 'Novo princípio'}
      aberto
      aoFechar={aoFechar}
      acoes={
        <>
          <button className="botao-secundario" onClick={aoFechar}>
            Cancelar
          </button>
          <button className="botao-principal" disabled={gravar.isPending} onClick={() => gravar.mutate()}>
            Guardar
          </button>
        </>
      }
    >
      <CampoSelecao
        rotulo="Grupo"
        vazio="— escolha —"
        value={p.grupo ?? ''}
        onChange={(e) => setP({ ...p, grupo: Number(e.target.value) })}
        opcoes={(opcoes.data?.grupos ?? []).map((g) => ({ valor: g.id, nome: g.nome }))}
      />
      <CampoTexto rotulo="Título" value={p.titulo ?? ''} onChange={(e) => setP({ ...p, titulo: e.target.value })} />
      <CampoAreaTexto
        rotulo="Texto"
        rows={5}
        value={p.texto ?? ''}
        onChange={(e) => setP({ ...p, texto: e.target.value })}
      />
      <CampoMultiplo
        rotulo="Fontes (gravações)"
        opcoes={opcoes.data?.fontes ?? []}
        valores={p.fontes ?? []}
        aoMudar={(x) => setP({ ...p, fontes: x })}
      />
      <div className="grelha-campos">
        <CampoCaixa
          rotulo="Ativo"
          checked={p.ativo ?? true}
          onChange={(e) => setP({ ...p, ativo: e.target.checked })}
        />
        <CampoTexto
          rotulo="Ordem"
          type="number"
          min={0}
          value={p.ordem ?? 0}
          onChange={(e) => setP({ ...p, ordem: Number(e.target.value) })}
        />
      </div>
      {erroTexto(gravar.error) && <p className="erro">{erroTexto(gravar.error)}</p>}
      {p.id && (
        <HistoricoConteudo
          api={principiosApi}
          obj={p as Principio}
          chave="principios"
          mostrar={(v) => <p>{v.texto}</p>}
        />
      )}
    </Dialogo>
  )
}
