import { ECRAS } from './ecras'

/** Nomes dos campos de cada ecrã, para os relatórios gerados no servidor (D-58). O ficheiro
 * `backend/apps/relatorios/nomes.json` é gerado a partir daqui: `npm run nomes-relatorios`. */
export function nomesRelatorios(): Record<string, Record<string, string>> {
  const ordenado = <T>(o: Record<string, T>) =>
    Object.fromEntries(Object.entries(o).sort(([a], [b]) => a.localeCompare(b)))
  // Nos ficheiros não faz sentido a nota «(só na consulta)», que só serve para os formulários.
  const limpar = (r: Record<string, string>) =>
    Object.fromEntries(Object.entries(r).map(([k, v]) => [k, v.replace(/\s*\(só na consulta\)/i, '')]))
  return ordenado(Object.fromEntries(ECRAS.map((e) => [e.modulo, ordenado(limpar(e.rotulos))])))
}
