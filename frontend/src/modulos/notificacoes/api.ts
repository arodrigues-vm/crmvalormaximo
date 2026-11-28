import { pedido } from '../../api/cliente'

export interface Entrega {
  canal: 'email' | 'push'
  estado: string
  estado_nome: string
  erro: string
  emitida_em: string | null
  entregue_em: string | null
}

export interface Notificacao {
  id: number
  tipo: string
  titulo: string
  texto: string
  caminho: string
  criada_em: string
  lida: boolean
  entregas: Entrega[]
}

export type Canais = { sino: boolean; email: boolean; push: boolean }

export interface TipoNotificacao extends Canais {
  tipo: string
  nome: string
  descricao: string
  ativo: boolean
  obrigatorio: boolean
  canais?: Canais
}

export interface Preferencias {
  tipos: (TipoNotificacao & { canais: Canais })[]
  tem_email: boolean
  aparelhos: { id: number; aparelho: string; criada_em: string }[]
}

export interface Automacao {
  id: number
  nome: string
  descricao: string
  gatilho: string
  gatilho_nome: string
  condicoes: { dias?: number; listas?: Record<string, number[]> }
  acao: string
  acao_nome: string
  parametros: { titulo: string; texto?: string; destinatario: 'responsavel' | number; prazo_dias?: number }
  ativo: boolean
  ativada_em: string | null
  resumo: Record<string, number>
}

export interface OpcoesAutomacao {
  gatilhos: {
    valor: string
    nome: string
    modulo: string
    dias: string | null
    pode_criar_tarefa: boolean
    listas: { chave: string; nome: string; opcoes: { id: number; nome: string }[] }[]
  }[]
  acoes: { valor: string; nome: string }[]
  pessoas: { id: number; nome: string }[]
}

export interface Execucao {
  id: number
  momento: string
  chave: string
  modulo: string
  objeto_id: number
  resultado: 'feita' | 'ignorada' | 'falhou'
  resultado_nome: string
  detalhe: string
}

const N = '/api/notificacoes/'
export const notificacoesApi = {
  listar: (todas = false) => pedido<{ por_ler: number; itens: Notificacao[] }>(`${N}${todas ? '?todas=1' : ''}`),
  lida: (id: number) => pedido<Notificacao>(`${N}${id}/lida/`, { json: {} }),
  todasLidas: () => pedido<{ marcadas: number }>(`${N}todas-lidas/`, { json: {} }),
  preferencias: () => pedido<Preferencias>(`${N}preferencias/`),
  guardarPreferencias: (p: Record<string, Partial<Canais>>) =>
    pedido<Preferencias>(`${N}preferencias/`, { method: 'PUT', json: { preferencias: p } }),
  configuracao: () => pedido<{ tipos: TipoNotificacao[]; hoje: Record<string, number> }>(`${N}configuracao/`),
  guardarConfiguracao: (t: TipoNotificacao[]) =>
    pedido<{ tipos: TipoNotificacao[] }>(`${N}configuracao/`, { method: 'PUT', json: t }),
  chavePush: () => pedido<{ publica: string }>(`${N}push/chave/`),
  subscrever: (d: { endpoint: string; p256dh: string; auth: string; aparelho: string }) =>
    pedido<{ id: number }>(`${N}push/aparelhos/`, { json: d }),
  removerAparelho: (id: number) => pedido<void>(`${N}push/aparelhos/${id}/`, { method: 'DELETE' }),
  testar: () => pedido<Notificacao>(`${N}teste/`, { json: {} }),
}

const A = '/api/automacoes/'
export const automacoesApi = {
  listar: () => pedido<Automacao[]>(A),
  opcoes: () => pedido<OpcoesAutomacao>(`${A}opcoes/`),
  criar: (d: Partial<Automacao>) => pedido<Automacao>(A, { json: d }),
  atualizar: (id: number, d: Partial<Automacao>) => pedido<Automacao>(`${A}${id}/`, { method: 'PATCH', json: d }),
  execucoes: (id: number) => pedido<Execucao[]>(`${A}${id}/execucoes/`),
}
