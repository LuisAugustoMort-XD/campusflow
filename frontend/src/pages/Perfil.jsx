import { useState } from 'react'
import { api } from '../api/client'
import Campo from '../components/Campo'
import { MensagemErro } from '../components/Estados'
import { useAuth } from '../context/AuthContext'
import { PAPEIS } from '../util'

export default function Perfil() {
  const { usuario, setUsuario } = useAuth()
  const [dados, setDados] = useState({ nome: usuario.nome, senha_atual: '', nova_senha: '' })
  const [erros, setErros] = useState({})
  const [erro, setErro] = useState(null)
  const [ok, setOk] = useState(false)
  const mudar = (c) => (e) => setDados({ ...dados, [c]: e.target.value })

  async function enviar(ev) {
    ev.preventDefault()
    const e = {}
    if (dados.nome.trim().length < 3) e.nome = 'Informe seu nome completo.'
    if (dados.nova_senha && dados.nova_senha.length < 8) e.nova_senha = 'Mínimo de 8 caracteres.'
    if (dados.nova_senha && !dados.senha_atual) e.senha_atual = 'Informe a senha atual.'
    setErros(e)
    setErro(null)
    setOk(false)
    if (Object.keys(e).length) return
    try {
      const corpo = { nome: dados.nome }
      if (dados.nova_senha) Object.assign(corpo, { senha_atual: dados.senha_atual, nova_senha: dados.nova_senha })
      setUsuario(await api.put('/auth/me', corpo))
      setDados((d) => ({ ...d, senha_atual: '', nova_senha: '' }))
      setOk(true)
    } catch (err) {
      if (Object.keys(err.campos || {}).length) setErros(err.campos)
      else setErro(err)
    }
  }

  return (
    <div className="formulario">
      <h1>Meu perfil</h1>
      <p className="meta">{usuario.email} · {PAPEIS[usuario.papel]}</p>
      <div aria-live="polite">{ok && <div className="alerta alerta-sucesso">Perfil atualizado.</div>}</div>
      <MensagemErro erro={erro} />
      <form onSubmit={enviar} noValidate>
        <Campo label="Nome" value={dados.nome} onChange={mudar('nome')} erro={erros.nome} required />
        <fieldset className="grupo-campos">
          <legend>Trocar senha (opcional)</legend>
          <Campo label="Senha atual" type="password" autoComplete="current-password" value={dados.senha_atual}
                 onChange={mudar('senha_atual')} erro={erros.senha_atual} />
          <Campo label="Nova senha" type="password" autoComplete="new-password" value={dados.nova_senha}
                 onChange={mudar('nova_senha')} erro={erros.nova_senha} dica="Mínimo de 8 caracteres, com letras e números." />
        </fieldset>
        <button className="btn">Salvar</button>
      </form>
    </div>
  )
}
