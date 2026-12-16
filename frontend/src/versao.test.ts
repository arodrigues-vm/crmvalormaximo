import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

import { VERSAO } from './versao'

describe('Versão do CRM', () => {
  it('tem o formato ano.mês.dia-número', () => {
    expect(VERSAO).toMatch(/^20\d\d\.(0[1-9]|1[0-2])\.(0[1-9]|[12]\d|3[01])-\d+$/)
  })

  it('está registada no topo de documentacao/VERSOES.md', () => {
    const texto = readFileSync(resolve(__dirname, '../../documentacao/VERSOES.md'), 'utf8')
    const primeira = texto.split('\n').find((l) => /^\| 20\d\d\./.test(l))
    expect(primeira?.startsWith(`| ${VERSAO} |`)).toBe(true)
  })
})
