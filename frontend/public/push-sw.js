/* Notificações do CRM no aparelho (Web Push, D-59). Carregado pelo service worker da aplicação. */
self.addEventListener('push', (evento) => {
  let dados = {}
  try {
    dados = evento.data ? evento.data.json() : {}
  } catch {
    dados = { titulo: 'CRM Valor Máximo', texto: evento.data ? evento.data.text() : '' }
  }
  evento.waitUntil(
    self.registration.showNotification(dados.titulo || 'CRM Valor Máximo', {
      body: dados.texto || '',
      icon: '/marca/icone-192.png',
      badge: '/marca/icone-64.png',
      data: { caminho: dados.caminho || '/' },
      lang: 'pt-PT',
    }),
  )
})

self.addEventListener('notificationclick', (evento) => {
  evento.notification.close()
  const destino = new URL(evento.notification.data?.caminho || '/', self.location.origin).href
  evento.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((janelas) => {
      for (const j of janelas) {
        if (j.url.startsWith(self.location.origin) && 'navigate' in j)
          return j.navigate(destino).then((x) => x?.focus())
      }
      return self.clients.openWindow(destino)
    }),
  )
})
