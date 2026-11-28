import { pedido } from '../../api/cliente'
import type { EntradaHistorico } from '../../componentes/Ficha'

export type EstadoEnvio = 'preparado' | 'aguarda_autorizacao' | 'autorizado' | 'em_envio' | 'submetido' | 'cancelado'
export type EstadoDestinatario = 'preparado' | 'excluido' | 'submetido' | 'aceite' | 'entregue' | 'falhou'

export interface Uso {
  limite: number | null
  usado: number
}
export interface BlocoLimite {
  nome: string
  dia: Uso
  mes: Uso
  excecao?: boolean
  creditos?: number | null
}
export interface Consumo {
  empresa: BlocoLimite
  utilizador: BlocoLimite
  fornecedor: BlocoLimite
  alerta_percentagem: number
  modo: 'simulacao' | 'brevo'
}

export interface ResumoEnvio {
  total: number
  por_enviar: number
  excluidos: number
  motivos_exclusao: { motivo: string; n: number }[]
  estados: Record<EstadoDestinatario, number>
  avisos: string[]
}

export interface Envio {
  id: number
  referencia: string
  tipo: 'individual' | 'campanha'
  tipo_nome: string
  estado: EstadoEnvio
  estado_nome: string
  remetente: number
  remetente_nome: string
  assunto: string
  corpo: string
  entidade: number | null
  entidade_nome: string | null
  plano: number | null
  plano_nome: string | null
  fundamento: string
  modo: string
  motivo_pedido: string
  pedido_por_nome: string | null
  pedido_em: string | null
  autorizado_por_nome: string | null
  autorizado_em: string | null
  autorizado_n: number | null
  motivo_decisao: string
  submetido_em: string | null
  motivo_cancelamento: string
  responsavel: number
  responsavel_nome: string
  resumo: ResumoEnvio
  criado_em: string
  versao: number
  acoes: { editar: boolean; aprovar: boolean }
  campos_personalizados?: Record<string, unknown>
}

export interface Destinatario {
  id: number
  entidade: number
  nome: string
  email: string
  estado: EstadoDestinatario
  estado_nome: string
  motivo_exclusao: string
  tentativas: number
  ultimo_erro: string
  submetido_em: string | null
  aceite_em: string | null
  entregue_em: string | null
  aberto_em: string | null
  falhou_em: string | null
}

export interface OpcoesEnvio {
  remetentes: { id: number; nome: string; tipo: string; verificacao: string }[]
  planos: { id: number; nome: string; fundamento: string }[]
  consumo: Consumo
  modo: 'simulacao' | 'brevo'
}

export interface Excesso {
  limite: string
  valor: number
  usado: number
  pedido: number
}

export interface Remetente {
  id: number
  tipo: 'central' | 'individual'
  tipo_nome: string
  nome: string
  email: string
  responder_para: string
  utilizador: number | null
  utilizador_nome: string | null
  todos: boolean
  autorizados: number[]
  autorizados_nomes: string[]
  ativo: boolean
  verificacao: 'por_verificar' | 'verificado' | 'nao_verificado'
  verificacao_nome: string
  verificado_em: string | null
  detalhe_verificacao: string
}

export interface EstadoLigacao {
  modo: 'simulacao' | 'brevo'
  chave_configurada: boolean
  avisos_configurados: boolean
  creditos: number | null
  dominios: { dominio: string; autenticado: boolean; verificado: boolean }[]
  erro: string
}

export interface Limites {
  meu: Consumo
  utilizadores?: { id: number; nome: string; dia: number | null; mes: number | null; uso: BlocoLimite }[]
}

const E = '/api/comunicacao/envios/'
const R = '/api/comunicacao/remetentes/'

