import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { pedido } from '../../api/cliente'
import { CampoSelecao, CampoTexto } from '../../componentes/campos'
import { erroTexto, guioesApi, NAO_RECOMENDADO, opcoesAngariacao, sugestoesApi, type SugestaoGuiao } from './api'

type Opcao = { id: number; nome: string }

/** Tabela das sugestões de guião (D-60 d): por estado da oportunidade e último resultado. */
export function Sugestoes() {
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: ['angariacao', 'opcoes'], queryFn: opcoesAngariacao, staleTime: 60_000 })
  const { data = [] } = useQuery({ queryKey: ['angariacao', 'sugestoes'], queryFn: sugestoesApi.listar })
  const guioes = useQuery({ queryKey: ['angariacao', 'guioes', {}], queryFn: () => guioesApi.listar() })
  const listas = useQuery({
    queryKey: ['listas', 'sugestoes'],
    queryFn: async () => {
      const l = await pedido<{ chave: string; valores: (Opcao & { ativo: boolean })[] }[]>('/api/listas/')
      const de = (k: string) => (l.find((x) => x.chave === k)?.valores ?? []).filter((v) => v.ativo)
      return { estados: de('estados_oportunidade'), resultados: de('resultados_contacto') }
    },
  })
  const [nova, setNova] = useState<Partial<SugestaoGuiao>>({ estado: null, ultimo_resultado: null, ordem: 0 })
  const atualizar = () => qc.invalidateQueries({ queryKey: ['angariacao', 'sugestoes'] })
  const gravar = useMutation({
    mutationFn: (x: Partial<SugestaoGuiao>) => (x.id ? sugestoesApi.atualizar(x.id, x) : sugestoesApi.criar(x)),
    onSuccess: atualizar,
  })
  const editor = !!opcoes.data?.pode_editar
  const gs = (guioes.data ?? []).filter((g) => g.origem_categoria !== NAO_RECOMENDADO)
  const sel = (v: number | null) => (v === null ? '' : String(v))
  const num = (v: string) => (v ? Number(v) : null)
  return (
    <section className="quadro-painel">
      <h2>Sugestões de guião</h2>
      <p className="ajuda">
        No «Contactar», o CRM sugere o guião conforme o estado da oportunidade e o resultado do último contacto. O
        último resultado conta mais do que o estado. Vazio = qualquer. O consultor pode escolher sempre outro guião. Os
        guiões «não recomendados» nunca são sugeridos. As linhas «Com comprador» só contam quando se contacta a partir
        da lista «Proprietários que recusaram» de uma Procura, e aí contam primeiro.
      </p>
      <table className="tabela tabela-compacta">
        <thead>
          <tr>
            <th>Estado da oportunidade</th>
            <th>Último resultado</th>
            <th>Com comprador</th>
            <th>Guião sugerido</th>
            <th>Ativa</th>
          </tr>
        </thead>
        <tbody>
          {data.map((s) => (
            <tr key={s.id}>
              <td>{s.estado_nome ?? 'Qualquer'}</td>
              <td>{s.ultimo_resultado_nome ?? 'Qualquer'}</td>
              <td>{s.com_comprador ? 'Sim' : '—'}</td>
              <td>
                {editor ? (
                  <select
                    aria-label={`Guião da sugestão ${s.id}`}
                    value={s.guiao}
                    onChange={(e) => gravar.mutate({ id: s.id, guiao: Number(e.target.value) })}
                  >
                    {gs.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.titulo}
                      </option>
                    ))}
                  </select>
                ) : (
                  s.guiao_titulo
                )}
              </td>
              <td>
                <input
                  type="checkbox"
                  aria-label={`Ativa ${s.id}`}
                  disabled={!editor}
                  checked={s.ativo}
                  onChange={(e) => gravar.mutate({ id: s.id, ativo: e.target.checked })}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {editor && (
        <>
          <h3>Nova sugestão</h3>
          <div className="grelha-campos">
            <CampoSelecao
              rotulo="Estado da oportunidade"
              vazio="Qualquer"
              value={sel(nova.estado ?? null)}
              onChange={(e) => setNova({ ...nova, estado: num(e.target.value) })}
              opcoes={(listas.data?.estados ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
            />
            <CampoSelecao
              rotulo="Último resultado"
              vazio="Qualquer"
              value={sel(nova.ultimo_resultado ?? null)}
              onChange={(e) => setNova({ ...nova, ultimo_resultado: num(e.target.value) })}
              opcoes={(listas.data?.resultados ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
            />
            <CampoSelecao
              rotulo="Com comprador compatível"
              value={nova.com_comprador ? 'sim' : 'nao'}
              onChange={(e) => setNova({ ...nova, com_comprador: e.target.value === 'sim' })}
              opcoes={[
                { valor: 'nao', nome: 'Não (contacto normal)' },
                { valor: 'sim', nome: 'Sim (a partir de uma Procura)' },
              ]}
            />
            <CampoSelecao
              rotulo="Guião"
              vazio="— escolha —"
              value={nova.guiao ?? ''}
              onChange={(e) => setNova({ ...nova, guiao: Number(e.target.value) })}
              opcoes={gs.map((g) => ({ valor: g.id, nome: g.titulo }))}
            />
            <CampoTexto
              rotulo="Ordem"
              type="number"
              min={0}
              value={nova.ordem ?? 0}
              onChange={(e) => setNova({ ...nova, ordem: Number(e.target.value) })}
            />
          </div>
          <button
            className="botao-principal"
            disabled={!nova.guiao || gravar.isPending}
            onClick={() =>
              gravar.mutate(nova, { onSuccess: () => setNova({ estado: null, ultimo_resultado: null, ordem: 0 }) })
            }
          >
            Acrescentar
          </button>
        </>
      )}
      {erroTexto(gravar.error) && <p className="erro">{erroTexto(gravar.error)}</p>}
    </section>
  )
}
