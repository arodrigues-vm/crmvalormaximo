import { pedido } from '../../api/cliente'
import type { CampoQualificacao } from '../../componentes/camposQualificacao'
import type { EntradaHistorico } from '../../componentes/Ficha'

type Opcao = { id: number; nome: string; categoria?: string }
type Escolha = { valor: string; nome: string }

export type Estado = 'por_assinar' | 'por_iniciar' | 'ativa' | 'renovada' | 'expirada' | 'concluida' | 'cancelada'

export interface Alerta {
  dias: number
  limiar: number
}

/** Referência à fotografia principal do imóvel (servida pela API dos imóveis). */
export interface FotografiaImovelRef {
  imovel: number
  versao: number
}

export interface Renovacao {
  id: number
  ciclo: number
  forma: string
  forma_nome: string
  data_inicio: string
  prazo_meses: number
  data_fim: string
  observacoes: string
  criado_em: string
  criado_por_nome: string | null
}

export interface Interveniente {
  entidade: number
  acessivel: boolean
  nome_completo: string | null
  referencia: string | null
  papel: number | null
  papel_nome: string | null
  quota: string | null
  /** É proprietário do imóvel: vem do imóvel e não se altera no CMI (D-35). */
  do_imovel: boolean
}

export interface Angariacao {
  id: number
  referencia: string
  numero_contrato: string
  imovel: number
  imovel_referencia: string
  imovel_descricao: string
  imovel_fotografia: FotografiaImovelRef | null
  operacao: number | null
  regime: number | null
  data_inicio: string | null
  prazo_meses: number | null
  data_fim: string | null
  data_fim_vigente: string | null
  situacao: 'em_curso' | 'concluida' | 'cancelada'
  situacao_motivo: string
  estado: Estado
  estado_nome: string
  alerta: Alerta | null
  tempo_restante: TempoRestante | null
  assinado: boolean
  prioridade: number | null
  comercializacao_prevista: number | null
  valor_acm: string | null
  valor_vendido: string | null
  observacoes_angariacao: string
  imovel_preco: string | null
  valor_comissao_estimado: string | null
  modalidade_remuneracao: string
  valor_remuneracao: string | null
  base_contratual: string
  valor_minimo_remuneracao: string | null
  taxa_iva: string | null
  remuneracao_inclui_iva: boolean | null
  momento_pagamento: number | null
  momento_pagamento_nome: string | null
  sinal_valor: string | null
  sinal_unidade: '' | 'percentagem' | 'euros'
  condicoes_pagamento: string
  intervenientes_detalhe: Interveniente[]
  renovacoes: Renovacao[]
  correcoes: {
    campo: string
    valor_anterior: string
    valor_novo: string
    motivo: string
    evidencia: string
    criado_em: string
    criado_por: string
  }[]
  responsavel: number
  responsavel_nome: string
  observacoes: string
  nomes: {
    operacao: string | null
    operacao_categoria: string | null
    regime: string | null
    regime_categoria: string | null
    modalidade: string | null
    situacao: string
    prioridade: string | null
    comercializacao_prevista: string | null
  }
  criado_em: string
  atualizado_em: string
  versao: number
  acoes: { editar: boolean; eliminar: boolean; transferir: boolean }
}

export interface TempoRestante {
  dias: number
  cor: 'vermelho' | 'laranja' | 'amarelo' | 'verde'
}

export interface AngariacaoResumo {
  id: number
  referencia: string
  numero_contrato: string
  imovel: number
  imovel_referencia: string
  imovel_descricao: string
  imovel_fotografia: FotografiaImovelRef | null
  operacao_nome: string | null
  regime_nome: string | null
  data_inicio: string | null
  data_fim_vigente: string | null
  estado: Estado
  estado_nome: string
  alerta: Alerta | null
  tempo_restante: TempoRestante | null
  partes: string[]
  responsavel_nome: string
  status?: number | null
  status_nome?: string | null
}

