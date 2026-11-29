import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import { useAuth } from './AuthContext'

// Convites pendentes do aluno: compartilhados entre o menu (contador) e o painel.
const ConvitesContext = createContext(null)

export function ConvitesProvider({ children }) {
  const { usuario } = useAuth()
  const [convites, setConvites] = useState([])
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState(null)

  const recarregar = useCallback(async () => {
    if (usuario?.papel !== 'ALUNO') {
      setConvites([])
      return
    }
    setCarregando(true)
    setErro(null)
    try {
      setConvites(await api.get('/convites/meus'))
    } catch (e) {
      setErro(e)
    } finally {
      setCarregando(false)
    }
  }, [usuario])

  useEffect(() => {
    recarregar()
  }, [recarregar])

  const responder = useCallback(
    async (id, acao) => {
      const r = await api.post(`/convites/${id}/${acao}`)
      setConvites((atual) => atual.filter((c) => c.id !== id))
      return r
    },
    [],
  )

  const valor = useMemo(
    () => ({ convites, carregando, erro, recarregar, responder }),
    [convites, carregando, erro, recarregar, responder],
  )
  return <ConvitesContext.Provider value={valor}>{children}</ConvitesContext.Provider>
}

export function useConvites() {
  return useContext(ConvitesContext)
}
