import { NavLink, Outlet } from 'react-router-dom'

export function Configuracoes() {
  return (
    <div className="pagina-lista">
      <div className="separadores" role="tablist" aria-label="Configurações">
        <NavLink to="/configuracoes/listas" role="tab">
          Listas de valores
        </NavLink>
        <NavLink to="/configuracoes/parametros" role="tab">
          Parâmetros
        </NavLink>
        <NavLink to="/configuracoes/disposicao" role="tab">
          Disposição dos ecrãs
        </NavLink>
        <NavLink to="/configuracoes/menu" role="tab">
          Menu lateral
        </NavLink>
        <NavLink to="/configuracoes/dashboard" role="tab">
          Dashboard por perfil
        </NavLink>
        <NavLink to="/configuracoes/modelos-tarefa" role="tab">
          Modelos de tarefas
        </NavLink>
        <NavLink to="/configuracoes/marketing-entidades" role="tab">
          Marketing de Entidades
        </NavLink>
        <NavLink to="/configuracoes/emails" role="tab">
          Emails e WhatsApp
        </NavLink>
        <NavLink to="/configuracoes/notificacoes" role="tab">
          Notificações
        </NavLink>
        <NavLink to="/configuracoes/automacoes" role="tab">
          Automações
        </NavLink>
        <NavLink to="/configuracoes/protecao-dados" role="tab">
          Proteção de dados
        </NavLink>
        <NavLink to="/configuracoes/codigos-postais" role="tab">
          Códigos postais
        </NavLink>
      </div>
      <Outlet />
    </div>
  )
}