export interface OpcoesCmi {
  /** Secções do relatório para os proprietários (D-70). */
  seccoes_relatorio?: { id: number; chave: string; nome: string }[]
  /** D-73: quadros do Resumo, cores (lista configurável), apresentação inicial e extensões. */
  quadros_relatorio?: { chave: string; nome: string }[]
  destaques_relatorio?: { chave: string; nome: string }[]
  cores_relatorio?: { id: number; nome: string; categoria: string }[]
  apresentacao_relatorio?: Apresentacao
  extensoes_relatorio?: { valor: string; nome: string }[]
  operacoes: Opcao[]
  regimes: Opcao[]
  momentos_pagamento: Opcao[]
  status?: Opcao[]
  papeis: Opcao[]
  modalidades: Escolha[]
  modalidades_por_operacao: Record<string, string[]>
  formas_renovacao: Escolha[]
  situacoes: Escolha[]
  estados: Record<Estado, string>
  alertas_dias: number[]
  taxa_iva_omissao?: number
  pode_criar: boolean
  pode_transferir: boolean
  pode_restaurar: boolean
}

const BASE = '/api/angariacoes/'

export const cmiApi = {
  listar: (params: Record<string, string>) =>
    pedido<{ count: number; results: AngariacaoResumo[] }>(`${BASE}?${new URLSearchParams(params)}`),
  obter: (id: string | number) => pedido<Angariacao>(`${BASE}${id}/`),
  criar: (dados: unknown) => pedido<Angariacao>(BASE, { json: dados }),
  atualizar: (id: number, dados: unknown) => pedido<Angariacao>(`${BASE}${id}/`, { method: 'PATCH', json: dados }),
  eliminar: (id: number) => pedido<null>(`${BASE}${id}/`, { method: 'DELETE' }),
  opcoes: () => pedido<OpcoesCmi>(`${BASE}opcoes/`),
  historico: (id: number) => pedido<EntradaHistorico[]>(`${BASE}${id}/historico/`),
  renovar: (id: number, dados: unknown) => pedido<Angariacao>(`${BASE}${id}/renovar/`, { json: dados }),
  editarRenovacao: (id: number, renovacao: number, dados: unknown) =>
    pedido<Angariacao>(`${BASE}${id}/renovacoes/${renovacao}/`, { method: 'PATCH', json: dados }),
  corrigir: (id: number, dados: unknown) => pedido<Angariacao>(`${BASE}${id}/corrigir/`, { json: dados }),
  situacao: (id: number, dados: unknown) => pedido<Angariacao>(`${BASE}${id}/situacao/`, { json: dados }),
  doImovel: (imovel: number) =>
    pedido<{
      angariacoes: (Pick<
        AngariacaoResumo,
        'id' | 'referencia' | 'regime_nome' | 'data_inicio' | 'data_fim_vigente' | 'estado' | 'estado_nome' | 'alerta'
      > & {
        regime: string | null
        operacao: string | null
      })[]
      outros: number
    }>(`/api/imoveis/${imovel}/angariacoes/`),
}

export const ETIQUETA_ESTADO: Record<Estado, 'sucesso' | 'aviso' | 'neutra' | 'perigo'> = {
  por_assinar: 'aviso',
  por_iniciar: 'neutra',
  ativa: 'sucesso',
  renovada: 'sucesso',
  expirada: 'perigo',
  concluida: 'neutra',
  cancelada: 'neutra',
}

export function textoAlerta(a: Alerta) {
  if (a.dias === 0) return 'Termina hoje'
  return `Termina dentro de ${a.dias} dia${a.dias === 1 ? '' : 's'}`
}

export const NOMES_CAMPOS_CMI: Record<string, string> = {
  imovel: 'Imóvel',
  numero_contrato: 'N.º do contrato',
  operacao: 'Tipo (operação)',
  regime: 'Regime',
  data_inicio: 'Data de início',
  prazo_meses: 'Prazo (meses)',
  data_fim: 'Fim do ciclo inicial',
  data_fim_vigente: 'Data fim de contrato',
  situacao: 'Situação',
  situacao_motivo: 'Motivo da situação',
  modalidade_remuneracao: 'Modalidade da remuneração',
  valor_remuneracao: 'Valor da remuneração',
  base_contratual: 'Base contratual',
  valor_minimo_remuneracao: 'Remuneração mínima',
  taxa_iva: 'Taxa de IVA',
  remuneracao_inclui_iva: 'IVA incluído',
  momento_pagamento: 'Momento do pagamento',
  sinal_valor: 'Sinal mínimo',
  sinal_unidade: 'Unidade do sinal',
  condicoes_pagamento: 'Outras condições de pagamento',
  responsavel: 'Responsável',
  observacoes: 'Observações',
}

