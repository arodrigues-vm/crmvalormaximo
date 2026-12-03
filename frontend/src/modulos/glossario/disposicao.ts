import type { DefinicaoEcra } from '../../componentes/disposicao'
import { CAMPOS_TERMO, DESCRICAO, OBSERVACOES } from './api'

const c = (l: { campo: string }[]) => l.map((x) => x.campo)
const rot = (l: { campo: string; rotulo: string }[]) => Object.fromEntries(l.map((x) => [x.campo, x.rotulo]))

/** Disposição de origem do Glossário; o Administrador pode alterá-la (D-43). */
export const ECRA_GLOSSARIO: DefinicaoEcra = {
  modulo: 'glossario',
  nome: 'Glossário',
  padrao: [
    { chave: 'dados', titulo: 'Termo', campos: [...c(CAMPOS_TERMO), ...c(DESCRICAO)] },
    { chave: 'observacoes', titulo: 'Observações', campos: c(OBSERVACOES) },
  ],
  rotulos: { ...rot(CAMPOS_TERMO), ...rot(DESCRICAO), ...rot(OBSERVACOES) },
}
