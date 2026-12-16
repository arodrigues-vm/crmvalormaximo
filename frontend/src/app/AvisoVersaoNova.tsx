import { useQuery } from '@tanstack/react-query'

import { VERSAO } from '../versao'

/** Versão instalada no servidor (ficheiro /versao.json, criado na compilação); null se não se souber. */
async function versaoDoServidor(): Promise<string | null> {
  try {
    const r = await fetch(`/versao.json?t=${Date.now()}`, { cache: 'no-store' })
    if (!r.ok) return null
    const d: unknown = await r.json()
    const v = (d as { versao?: unknown } | null)?.versao
    return typeof v === 'string' ? v : null
  } catch {
    return null // em desenvolvimento não existe; sem ligação também não
  }
}

/**
 * Pede ao navegador os ficheiros da versão nova (a aplicação guarda-os para poder ser instalada, D-07) e
 * recarrega quando estiverem prontos (no máximo 8 s de espera).
 */
async function atualizar() {
  try {
    const sw = navigator.serviceWorker
    const reg = await sw?.getRegistration()
    if (sw && reg) {
      const mudou = new Promise<void>((ok) => {
        sw.addEventListener('controllerchange', () => ok(), { once: true })
        setTimeout(ok, 8000)
      })
      await reg.update()
      if (reg.installing || reg.waiting) await mudou
    }
  } catch {
    // sem service worker: basta recarregar
  }
  window.location.reload()
}

/**
 * Avisa quando o servidor já tem uma versão mais recente do que a que está aberta neste ecrã (o navegador pode
 * continuar a mostrar a anterior até recarregar). Verifica ao abrir, ao voltar ao separador e a cada 5 minutos.
 */
export function AvisoVersaoNova() {
  const { data } = useQuery({
    queryKey: ['versao-servidor'],
    queryFn: versaoDoServidor,
    refetchInterval: 5 * 60_000,
    refetchOnWindowFocus: true,
    retry: false,
  })
  if (!data || data === VERSAO) return null
  return (
    <div className="aviso-versao" role="status">
      <span>
        Há uma versão nova do CRM (<strong>{data}</strong>). Este ecrã ainda está na versão {VERSAO}.
      </span>
      <button type="button" className="botao-principal" onClick={() => void atualizar()}>
        Atualizar agora
      </button>
    </div>
  )
}