export const enviosApi = {
  listar: (params: Record<string, string>) =>
    pedido<{ count: number; results: Envio[] }>(`${E}?${new URLSearchParams(params)}`),
  obter: (id: string | number) => pedido<Envio>(`${E}${id}/`),
  opcoes: () => pedido<OpcoesEnvio>(`${E}opcoes/`),
  criar: (d: unknown) => pedido<Envio>(E, { json: d }),
  atualizar: (id: number, d: unknown) => pedido<Envio>(`${E}${id}/`, { method: 'PATCH', json: d }),
  destinatarios: (id: number) => pedido<Destinatario[]>(`${E}${id}/destinatarios/`),
  recalcular: (id: number) => pedido<Envio>(`${E}${id}/recalcular/`, { json: {} }),
  enviar: (id: number, d: { confirmar_n: number; exceder?: boolean; motivo?: string }) =>
    pedido<Envio>(`${E}${id}/enviar/`, { json: d }),
  repetir: (id: number) => pedido<Envio>(`${E}${id}/repetir/`, { json: {} }),
  pedirAutorizacao: (id: number, motivo: string) => pedido<Envio>(`${E}${id}/pedir-autorizacao/`, { json: { motivo } }),
  autorizar: (id: number, motivo = '') => pedido<Envio>(`${E}${id}/autorizar/`, { json: { motivo } }),
  recusar: (id: number, motivo: string) => pedido<Envio>(`${E}${id}/recusar/`, { json: { motivo } }),
  cancelar: (id: number, motivo: string) => pedido<Envio>(`${E}${id}/cancelar/`, { json: { motivo } }),
  historico: (id: number) => pedido<EntradaHistorico[]>(`${E}${id}/historico/`),
}

export const remetentesApi = {
  listar: () => pedido<Remetente[]>(R),
  criar: (d: unknown) => pedido<Remetente>(R, { json: d }),
  atualizar: (id: number, d: unknown) => pedido<Remetente>(`${R}${id}/`, { method: 'PATCH', json: d }),
  verificar: () => pedido<Remetente[]>(`${R}verificar/`, { json: {} }),
  estado: () => pedido<EstadoLigacao>(`${R}estado/`),
}

export const limitesApi = {
  obter: () => pedido<Limites>('/api/comunicacao/limites/'),
  definir: (id: number, d: { dia: number | null; mes: number | null }) =>
    pedido<{ id: number }>(`/api/comunicacao/limites/${id}/`, { method: 'PUT', json: d }),
}

export const ETIQUETA_ENVIO: Record<EstadoEnvio, string> = {
  preparado: 'neutra',
  aguarda_autorizacao: 'aviso',
  autorizado: 'aviso',
  em_envio: 'aviso',
  submetido: 'sucesso',
  cancelado: 'neutra',
}

export const ETIQUETA_DESTINATARIO: Record<EstadoDestinatario, string> = {
  preparado: 'neutra',
  excluido: 'neutra',
  submetido: 'aviso',
  aceite: 'aviso',
  entregue: 'sucesso',
  falhou: 'perigo',
}

export const NOMES_CAMPOS_ENVIO: Record<string, string> = {
  estado: 'Estado',
  assunto: 'Assunto',
  corpo: 'Mensagem',
  remetente: 'Remetente',
  motivo_pedido: 'Motivo do pedido',
  motivo_decisao: 'Motivo da decisão',
  motivo_cancelamento: 'Motivo do cancelamento',
}

export interface ModeloMensagem {
  id: number
  canal: 'whatsapp'
  nome: string
  texto: string
  ativo: boolean
  ordem: number
}

const M = '/api/comunicacao/modelos-mensagem/'
export const modelosMensagemApi = {
  listar: () => pedido<ModeloMensagem[]>(M),
  criar: (d: Partial<ModeloMensagem>) => pedido<ModeloMensagem>(M, { json: d }),
  atualizar: (id: number, d: Partial<ModeloMensagem>) =>
    pedido<ModeloMensagem>(`${M}${id}/`, { method: 'PATCH', json: d }),
}
