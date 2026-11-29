import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, token } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null)
  const [carregando, setCarregando] = useState(Boolean(token.obter()))

  // Ao abrir o app, valida o token salvo buscando o usuário.
  useEffect(() => {
    if (!token.obter()) return
    api
      .get('/auth/me')
      .then(setUsuario)
      .catch(() => token.limpar())
      .finally(() => setCarregando(false))
  }, [])

  useEffect(() => {
    const expirou = () => setUsuario(null)
    window.addEventListener('campusflow:sessao-expirada', expirou)
    return () => window.removeEventListener('campusflow:sessao-expirada', expirou)
  }, [])

  const entrar = useCallback(async (email, senha) => {
    const r = await api.post('/auth/login', { email, senha })
    token.salvar(r.access_token)
    setUsuario(r.usuario)
    return r.usuario
  }, [])

  const sair = useCallback(() => {
    token.limpar()
    setUsuario(null)
  }, [])

  const valor = useMemo(
    () => ({ usuario, carregando, entrar, sair, setUsuario }),
    [usuario, carregando, entrar, sair],
  )
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>
}

export function useAuth() {
  return useContext(AuthContext)
}
