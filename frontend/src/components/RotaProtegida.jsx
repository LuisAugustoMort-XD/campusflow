import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Carregando } from './Estados'

/**
 * Protege rotas no front-end. A segurança de verdade está na API (401/403):
 * isto só evita mostrar telas que o usuário não pode usar.
 */
export default function RotaProtegida({ papeis }) {
  const { usuario, carregando } = useAuth()
  const local = useLocation()
  if (carregando) return <Carregando texto="Verificando sessão…" />
  if (!usuario) return <Navigate to="/entrar" replace state={{ de: local.pathname }} />
  if (papeis && !papeis.includes(usuario.papel)) return <Navigate to="/" replace />
  return <Outlet />
}
