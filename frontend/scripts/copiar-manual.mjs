// Copia o manual (documentacao/manual) para public/manual, para a aplicação o mostrar em /ajuda.
// Corre antes de `npm run dev` e de `npm run build`. Se a pasta do manual não existir (ex.: dentro do Docker,
// onde o instalador já a copiou), não faz nada.
import { cpSync, existsSync, rmSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const aqui = dirname(fileURLToPath(import.meta.url))
const origem = resolve(aqui, '../../documentacao/manual')
const destino = resolve(aqui, '../public/manual')

if (existsSync(origem)) {
  rmSync(destino, { recursive: true, force: true })
  cpSync(origem, destino, { recursive: true })
  console.log('Manual copiado para public/manual.')
} else {
  console.log('Pasta do manual não encontrada; mantém-se o que estiver em public/manual.')
}
