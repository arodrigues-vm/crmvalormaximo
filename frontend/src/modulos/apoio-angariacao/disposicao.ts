import type { DefinicaoEcra } from '../../componentes/disposicao'

/** Disposição de origem dos guiões e das objeções do Apoio à Angariação (D-43). */
export const ECRA_GUIAO: DefinicaoEcra = {
  modulo: 'guioes',
  nome: 'Apoio à Angariação: guiões',
  padrao: [
    {
      chave: 'guiao',
      titulo: 'Guião',
      campos: ['titulo', 'categoria', 'origem', 'fontes', 'quando_usar', 'ativo', 'ordem'],
    },
    { chave: 'conversa', titulo: 'Conversa', campos: ['passos'] },
    { chave: 'escrita', titulo: 'Carta e se recusar', campos: ['texto_carta', 'se_recusar'] },
    { chave: 'notas', titulo: 'Pontos-chave e cuidados', campos: ['pontos_chave', 'cuidado', 'alternativa_honesta'] },
  ],
  rotulos: {
    titulo: 'Título',
    categoria: 'Categoria',
    origem: 'Origem',
    fontes: 'Fontes (gravações)',
    quando_usar: 'Quando usar',
    ativo: 'Ativo',
    ordem: 'Ordem na lista',
    passos: 'Passos da conversa',
    texto_carta: 'Texto da carta / mensagem',
    se_recusar: 'Se recusar',
    pontos_chave: 'Pontos-chave',
    cuidado: 'Cuidado',
    alternativa_honesta: 'Alternativa honesta',
  },
}

export const ECRA_OBJECAO: DefinicaoEcra = {
  modulo: 'objecoes',
  nome: 'Apoio à Angariação: objeções',
  padrao: [
    {
      chave: 'objecao',
      titulo: 'Objeção',
      campos: ['objecao', 'momento', 'origem', 'fontes', 'guiao_relacionado', 'ativo', 'ordem'],
    },
    { chave: 'resposta', titulo: 'Resposta', campos: ['resposta', 'passos', 'caminhos'] },
    {
      chave: 'porque',
      titulo: 'Porque funciona e cuidados',
      campos: ['porque_funciona', 'nota', 'proximo_passo', 'cuidado'],
    },
  ],
  rotulos: {
    objecao: 'O que o cliente diz',
    momento: 'Momento',
    origem: 'Origem',
    fontes: 'Fontes (gravações)',
    guiao_relacionado: 'Guião relacionado',
    ativo: 'Ativa',
    ordem: 'Ordem na lista',
    resposta: 'Resposta',
    passos: 'Passos seguintes',
    caminhos: 'Caminhos por causa',
    porque_funciona: 'Porque funciona',
    nota: 'Nota',
    proximo_passo: 'Próximo passo',
    cuidado: 'Cuidado',
  },
}

export const ECRA_REUNIAO: DefinicaoEcra = {
  modulo: 'reunioes_angariacao',
  nome: 'Apoio à Angariação: reuniões',
  padrao: [
    { chave: 'reuniao', titulo: 'Reunião', campos: ['oportunidade', 'data', 'imovel', 'participantes'] },
    { chave: 'checklist', titulo: 'Checklist', campos: ['checklist'] },
    { chave: 'servicos', titulo: 'Serviços apresentados', campos: ['servicos'] },
    {
      chave: 'resultado',
      titulo: 'Resultado',
      campos: ['regime_pretendido', 'objecoes', 'causa', 'resultado', 'angariacao', 'observacoes'],
    },
  ],
  rotulos: {
    oportunidade: 'Oportunidade',
    data: 'Data e hora',
    imovel: 'Imóvel',
    participantes: 'Participantes',
    checklist: 'Checklist da reunião',
    servicos: 'Serviços apresentados',
    regime_pretendido: 'Regime pretendido pelo proprietário',
    objecoes: 'Objeções ouvidas',
    causa: 'Causa',
    resultado: 'Resultado',
    angariacao: 'CMI',
    observacoes: 'Observações',
  },
}
