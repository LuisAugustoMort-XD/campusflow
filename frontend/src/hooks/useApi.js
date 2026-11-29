import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Busca dados da API e expõe os três estados que toda tela precisa tratar:
 * carregando, erro e dados (que podem vir vazios).
 */
export function useApi(buscar, deps = []) {
  const [dados, setDados] = useState(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)
  const ultima = useRef(0)

  const recarregar = useCallback(async () => {
    const id = ++ultima.current
    setCarregando(true)
    setErro(null)
    try {
      const r = await buscar()
      if (id === ultima.current) setDados(r)
    } catch (e) {
      if (id === ultima.current) setErro(e)
    } finally {
      if (id === ultima.current) setCarregando(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  useEffect(() => {
    recarregar()
  }, [recarregar])

  return { dados, setDados, carregando, erro, recarregar }
}
