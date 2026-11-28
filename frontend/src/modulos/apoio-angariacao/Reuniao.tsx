import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { CampoAreaTexto, CampoCaixa, CampoTexto } from '../../componentes/campos'
import { Dialogo } from '../../componentes/Dialogo'
import { checklistApi, opcoesAngariacao, type FaseChecklist, type ItemChecklist, erroTexto } from './api'
import { HistoricoConteudo } from './comum'

/** Checklist da reunião de angariação (fases e itens). Gravar uma reunião com a checklist vem na Fase C. */
export function Reuniao() {
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const editor = !!opcoes.data?.pode_editar
  const { data = [] } = useQuery({
    queryKey: ['angariacao', 'checklist', editor],
    queryFn: () => checklistApi.listar(editor ? { inativos: '1' } : {}),
  })
  const [feitos, setFeitos] = useState<Set<string>>(new Set())
  const [edicao, setEdicao] = useState<Partial<FaseChecklist> | null>(null)
  const total = data.filter((f) => f.ativo).reduce((n, f) => n + f.itens.filter((i) => i.ativo).length, 0)
  return (
    <>
      <p className="ajuda">
        Use a lista durante a preparação e a reunião ({feitos.size} de {total} feitos). As marcas deste ecrã não ficam
        guardadas: gravar a reunião na ficha da oportunidade chega numa fase seguinte.
      </p>
      <div className="botoes-linha">
        <button className="botao-secundario" onClick={() => setFeitos(new Set())}>
          Limpar marcas
        </button>
        {opcoes.data?.pode_criar && (
          <button
            className="botao-principal"
            onClick={() => setEdicao({ nome: '', descricao: '', itens: [], ativo: true, ordem: data.length + 1 })}
          >
            Nova fase
          </button>
        )}
      </div>
      {data.map((f) => (
        <section key={f.id} className="quadro-painel">
          <h2>
            {f.nome} {!f.ativo && <span className="etiqueta etiqueta-neutra">Desativada</span>}
            {f.acoes.editar && (
              <button className="ligacao-botao" onClick={() => setEdicao(f)}>
                Editar
              </button>
            )}
          </h2>
          {f.descricao && <p className="ajuda">{f.descricao}</p>}
          <ul className="checklist">
            {f.itens
              .filter((i) => i.ativo || editor)
              .map((i, n) => {
                const k = `${f.id}-${n}`
                return (
                  <li key={k} className={i.ativo ? '' : 'inativo'}>
                    <label>
                      <input
                        type="checkbox"
                        checked={feitos.has(k)}
                        onChange={(e) => {
                          const s = new Set(feitos)
                          if (e.target.checked) s.add(k)
                          else s.delete(k)
                          setFeitos(s)
                        }}
                      />
                      <span>
                        <strong>{i.texto}</strong>
                        {i.detalhe && <small className="ajuda"> {i.detalhe}</small>}
                      </span>
                    </label>
                  </li>
                )
              })}
          </ul>
        </section>
      ))}
      {edicao && <DialogoFase inicial={edicao} aoFechar={() => setEdicao(null)} />}
    </>
  )
}

function DialogoFase({ inicial, aoFechar }: { inicial: Partial<FaseChecklist>; aoFechar: () => void }) {
  const qc = useQueryClient()
  const [f, setF] = useState(inicial)
  const itens = f.itens ?? []
  const mudarItem = (i: number, x: Partial<ItemChecklist>) =>
    setF({ ...f, itens: itens.map((it, j) => (j === i ? { ...it, ...x } : it)) })
  const mover = (i: number, j: number) => {
    if (j < 0 || j >= itens.length) return
    const n = [...itens]
    ;[n[i], n[j]] = [n[j], n[i]]
    setF({ ...f, itens: n })
  }
  const gravar = useMutation({
    mutationFn: () => {
      const corpo = { nome: f.nome, descricao: f.descricao, itens, ativo: f.ativo, ordem: f.ordem }
      return f.id ? checklistApi.atualizar(f.id, { ...corpo, versao: f.versao! }) : checklistApi.criar(corpo)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['angariacao', 'checklist'] })
      aoFechar()
    },
  })
  return (
    <Dialogo
      titulo={f.id ? 'Editar fase da reunião' : 'Nova fase da reunião'}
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
      <CampoTexto rotulo="Nome da fase" value={f.nome ?? ''} onChange={(e) => setF({ ...f, nome: e.target.value })} />
      <CampoAreaTexto
        rotulo="Descrição"
        value={f.descricao ?? ''}
        onChange={(e) => setF({ ...f, descricao: e.target.value })}
      />
      <div className="grelha-campos">
        <CampoCaixa
          rotulo="Ativa"
          checked={f.ativo ?? true}
          onChange={(e) => setF({ ...f, ativo: e.target.checked })}
        />
        <CampoTexto
          rotulo="Ordem"
          type="number"
          min={0}
          value={f.ordem ?? 0}
          onChange={(e) => setF({ ...f, ordem: Number(e.target.value) })}
        />
      </div>
      <fieldset className="editor-lista">
        <legend>Itens</legend>
        <ol>
          {itens.map((it, i) => (
            <li key={i} className="item-editar">
              <input
                aria-label={`Item ${i + 1}`}
                value={it.texto}
                onChange={(e) => mudarItem(i, { texto: e.target.value })}
              />
              <textarea
                aria-label={`Detalhe do item ${i + 1}`}
                rows={2}
                value={it.detalhe}
                onChange={(e) => mudarItem(i, { detalhe: e.target.value })}
              />
              <label className="caixa">
                <input type="checkbox" checked={it.ativo} onChange={(e) => mudarItem(i, { ativo: e.target.checked })} />
                Ativo
              </label>
              <span className="botoes-ordem">
                <button type="button" aria-label={`Subir item ${i + 1}`} onClick={() => mover(i, i - 1)}>
                  ↑
                </button>
                <button type="button" aria-label={`Descer item ${i + 1}`} onClick={() => mover(i, i + 1)}>
                  ↓
                </button>
              </span>
            </li>
          ))}
        </ol>
        <button
          type="button"
          className="botao-secundario"
          onClick={() => setF({ ...f, itens: [...itens, { texto: '', detalhe: '', fonte: '', ativo: true }] })}
        >
          + Acrescentar item
        </button>
      </fieldset>
      {erroTexto(gravar.error) && <p className="erro">{erroTexto(gravar.error)}</p>}
      {f.id && (
        <HistoricoConteudo
          api={checklistApi}
          obj={f as FaseChecklist}
          chave="checklist"
          mostrar={(v) => (
            <ul>
              {v.itens.map((i, n) => (
                <li key={n}>{i.texto}</li>
              ))}
            </ul>
          )}
        />
      )}
    </Dialogo>
  )
}
