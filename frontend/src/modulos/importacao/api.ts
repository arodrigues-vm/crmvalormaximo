import { descarregar, pedido } from '../../api/cliente'

export interface Campo {
  campo: string
  nome: string
  tipo: string
  obrigatorio?: boolean
}

export interface Progresso {
  total: number
  validadas: number
  executadas: number
  resumo: Record<string, number>
  estado: EstadoLote
  por_decidir: number
}

export type EstadoLote = 'carregado' | 'em_revisao' | 'a_executar' | 'concluido' | 'cancelado'

export interface Filtros {
  categoria?: { coluna: number; valores: string[] }
  periodo?: { coluna: number; de?: string; ate?: string }
}

export interface Lote {
  id: number
  referencia: string
  destino: string
  destino_nome: string
  nome_ficheiro: string
  folhas: string[]
  folha: string
  origem_descricao: string
  cabecalhos: string[]
  mapeamento: Record<string, string>
  fixos: Record<string, string>
  filtros: Filtros
  estado: EstadoLote
  estado_nome: string
  total_linhas: number
  resumo: Record<string, number>
  dados_limpos_em: string | null
  responsavel_nome: string
  criado_em: string
}

export interface LoteDetalhe extends Lote {
  amostra: string[][]
  campos: Campo[]
  progresso: Progresso
}

export interface Duplicado {
  id?: number
  referencia?: string
  nome?: string
  linha?: number
  motivos: string[]
}

export interface Linha {
  id: number
  numero: number
  dados: string[]
  chave_externa: string
  estado: string
  estado_nome: string
  erros: string[]
  avisos: string[]
  duplicados: Duplicado[]
  decisao: '' | 'criar' | 'ignorar' | 'ligar' | 'completar'
  existente_id: number | null
  registo_id: number | null
  registo_referencia: string
}

export interface ModeloMapeamento {
  id: number
  nome: string
  destino: string
  mapeamento: Record<string, string>
  fixos: Record<string, string>
}

const B = '/api/importacao/lotes/'

export const importacaoApi = {
  destinos: () => pedido<{ valor: string; nome: string; pode: boolean }[]>(`${B}destinos/`),
  listar: () => pedido<Lote[]>(B),
  obter: (id: string | number) => pedido<LoteDetalhe>(`${B}${id}/`),
  carregar: (destino: string, ficheiro: File, origem: string) => {
    const d = new FormData()
    d.append('destino', destino)
    d.append('ficheiro', ficheiro)
    d.append('origem_descricao', origem)
    return pedido<Lote>(B, { method: 'POST', body: d })
  },
  trocarFolha: (id: number, ficheiro: File, folha: string) => {
    const d = new FormData()
    d.append('ficheiro', ficheiro)
    d.append('folha', folha)
    return pedido<LoteDetalhe>(`${B}${id}/`, { method: 'PATCH', body: d })
  },
  configurar: (id: number, dados: Partial<Pick<Lote, 'mapeamento' | 'fixos' | 'filtros' | 'origem_descricao'>>) =>
    pedido<LoteDetalhe>(`${B}${id}/`, { method: 'PATCH', json: dados }),
  validar: (id: number) => pedido<Progresso>(`${B}${id}/validar/`, { method: 'POST' }),
  linhas: (id: number, estado: string, pagina: number) =>
    pedido<{ count: number; pagina: number; results: Linha[] }>(
      `${B}${id}/linhas/?${new URLSearchParams({ ...(estado ? { estado } : {}), pagina: String(pagina) })}`,
    ),
  decidir: (id: number, dados: { linha?: number; todas?: boolean; decisao: string; existente_id?: number | null }) =>
    pedido<unknown>(`${B}${id}/decidir/`, { json: dados }),
  executar: (id: number, confirmar = false) =>
    pedido<Progresso>(`${B}${id}/executar/`, { json: confirmar ? { confirmar: true } : {} }),
  cancelar: (id: number) => pedido<Lote>(`${B}${id}/cancelar/`, { method: 'POST' }),
  limpar: (id: number) => pedido<Lote>(`${B}${id}/limpar/`, { method: 'POST' }),
  relatorio: (id: number) => descarregar(`${B}${id}/relatorio/`),
  modelos: (destino: string) => pedido<ModeloMapeamento[]>(`/api/importacao/modelos/?destino=${destino}`),
  guardarModelo: (d: Omit<ModeloMapeamento, 'id'>) => pedido<ModeloMapeamento>('/api/importacao/modelos/', { json: d }),
}

/** Os ficheiros escolhidos nesta sessão (para trocar de folha sem os escolher outra vez). */
export const ficheirosDaSessao = new Map<number, File>()

export const NOMES_ESTADO_LINHA: Record<string, string> = {
  pendente: 'Por validar',
  valida: 'Válidas',
  invalida: 'Com erros',
  duplicado: 'Possíveis duplicados',
  excluida: 'Fora dos filtros',
  criada: 'Criadas',
  completada: 'Existentes completados',
  ligada: 'Ligadas a existentes',
  ignorada: 'Ignoradas',
  rejeitada: 'Rejeitadas',
}
