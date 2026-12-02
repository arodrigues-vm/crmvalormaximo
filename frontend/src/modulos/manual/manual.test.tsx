import { fireEvent, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { desenhar, json, simularApi, UTILIZADOR_CONSULTOR } from '../../test/utilitarios'
import { ancora, converterManual } from './converter'

afterEach(() => vi.restoreAllMocks())

const texto = (corpo: string, status = 200) =>
  new Response(corpo, { status, headers: { 'Content-Type': 'text/markdown' } })

describe('converterManual', () => {
  it('aponta ligações e imagens para dentro da aplicação e retira código perigoso', () => {
    const html = converterManual(
      '# Título\n\n## 17.7 WhatsApp\n\n[Imóveis](04-imoveis.md) · [secção](17-comunicacao.md#177-whatsapp) · ' +
        '[índice](README.md) · [externo](https://exemplo.pt)\n\n![Lista](imagens/10-lista.png)\n\n' +
        '<script>alert(1)</script><img src="x" onerror="alert(2)">',
    )
    const d = new DOMParser().parseFromString(html, 'text/html')
    expect(d.querySelector('a[href="/ajuda/04-imoveis"]')).not.toBeNull()
    expect(d.querySelector('a[href="/ajuda/17-comunicacao#177-whatsapp"]')).not.toBeNull()
    expect(d.querySelector('a[href="/ajuda"]')).not.toBeNull()
    expect(d.querySelector('a[href="https://exemplo.pt"]')?.getAttribute('target')).toBe('_blank')
    expect(d.querySelector('img[src="/manual/imagens/10-lista.png"]')).not.toBeNull()
    expect(d.getElementById('177-whatsapp')).not.toBeNull()
    expect(html).not.toContain('<script')
    expect(html).not.toContain('onerror')
  })

  it('cria âncoras ao estilo do GitHub', () => {
    expect(ancora('19.5 Ficha do imóvel em PDF')).toBe('195-ficha-do-imóvel-em-pdf')
  })
})

describe('Manual na aplicação', () => {
  it('mostra o índice e abre um capítulo pela ligação', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR_CONSULTOR),
      '/manual/README.md': () => texto('# Manual de Utilizador\n\n- [Capítulo das Entidades](03-entidades.md)'),
      '/manual/03-entidades.md': () => texto('# 3. Entidades\n\nComo criar uma entidade.'),
    })
    desenhar('/ajuda')
    expect(await screen.findByRole('heading', { name: 'Manual de Utilizador' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('link', { name: 'Capítulo das Entidades' }))
    expect(await screen.findByText('Como criar uma entidade.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: '← Índice do manual' })).toHaveAttribute('href', '/ajuda')
  })

  it('avisa quando o capítulo não existe (o servidor devolve a página da aplicação)', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR_CONSULTOR),
      '/manual/99-nada.md': () => texto('<!doctype html><html></html>'),
    })
    desenhar('/ajuda/99-nada')
    expect(await screen.findByText('Este capítulo do manual não está disponível.')).toBeInTheDocument()
  })

  it('o botão «?» do cabeçalho abre o manual', async () => {
    simularApi({
      '/api/auth/eu/': () => json(UTILIZADOR_CONSULTOR),
      '/manual/README.md': () => texto('# Manual de Utilizador'),
    })
    desenhar('/entidades')
    fireEvent.click(await screen.findByRole('link', { name: 'Manual', description: '' }))
    expect(await screen.findByRole('heading', { name: 'Manual de Utilizador' })).toBeInTheDocument()
  })
})
