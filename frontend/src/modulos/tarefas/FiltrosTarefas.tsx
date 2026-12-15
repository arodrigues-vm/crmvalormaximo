import type { OpcoesTarefa } from './api'

/** Parâmetros do endereço que estes filtros usam (para «Limpar filtros»). */
export const CHAVES_FILTROS = ['estado', 'prioridade', 'categoria', 'responsavel', 'prazo_desde', 'prazo_ate'] as const

/**
 * Filtros da lista de Tarefas: estado, prioridade, categoria, responsável e intervalo do prazo. As opções vêm das
 * listas configuráveis (D-34); o servidor aplica os filtros e só mostra o que o utilizador pode ver.
 */
export function FiltrosTarefas({
  opcoes,
  params,
  mudar,
  semEstado = false,
}: {
  opcoes?: OpcoesTarefa
  params: URLSearchParams
  mudar: (novos: Record<string, string>) => void
  /** No Quadro, as colunas já são os estados. */
  semEstado?: boolean
}) {
  const muda = (k: string, v: string) => mudar({ [k]: v, page: '' })
  const lista = (k: string, rotulo: string, todos: string, itens: { id: number; nome: string }[] = []) => (
    <select key={k} aria-label={rotulo} value={params.get(k) ?? ''} onChange={(e) => muda(k, e.target.value)}>
      <option value="">{todos}</option>
      {itens.map((x) => (
        <option key={x.id} value={x.id}>
          {x.nome}
        </option>
      ))}
    </select>
  )
  const ativos = CHAVES_FILTROS.some((k) => params.get(k))
  return (
    <>
      {!semEstado && lista('estado', 'Estado', 'Todos os estados', opcoes?.estados)}
      {lista('prioridade', 'Prioridade', 'Todas as prioridades', opcoes?.prioridades)}
      {lista('categoria', 'Categoria', 'Todas as categorias', opcoes?.categorias)}
      {(opcoes?.responsaveis?.length ?? 0) > 1 &&
        lista('responsavel', 'Responsável', 'Todos os responsáveis', opcoes?.responsaveis)}
      {(
        [
          ['prazo_desde', 'Prazo desde'],
          ['prazo_ate', 'até'],
        ] as const
      ).map(([k, rotulo]) => (
        <label key={k} className="campo-compacto">
          <span>{rotulo}</span>
          <input type="date" value={params.get(k) ?? ''} onChange={(e) => muda(k, e.target.value)} />
        </label>
      ))}
      {ativos && (
        <button
          type="button"
          className="botao-secundario"
          onClick={() => mudar({ ...Object.fromEntries(CHAVES_FILTROS.map((k) => [k, ''])), page: '' })}
        >
          Limpar filtros
        </button>
      )}
    </>
  )
}
