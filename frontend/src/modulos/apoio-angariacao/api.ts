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

// Fase B: Contactar ----------------------------------------------------------------------------------------------

export interface RegistoContacto {
  id: number
  referencia: string
  oportunidade: number | null
  entidade: number
  guiao: number | null
  guiao_titulo: string | null
  guiao_versao: number | null
  nao_recomendado_confirmado: boolean
  resultado: number
  resultado_nome: string
  resultado_categoria: string
  objecoes: number[]
  objecoes_nomes: string[]
  causa: string
  reuniao_em: string | null
  proximo_contacto: string | null
  tarefa: number | null
  compromisso: number | null
  nota: string
  momento: string
  anulado: boolean
  responsavel_nome: string
  versao: number
  sugestao_estado?: { id: number; nome: string } | null
}

export interface ContextoContactar {
  entidade: {
    id: number
    nome: string
    email: string
    oposicao_marketing: boolean
    telefones: { id: number; numero_e164: string; tipo: string }[]
    singular?: boolean
    forma_tratamento?: number | null
    pode_editar?: boolean
  }
  oportunidade: { id: number; referencia: string; estado: number | null; estado_nome: string | null } | null
  valores: Record<string, string>
  procura: { id: number; referencia: string } | null
  ultimo: RegistoContacto | null
  sugeridos: number[]
  dias_recontacto: number
  resultados: { id: number; nome: string; categoria: string }[]
  canais: { id: number; nome: string }[]
  formas_tratamento?: { id: number; nome: string; categoria: string }[]
}

export interface SugestaoGuiao {
  id: number
  estado: number | null
  estado_nome: string | null
  ultimo_resultado: number | null
  ultimo_resultado_nome: string | null
  com_comprador: boolean
  guiao: number
  guiao_titulo: string
  ordem: number
  ativo: boolean
}

export const contactarApi = {
  contexto: (alvo: { oportunidade?: string; entidade?: string; procura?: string }) =>
    pedido<ContextoContactar>(`/api/angariacao/contactar/?${new URLSearchParams(alvo as Record<string, string>)}`),
  registar: (d: Record<string, unknown>) => pedido<RegistoContacto>('/api/angariacao/contactos/', { json: d }),
  listar: (params: Record<string, string>) =>
    pedido<RegistoContacto[]>(`/api/angariacao/contactos/?${new URLSearchParams(params)}`),
}

export const sugestoesApi = {
  listar: () => pedido<SugestaoGuiao[]>('/api/angariacao/sugestoes/'),
  criar: (d: Partial<SugestaoGuiao>) => pedido<SugestaoGuiao>('/api/angariacao/sugestoes/', { json: d }),
  atualizar: (id: number, d: Partial<SugestaoGuiao>) =>
    pedido<SugestaoGuiao>(`/api/angariacao/sugestoes/${id}/`, { method: 'PATCH', json: d }),
}

/** Frases dos guiões no masculino e a forma feminina (D-79). Só se aplicam quando a forma de tratamento é feminina. */
const FEMININO: [RegExp, string][] = [
  [/\bCaro senhor proprietário\b/g, 'Cara senhora proprietária'],
  [/\bcaro senhor proprietário\b/g, 'cara senhora proprietária'],
  [/\bsenhor proprietário\b/g, 'senhora proprietária'],
  [/\bSenhor proprietário\b/g, 'Senhora proprietária'],
  [/\bpelo senhor\b/g, 'pela senhora'],
  [/\bPelo senhor\b/g, 'Pela senhora'],
  [/\bdo senhor\b/g, 'da senhora'],
  [/\bDo senhor\b/g, 'Da senhora'],
  [/\bno senhor\b/g, 'na senhora'],
  [/\bao senhor\b/g, 'à senhora'],
  [/\bAo senhor\b/g, 'À senhora'],
  [/\bo senhor\b/g, 'a senhora'],
  [/\bO senhor\b/g, 'A senhora'],
]

/** Preenche um texto com os dados reais (D-60 f, D-79).
 * - «(o) Senhor/Sr./Senhora Dona {proprietario}» passa a usar a forma de tratamento da ficha (ex.: «a Senhora Dona
 *   Maria», «o Doutor Rui»); sem forma de tratamento fica só o nome, para nunca tratar uma senhora por «Senhor».
 * - Com forma de tratamento feminina, «o senhor», «ao senhor», «Caro senhor proprietário»… passam ao feminino.
 * - O que faltar fica entre parênteses retos, para se notar. */
export function preencher(texto: string, valores: Record<string, string>, nomes: Record<string, string>): string {
  const feminino = valores.genero === 'feminino'
  let t = texto.replace(
    /\b(?:([oOaA]) )?(?:Senhora Dona|Senhora|Senhor|Sra\.|Sr\.)\s+\{proprietario\}/g,
    (_m, artigo?: string) => {
      if (!valores.tratamento) return '{proprietario}'
      const art = artigo ? (feminino ? 'a' : 'o') : ''
      const comArtigo = artigo && artigo === artigo.toUpperCase() ? art.toUpperCase() : art
      return `${comArtigo ? `${comArtigo} ` : ''}${valores.tratamento} {proprietario}`
    },
  )
  if (feminino) for (const [de, para] of FEMININO) t = t.replace(de, para)
  return t.replace(/\{([a-zA-Z0-9]+)\}/g, (_, k: string) => valores[k] || `[${nomes[k] ?? k}]`)
}

