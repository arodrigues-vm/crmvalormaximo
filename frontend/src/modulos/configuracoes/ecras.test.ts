import { describe, expect, it } from 'vitest'

import { ECRAS } from './ecras'

describe('Ecrãs com disposição configurável (D-43)', () => {
  it('cada ecrã tem identificador único, campos sem repetições e todos com nome', () => {
    expect(new Set(ECRAS.map((e) => e.modulo)).size).toBe(ECRAS.length)
    for (const e of ECRAS) {
      const campos = e.padrao.flatMap((b) => b.campos)
      expect(new Set(campos).size, e.modulo).toBe(campos.length)
      expect(new Set(e.padrao.map((b) => b.chave)).size, e.modulo).toBe(e.padrao.length)
      for (const c of campos) expect(e.rotulos[c], `${e.modulo}.${c}`).toBeTruthy()
    }
  })
})

describe('Nomes dos campos nos relatórios (D-58)', () => {
  it('o ficheiro do servidor está igual aos nomes dos ecrãs (npm run nomes-relatorios)', async () => {
    const { nomesRelatorios } = await import('./nomesRelatorios')
    // Lido do disco: o ficheiro está fora da pasta do ecrã (não existe na compilação do Docker, só no repositório),
    // por isso não pode ser uma importação que o TypeScript verifica ao compilar.
    const { readFileSync } = await import('node:fs')
    const caminho = `${process.cwd()}/../backend/apps/relatorios/nomes.json`
    const ficheiro = JSON.parse(readFileSync(caminho, 'utf8'))
    expect(ficheiro).toEqual(nomesRelatorios())
  })
})
