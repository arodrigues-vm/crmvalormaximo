import { pedido } from '../api/cliente'
import { GRUPOS, type GrupoModulos, type Modulo } from './modulos'

/** Menu lateral configurado pelo Administrador (D-44). Sem configuração = menu de origem. */
export interface EstruturaMenu {
  grupos: { nome: string; modulos: string[] }[]
  ocultos: string[]
  nomes: Record<string, string>
}

export const menuApi = {
  obter: () => pedido<{ estrutura: EstruturaMenu | null }>('/api/menu-lateral/'),
  gravar: (estrutura: EstruturaMenu) =>
    pedido<{ estrutura: EstruturaMenu | null }>('/api/menu-lateral/', { method: 'PUT', json: { estrutura } }),
  repor: () => pedido<{ estrutura: null }>('/api/menu-lateral/', { method: 'DELETE' }),
}

/** A estrutura de origem, no mesmo formato da configurável. */
export function estruturaDeOrigem(): EstruturaMenu {
  return {
    grupos: GRUPOS.map((g) => ({ nome: g.nome, modulos: g.modulos.map((m) => m.chave) })),
    ocultos: [],
    nomes: {},
  }
}

/** Aplica a configuração aos módulos conhecidos. Os módulos que a configuração não refere (por exemplo, módulos
 * novos acrescentados depois) aparecem no seu grupo de origem, para nunca desaparecerem sem querer. */
export function aplicarMenu(e: EstruturaMenu | null | undefined): GrupoModulos[] {
  if (!e) return GRUPOS
  const porChave = new Map<string, { modulo: Modulo; grupo: string }>()
  GRUPOS.forEach((g) => g.modulos.forEach((m) => porChave.set(m.chave, { modulo: m, grupo: g.nome })))
  const ocultos = new Set(e.ocultos.filter((c) => c !== 'configuracoes'))
  const nome = (m: Modulo): Modulo => (e.nomes[m.chave] ? { ...m, nome: e.nomes[m.chave] } : m)
  const colocados = new Set<string>()
  const grupos: GrupoModulos[] = e.grupos.map((g) => ({
    nome: g.nome,
    modulos: g.modulos
      .filter((c) => porChave.has(c) && !colocados.has(c))
      .map((c) => {
        colocados.add(c)
        return porChave.get(c)!.modulo
      })
      .filter((m) => !ocultos.has(m.chave))
      .map(nome),
  }))
  for (const [chave, { modulo, grupo }] of porChave) {
    if (colocados.has(chave) || ocultos.has(chave)) continue
    let alvo = grupos.find((g) => g.nome === grupo)
    if (!alvo) {
      alvo = { nome: grupo, modulos: [] }
      grupos.push(alvo)
    }
    alvo.modulos.push(nome(modulo))
  }
  return grupos
}
