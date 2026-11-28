import type { DefinicaoEcra } from '../../componentes/disposicao'

/** Disposição de origem de um envio de email (D-43). */
export const ECRA_ENVIO: DefinicaoEcra = {
  modulo: 'comunicacao',
  nome: 'Comunicação (envios de email)',
  padrao: [
    { chave: 'destino', titulo: 'Para quem', campos: ['tipo', 'entidade', 'plano', 'fundamento'] },
    { chave: 'mensagem', titulo: 'Mensagem', campos: ['remetente', 'assunto', 'corpo'] },
    { chave: 'controlo', titulo: 'Estado e autorização', campos: ['estado', 'responsavel', 'autorizacao'] },
  ],
  rotulos: {
    tipo: 'Tipo',
    entidade: 'Entidade',
    plano: 'Plano de Marketing de Entidades',
    fundamento: 'Fundamento (RGPD)',
    remetente: 'Remetente',
    assunto: 'Assunto',
    corpo: 'Mensagem',
    estado: 'Estado',
    responsavel: 'Preparado por',
    autorizacao: 'Autorização',
  },
}
