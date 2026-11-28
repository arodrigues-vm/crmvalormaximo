import { ErroApi, pedido } from '../../api/cliente'

export interface Base {
  id: number
  referencia: string
  chave: string | null
  ativo: boolean
  ordem: number
  versao: number
  tem_original: boolean
  acoes: { editar: boolean }
  campos_personalizados?: Record<string, unknown>
}

export interface Passo {
  tipo: 'fala' | 'nota'
  texto: string
}

export interface Guiao extends Base {
  titulo: string
  categoria: number | null
  categoria_nome: string | null
  origem: number | null
  origem_nome: string | null
  origem_categoria: string | null
  fontes: number[]
  fontes_nomes: string[]
  quando_usar: string
  passos: Passo[]
  texto_carta: string
  se_recusar: string
  pontos_chave: string[]
  cuidado: string
  alternativa_honesta: string
}

export interface Caminho {
  causa: string
  passos: string[]
}

export interface Objecao extends Base {
  objecao: string
  momento: number | null
  momento_nome: string | null
  origem: number | null
  origem_nome: string | null
  origem_categoria: string | null
  fontes: number[]
  fontes_nomes: string[]
  resposta: string
  passos: string[]
  caminhos: Caminho[]
  porque_funciona: string
  nota: string
  proximo_passo: string
  cuidado: string
  guiao_relacionado: number | null
  guiao_relacionado_titulo: string | null
}

export interface ItemChecklist {
  texto: string
  detalhe: string
  fonte: string
  ativo: boolean
}

export interface FaseChecklist extends Base {
  nome: string
  descricao: string
  itens: ItemChecklist[]
}

export interface PerguntaTreino extends Base {
  situacao: string
  opcoes: string[]
  certa: number
  explicacao: string
  fonte: string
}

export interface Escolha {
  texto: string
  pontos: 0 | 1 | 2
  comentario: string
  seguinte: string
}

export interface No {
  proprietario: string
  escolhas: Escolha[]
}

export interface Final {
  resultado: 'bom' | 'intermedio' | 'mau'
  texto: string
}

export interface SimulacaoTreino extends Base {
  titulo: string
  introducao: string
  inicio: string
  nos: Record<string, No>
  finais: Record<string, Final>
}

export interface Principio extends Base {
  grupo: number
  grupo_nome: string
  grupo_categoria: string
  titulo: string
  texto: string
  fontes: number[]
  fontes_nomes: string[]
}

export interface Versao {
  id: number
  versao: number
  momento: string
  tipo: string
  utilizador: string
  campos: string[]
}

type Opcao = { id: number; nome: string; categoria?: string }
export interface OpcoesAngariacao {
  categorias: Opcao[]
  origens: Opcao[]
  fontes: Opcao[]
  momentos: Opcao[]
  grupos: Opcao[]
  campos_variaveis: Record<string, string>
  guioes: { id: number; titulo: string }[]
  pode_criar: boolean
  pode_editar: boolean
}

function recurso<T extends Base>(nome: string) {
  const B = `/api/angariacao/${nome}/`
  return {
    listar: (params: Record<string, string> = {}) => pedido<T[]>(`${B}?${new URLSearchParams(params)}`),
    obter: (id: number | string) => pedido<T>(`${B}${id}/`),
    criar: (d: Partial<T>) => pedido<T>(B, { json: d }),
    atualizar: (id: number, d: Partial<T> & { versao: number }) =>
      pedido<T>(`${B}${id}/`, { method: 'PATCH', json: d }),
    historico: (id: number) => pedido<Versao[]>(`${B}${id}/historico/`),
    versao: (id: number, hid: number) => pedido<T>(`${B}${id}/historico/${hid}/`),
    reporOriginal: (id: number) => pedido<T>(`${B}${id}/repor-original/`, { json: {} }),
    reporVersao: (id: number, hid: number) => pedido<T>(`${B}${id}/repor-versao/${hid}/`, { json: {} }),
  }
}

export type Recurso<T extends Base> = ReturnType<typeof recurso<T>>

export const guioesApi = recurso<Guiao>('guioes')
export const objecoesApi = recurso<Objecao>('objecoes')
export const checklistApi = recurso<FaseChecklist>('checklist')
export const perguntasApi = recurso<PerguntaTreino>('perguntas')
export const simulacoesApi = recurso<SimulacaoTreino>('simulacoes')
export const principiosApi = recurso<Principio>('principios')
export const opcoesAngariacao = () => pedido<OpcoesAngariacao>('/api/angariacao/opcoes/')

export const NAO_RECOMENDADO = 'nao_recomendado'

export const NOMES_CAMPOS: Record<string, string> = {
  titulo: 'Título',
  categoria: 'Categoria',
  origem: 'Origem',
  quando_usar: 'Quando usar',
  passos: 'Passos da conversa',
  texto_carta: 'Texto da carta/mensagem',
  se_recusar: 'Se recusar',
  pontos_chave: 'Pontos-chave',
  cuidado: 'Cuidado',
  alternativa_honesta: 'Alternativa honesta',
  ativo: 'Ativo',
  ordem: 'Ordem',
  objecao: 'O que o cliente diz',
  momento: 'Momento',
  resposta: 'Resposta',
  caminhos: 'Caminhos por causa',
  porque_funciona: 'Porque funciona',
  nota: 'Nota',
  proximo_passo: 'Próximo passo',
  guiao_relacionado: 'Guião relacionado',
  nome: 'Nome',
  descricao: 'Descrição',
  itens: 'Itens',
  situacao: 'Situação',
  opcoes: 'Opções',
  certa: 'Opção certa',
  explicacao: 'Explicação',
  fonte: 'Fonte',
  introducao: 'Introdução',
  inicio: 'Passo inicial',
  nos: 'Passos da simulação',
  finais: 'Finais',
  grupo: 'Grupo',
  texto: 'Texto',
}

export function erroTexto(e: unknown): string | null {
  if (!(e instanceof ErroApi)) return e ? 'Não foi possível gravar.' : null
  return Object.values(e.campos).flat().join(' ') || e.message
}
