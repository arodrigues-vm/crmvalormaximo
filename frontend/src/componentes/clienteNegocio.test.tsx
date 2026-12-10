import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ClienteNegocio } from './ClienteNegocio'

describe('Cliente de visitas, propostas e transações (D-77)', () => {
  it('da Equipa: ligação à ficha; de fora: só o nome, com a origem', () => {
    render(
      <MemoryRouter>
        <p data-testid="equipa">
          <ClienteNegocio entidade={3} nome="Bruno Ensaio" />
        </p>
        <p data-testid="fora">
          <ClienteNegocio entidade={null} nome="Sr. Costa" origem="Externo" />
        </p>
        <p data-testid="sem-acesso">
          <ClienteNegocio entidade={4} nome={null} />
        </p>
      </MemoryRouter>,
    )
    expect(screen.getByRole('link', { name: 'Bruno Ensaio' })).toHaveAttribute('href', '/entidades/3')
    expect(screen.getByTestId('fora')).toHaveTextContent('Sr. Costa (Externo — sem ficha em Entidades)')
    expect(screen.getByTestId('fora').querySelector('a')).toBeNull()
    expect(screen.getByTestId('sem-acesso')).toHaveTextContent('Entidade a que não tem acesso')
  })
})