/** Acompanhamento comercial da angariação (D-34, Excel «Imoveis»). */
export const CMI_ACOMPANHAMENTO: CampoQualificacao[] = [
  // D-68: status escolhido à mão (o estado do contrato continua calculado pelas datas).
  { campo: 'status', rotulo: 'Status', tipo: 'lista', lista: 'status' },
  { campo: 'prioridade', rotulo: 'Prioridade', tipo: 'lista', lista: 'prioridades' },
  { campo: 'comercializacao_prevista', rotulo: 'Comercialização', tipo: 'lista', lista: 'comercializacao_prevista' },
  { campo: 'valor_acm', rotulo: 'Valor ACM', tipo: 'euros', ajuda: 'Valor da análise comparativa de mercado.' },
  { campo: 'valor_vendido', rotulo: 'Valor vendido', tipo: 'euros' },
  { campo: 'observacoes_angariacao', rotulo: 'Observações da angariação', tipo: 'longo' },
]

for (const c of CMI_ACOMPANHAMENTO) NOMES_CAMPOS_CMI[c.campo] = c.rotulo

/** «Faltam 45 dias» / «Termina hoje». */
export function textoTempo(t: TempoRestante) {
  if (t.dias === 0) return 'Termina hoje'
  return `Faltam ${t.dias} dia${t.dias === 1 ? '' : 's'}`
}

/** Relatório para os proprietários no ecrã (D-71): dados já calculados no servidor. */
/** D-73: quadros do Resumo (por ordem, só os visíveis, com a cor) e a extensão da impressão / PDF. */
export interface Apresentacao {
  quadros: { chave: string; cor: number | null }[]
  /** D-74: cartões da «Atividade em destaque» (por ordem, só os visíveis, com a cor). */
  destaques?: { chave: string; cor: number | null }[]
  extensao: 'completo' | 'sintese'
}

export interface QuadroResumo {
  chave: string
  nome: string
  valor: string
  detalhe: string
  cor: number | null
  fundo: string
  texto: string
}

export type Grupo = { nome: string; total: number }

export interface DadosRelatorio {
  de: string
  ate: string
  seccoes?: string[]
  nome_relatorio: string
  apresentacao: Apresentacao
  quadros: QuadroResumo[]
  destaques?: {
    chave: 'marketing' | 'proximas' | 'tarefas' | 'visitas' | 'propostas'
    nome: string
    cor: number | null
    fundo: string
    texto: string
  }[]
  grupos: Partial<Record<'marketing' | 'proximas' | 'tarefas' | 'visitas' | 'propostas', Grupo[]>>
  recentes: number
  titulo: {
    designacao?: string
    local?: string
    referencia_imovel: string
    referencia_cmi: string
    proprietarios: string[]
    tem_fotografia: boolean
    imovel_id: number
  }
  imovel: { rotulo: string; valor: string }[]
  contrato: { rotulo: string; valor: string }[]
  indicadores: {
    dias_no_mercado: number | null
    preco: string | null
    contactos: number
    proprios: number
    partilha: number
    mantem_interesse: number
    visitas_realizadas: number
    visitas_agendadas: number
    propostas: number
    melhor_proposta: string | null
    melhor_proposta_pct: string | null
    marketing_realizadas: number
    marketing_previstas: number
    marketing_previstas_feitas: number
  }
  mensal: { mes: string; contactos: number; visitas: number; propostas: number; marketing: number }[]
  funil: { etapa: string; total: number }[]
  opiniao_media: { criterio: string; media: number; respostas: number }[]
  opiniao_escala: string[]
  compraria: { sim: number; nao: number; sem_resposta: number }
  comparacao: Comparacao | null
  mensagem?: string
  marketing: { data: string; titulo: string }[]
  proximas: { data: string; titulo: string }[]
  tarefas: { data: string | null; titulo: string; estado: string }[]
  contactos: {
    nome: string
    origem: string
    partilha: boolean
    primeiro: string
    visitas: number
    proposta: boolean
    interesse: string
    grau: string
  }[]
  visitas: {
    data: string
    nome: string
    estado: string
    compraria: string
    realizada: boolean
    avaliacao: { criterio: string; valor: string }[]
    mais: string
    menos: string
  }[]
  propostas: {
    data: string
    nome: string
    estado: string
    estado_categoria: string | null
    valor: string | null
    ultima: string
    rondas: number
  }[]
}

