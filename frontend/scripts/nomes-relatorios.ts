// Gera backend/apps/relatorios/nomes.json com os nomes dos campos de cada ecrã (D-58).
import { writeFileSync } from 'node:fs'

import { nomesRelatorios } from '../src/modulos/configuracoes/nomesRelatorios'

writeFileSync(
  new URL('../../backend/apps/relatorios/nomes.json', import.meta.url),
  JSON.stringify(nomesRelatorios(), null, 1) + '\n',
)