// Fase C: reunião de angariação -------------------------------------------------------------------------------------

export interface ItemReuniao {
  texto: string
  detalhe: string
  feito: boolean
  nota?: string
}

export interface Reuniao {
  id: number
  referencia: string
  oportunidade: number
  oportunidade_referencia: string
  entidade_nome: string | null
  imovel: number | null
  imovel_referencia: string | null
  data: string
  participantes: number[]
  participantes_nomes: string[]
  checklist: { fase: string; descricao: string; itens: ItemReuniao[] }[]
  progresso: { feitos: number; total: number }
  servicos: number[]
  servicos_nomes: string[]
  regime_pretendido: number | null
  regime_nome: string | null
  objecoes: number[]
  objecoes_nomes: string[]
  causa: string
  resultado: number | null
  resultado_nome: string | null
  resultado_categoria: string | null
  angariacao: number | null
  angariacao_referencia: string | null
  compromisso: number | null
  tarefa_confirmacao: number | null
  tarefa_confirmacao_prazo: string | null
  tarefa_confirmacao_feita: boolean
  observacoes: string
  responsavel_nome: string
  versao: number
  acoes: { editar?: boolean }
  campos_personalizados?: Record<string, unknown>
}

export interface OpcoesReuniao {
  servicos: { id: number; nome: string }[]
  regimes: { id: number; nome: string }[]
  resultados: { id: number; nome: string; categoria: string }[]
  objecoes: { id: number; objecao: string }[]
  angariacoes: { id: number; nome: string }[]
}

const R = '/api/angariacao/reunioes/'
export const reunioesApi = {
  listar: (oportunidade: number) => pedido<{ count: number; results: Reuniao[] }>(`${R}?oportunidade=${oportunidade}`),
  obter: (id: string | number) => pedido<Reuniao>(`${R}${id}/`),
  criar: (d: Record<string, unknown>) => pedido<Reuniao>(R, { json: d }),
  atualizar: (id: number, d: Record<string, unknown>) => pedido<Reuniao>(`${R}${id}/`, { method: 'PATCH', json: d }),
  opcoes: (oportunidade: number) => pedido<OpcoesReuniao>(`${R}opcoes/?oportunidade=${oportunidade}`),
}

// Fase D: angariação reativa e ferramentas de preço ----------------------------------------------------------------

export interface CriterioReativa {
  criterio: string
  estado: 'cumpre' | 'nao_cumpre' | 'desconhecido'
  obrigatorio: boolean
  detalhe: string
}

export interface Reativa {
  procura: { id: number; referencia: string; historia: Record<string, string> }
  resultados: {
    oportunidade: {
      id: number
      referencia: string
      entidade: string | null
      estado: string | null
      responsavel: string
    }
    imovel: { id: number; referencia: string } | null
    descricao: string
    preco: string | null
    motivo: string
    pode_contactar: boolean
    criterios: CriterioReativa[]
    obrigatorios_por_confirmar: number
  }[]
}

export interface FerramentasPreco {
  alvo: {
    faixa: 'sem_inicio' | 'com_propostas' | 'cedo' | 'nenhuma' | 'poucas' | 'muitas'
    texto: string
    visitas?: number
    propostas?: number
    dias?: number
    pct_min?: string | null
    pct_max?: string | null
    preco?: string | null
    preco_alvo?: string[] | null
  }
  tempo: {
    meses: string | null
    texto: string
    mercado: string | null
    pedido: string | null
    taxa: string | null
    taxa_parametro: string | null
    fonte: string
  }
}

export const reativaApi = (procura: string | number) => pedido<Reativa>(`/api/angariacao/reativa/?procura=${procura}`)
export const precoApi = (cmi: number, q: Record<string, string> = {}) =>
  pedido<FerramentasPreco>(`/api/angariacao/preco/${cmi}/?${new URLSearchParams(q)}`)

// Fase E: estatísticas -------------------------------------------------------------------------------------------

export interface LinhaFunil {
  contactos: number
  reunioes_marcadas: number
  reunioes_realizadas: number
  acordos_exclusivo: number
  acordos_nao_exclusivo: number
  acordos: number
  racio_reuniao: string | null
  racio_acordo: string | null
  aviso_reuniao: boolean
  aviso_acordo: boolean
  dias_ate_venda: string | null
  vendas_com_dias: number
  carteira_exclusivos: number
}

export interface EstatisticasAngariacao {
  periodo: { inicio: string; fim: string }
  minimos: { racio_reuniao: number; racio_acordo: number; meta_exclusivos: number }
  total: LinhaFunil
  consultores: ({ id: number; nome: string } & LinhaFunil)[]
  objecoes: {
    id: number
    objecao: string
    ouvida: number
    reunioes: number
    acordos: number
    pct_acordo: string | null
  }[]
  guioes: {
    id: number
    titulo: string
    usos: number
    reunioes_marcadas: number
    taxa: string | null
    versoes: { versao: number | null; usos: number; reunioes_marcadas: number; taxa: string | null }[]
  }[]
  filtros: {
    equipas: { id: number; nome: string }[]
    pessoas: { id: number; nome: string }[]
    origens: { id: number; nome: string }[]
    zonas: { id: number; nome: string }[]
  }
}

export const estatisticasApi = (q: Record<string, string>) =>
  pedido<EstatisticasAngariacao>(`/api/angariacao/estatisticas/?${new URLSearchParams(q)}`)