export interface GrupoComparacao {
  n: number
  preco: string | null
  preco_m2: string | null
  dias: number | null
}

export interface Comparacao {
  disponivel: boolean
  motivo?: string
  criterios?: string
  minimo?: number
  meses?: number
  este?: { preco: string | null; preco_m2: string | null; dias: number | null }
  a_venda?: GrupoComparacao
  vendidos?: GrupoComparacao
}

export interface LigacaoRelatorio {
  id: number
  url: string
  de: string | null
  seccoes: string[]
  nomes: string
  mensagem: string
  ativa: boolean
  disponivel: boolean
  acessos: number
  ultimo_acesso: string | null
  criado_em: string
  criado_por: string
  desligada_em: string | null
  valida_ate: string | null
}

export interface RelatorioHistorico {
  id: number
  forma: string
  forma_nome: string
  de: string | null
  ate: string | null
  seccoes: string[]
  nomes: string
  destinatarios: string
  criado_em: string
  criado_por: string
  ligacao: number | null
  envios: { referencia: string; estado: string; estado_chave: string; nome: string }[]
}

export interface OpcoesEnvioRelatorio {
  pode_enviar: boolean
  destinatarios: { id: number; nome: string; email: string }[]
  remetentes: { valor: string; nome: string }[]
  assunto: string
  texto: string
  modo: string
}

export interface ConfigRelatorio {
  de: string | null
  ate?: string
  seccoes: string[]
  nomes: string
  mensagem: string
  apresentacao?: Apresentacao
}

const base = (id: string | number) => `/api/angariacoes/${id}/relatorio-proprietario`

export const relatorioApi = {
  dados: (id: string | number, params: Record<string, string>) =>
    pedido<DadosRelatorio>(`/api/angariacoes/${id}/relatorio-proprietario/dados/?${new URLSearchParams(params)}`),
  impresso: (
    id: string | number,
    corpo: { de: string; ate: string; seccoes: string[]; nomes: string; apresentacao?: Apresentacao },
  ) => pedido<null>(`/api/angariacoes/${id}/relatorio-proprietario/impresso/`, { json: corpo }),
  historico: (id: string | number) =>
    pedido<{ historico: RelatorioHistorico[]; ligacoes: LigacaoRelatorio[] }>(`${base(id)}/historico/`),
  opcoesEnvio: (id: string | number) => pedido<OpcoesEnvioRelatorio>(`${base(id)}/envio/`),
  enviar: (
    id: string | number,
    corpo: ConfigRelatorio & { destinatarios: number[]; remetente: number; assunto: string; texto: string },
  ) =>
    pedido<{ historico: RelatorioHistorico; ligacao: LigacaoRelatorio; erros: string[] }>(`${base(id)}/enviar/`, {
      json: corpo,
    }),
  criarLigacao: (id: string | number, corpo: ConfigRelatorio) =>
    pedido<LigacaoRelatorio>(`${base(id)}/ligacoes/`, { json: corpo }),
  alterarLigacao: (id: string | number, ligacao: number, corpo: Partial<ConfigRelatorio> & { ativa?: boolean }) =>
    pedido<LigacaoRelatorio>(`${base(id)}/ligacoes/${ligacao}/`, { method: 'PATCH', json: corpo }),
  publico: (codigo: string) => pedido<DadosRelatorio>(`/api/publico/relatorio/${encodeURIComponent(codigo)}/`),
}
