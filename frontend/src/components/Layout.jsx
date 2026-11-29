import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useConvites } from '../context/ConvitesContext'
import { PAPEIS } from '../util'

const MENUS = {
  ALUNO: [
    { to: '/', rotulo: 'Painel', fim: true },
    { to: '/trabalhos', rotulo: 'Trabalhos' },
    { to: '/minhas-tarefas', rotulo: 'Minhas tarefas' },
  ],
  PROFESSOR: [
    { to: '/', rotulo: 'Painel', fim: true },
    { to: '/trabalhos', rotulo: 'Trabalhos' },
  ],
  ADMIN: [
    { to: '/admin/disciplinas', rotulo: 'Disciplinas' },
    { to: '/admin/usuarios', rotulo: 'Usuários' },
  ],
}

export function Marca({ grande = false }) {
  return (
    <span className={grande ? 'marca grande' : 'marca'}>
      <svg aria-hidden="true" viewBox="0 0 28 16" width="28" height="16">
        <circle cx="8" cy="8" r="7" fill="#3fd0a8" />
        <circle cx="20" cy="8" r="7" fill="#f2c14e" />
      </svg>
      CampusFlow
    </span>
  )
}

/** Mensagem de sucesso enviada por outra tela via navigate(..., { state: { aviso } }). */
function Aviso() {
  const local = useLocation()
  const navegar = useNavigate()
  const aviso = local.state?.aviso
  useEffect(() => {
    if (!aviso) return
    const t = setTimeout(() => navegar(local.pathname + local.search, { replace: true, state: {} }), 5000)
    return () => clearTimeout(t)
  }, [aviso, local.pathname, local.search, navegar])
  return (
    <div aria-live="polite" className="regiao-aviso">
      {aviso && <div className="alerta alerta-sucesso">{aviso}</div>}
    </div>
  )
}

export default function Layout() {
  const { usuario, sair } = useAuth()
  const { convites } = useConvites()
  const [menuAberto, setMenuAberto] = useState(false)
  const local = useLocation()
  const navegar = useNavigate()

  useEffect(() => setMenuAberto(false), [local.pathname])

  const itens = MENUS[usuario.papel] ?? []

  return (
    <>
      <a href="#conteudo" className="pular">Pular para o conteúdo</a>
      <header className="topo">
        <div className="topo-in">
          <Link to="/" className="marca-link" aria-label="CampusFlow, página inicial">
            <Marca />
          </Link>
          <button
            type="button"
            className="menu-botao"
            aria-expanded={menuAberto}
            aria-controls="menu-principal"
            onClick={() => setMenuAberto((v) => !v)}
          >
            <span aria-hidden="true">☰</span> Menu
          </button>
          <nav id="menu-principal" className={menuAberto ? 'nav aberto' : 'nav'} aria-label="Principal">
            <ul>
              {itens.map((i) => (
                <li key={i.to}>
                  <NavLink to={i.to} end={i.fim}>{i.rotulo}</NavLink>
                </li>
              ))}
              {usuario.papel === 'ALUNO' && (
                <li>
                  <NavLink to="/trabalhos/novo" className="nav-destaque">+ Novo trabalho</NavLink>
                </li>
              )}
            </ul>
            <div className="usuario">
              {convites.length > 0 && (
                <Link to="/#convites" className="pilula alerta">
                  {convites.length} convite{convites.length > 1 ? 's' : ''}
                </Link>
              )}
              <NavLink to="/perfil" className="usuario-nome">
                {usuario.nome} <small>{PAPEIS[usuario.papel]}</small>
              </NavLink>
              <button
                type="button"
                className="link-claro"
                onClick={() => {
                  sair()
                  navegar('/entrar')
                }}
              >
                Sair
              </button>
            </div>
          </nav>
        </div>
      </header>
      <main id="conteudo" className="conteudo" tabIndex={-1}>
        <Aviso />
        <Outlet />
      </main>
      <footer className="rodape">CampusFlow · organização de trabalhos acadêmicos em grupo</footer>
    </>
  )
}
