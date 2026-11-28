import { notificacoesApi } from './api'

/** Web Push: o navegador pede autorização; o CRM guarda a «morada» deste aparelho para lhe enviar notificações. */
export const pushSuportado = () =>
  typeof window !== 'undefined' && 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

function chaveParaBytes(b64: string): Uint8Array<ArrayBuffer> {
  const base = (b64 + '='.repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/')
  const bin = atob(base)
  const out = new Uint8Array(new ArrayBuffer(bin.length))
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i)
  return out
}

const b64 = (buf: ArrayBuffer | null) =>
  buf
    ? btoa(String.fromCharCode(...new Uint8Array(buf)))
        .replace(/\+/g, '-')
        .replace(/\//g, '_')
        .replace(/=+$/, '')
    : ''

function nomeAparelho() {
  const ua = navigator.userAgent
  const sistema = /Android/i.test(ua)
    ? 'Android'
    : /iPhone|iPad/i.test(ua)
      ? 'iPhone/iPad'
      : /Mac/i.test(ua)
        ? 'Mac'
        : /Windows/i.test(ua)
          ? 'Windows'
          : 'Outro'
  const nav = /Edg\//.test(ua)
    ? 'Edge'
    : /Chrome\//.test(ua)
      ? 'Chrome'
      : /Firefox\//.test(ua)
        ? 'Firefox'
        : /Safari\//.test(ua)
          ? 'Safari'
          : 'Navegador'
  return `${nav} · ${sistema}`
}

export async function ativarNesteAparelho(): Promise<void> {
  if (!pushSuportado()) throw new Error('Este navegador não suporta notificações.')
  const autorizacao = await Notification.requestPermission()
  if (autorizacao !== 'granted') throw new Error('As notificações não foram autorizadas neste navegador.')
  const reg = await navigator.serviceWorker.ready
  const { publica } = await notificacoesApi.chavePush()
  const sub =
    (await reg.pushManager.getSubscription()) ??
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: chaveParaBytes(publica) }))
  await notificacoesApi.subscrever({
    endpoint: sub.endpoint,
    p256dh: b64(sub.getKey('p256dh')),
    auth: b64(sub.getKey('auth')),
    aparelho: nomeAparelho(),
  })
}
