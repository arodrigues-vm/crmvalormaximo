import { NavLink, Outlet } from 'react-router-dom'

/** Apoio à Angariação (D-60): biblioteca de guiões e objeções, checklist da reunião, treino e método. */
export function ApoioAngariacao() {
  return (
    <div className="pagina-lista apoio-angariacao">
      <div className="separadores" role="tablist" aria-label="Apoio à Angariação">
        <NavLink to="/angariacao/guioes" role="tab">
          Guiões
        </NavLink>
        <NavLink to="/angariacao/objecoes" role="tab">
          Objeções
        </NavLink>
        <NavLink to="/angariacao/reuniao" role="tab">
          Reunião
        </NavLink>
        <NavLink to="/angariacao/treino" role="tab">
          Treino
        </NavLink>
        <NavLink to="/angariacao/metodo" role="tab">
          Método
        </NavLink>
        <NavLink to="/angariacao/sugestoes" role="tab">
          Sugestões
        </NavLink>
        <NavLink to="/angariacao/estatisticas" role="tab">
          Estatísticas
        </NavLink>
      </div>
      <Outlet />
    </div>
  )
}
