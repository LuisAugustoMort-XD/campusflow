import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import Campo from '../components/Campo'
import { MensagemErro } from '../components/Estados'
import { Marca } from '../components/Layout'
import { useAuth } from '../context/AuthContext'

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function CartaoAcesso({ subtitulo, children, rodape }) {
  return (
    <main className="acesso" id="conteudo">
      <div className="cartao-acesso">
        <h1 className="sr-only">CampusFlow</h1>
        <Marca grande />
        <p className="sub">{subtitulo}</p>
        {children}
        <p className="rodape-acesso">{rodape}</p>
      </div>
    </main>
  )
}

export function Entrar() {
  const { usuario, entrar } = useAuth()
  const navegar = useNavigate()
  const local = useLocation()
  const [dados, setDados] = useState({ email: '', senha: '' })
  const [erros, setErros] = useState({})
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)

  // Enquanto o envio está em andamento, quem navega é o próprio formulário (preserva destino e aviso).
  if (usuario && !enviando) return <Navigate to="/" replace />

  async function enviar(ev) {
    ev.preventDefault()
    const e = {}
    if (!EMAIL.test(dados.email)) e.email = 'Informe um e-mail válido.'
    if (!dados.senha) e.senha = 'Informe a senha.'
    setErros(e)
    setErro(null)
    if (Object.keys(e).length) return
    setEnviando(true)
    try {
      await entrar(dados.email, dados.senha)
      navegar(local.state?.de || '/', { replace: true })
    } catch (err) {
      setErro(err)
      setEnviando(false) // em caso de sucesso fica "enviando" até a troca de página
    }
  }

  return (
    <CartaoAcesso
      subtitulo="Organize os trabalhos em grupo num só lugar."
      rodape={<>Ainda não tem conta? <Link to="/cadastro">Cadastre-se como aluno</Link></>}
    >
      <form onSubmit={enviar} noValidate>
        <MensagemErro erro={erro} />
        <Campo label="E-mail institucional" type="email" autoComplete="email" value={dados.email}
               onChange={(e) => setDados({ ...dados, email: e.target.value })} erro={erros.email} required />
        <Campo label="Senha" type="password" autoComplete="current-password" value={dados.senha}
               onChange={(e) => setDados({ ...dados, senha: e.target.value })} erro={erros.senha} required />
        <button className="btn largo" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</button>
      </form>
    </CartaoAcesso>
  )
}

export function Cadastro() {
  const { usuario, entrar } = useAuth()
  const navegar = useNavigate()
  const [dados, setDados] = useState({ nome: '', email: '', senha: '', confirmacao: '' })
  const [erros, setErros] = useState({})
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)

  // Enquanto o envio está em andamento, quem navega é o próprio formulário (preserva destino e aviso).
  if (usuario && !enviando) return <Navigate to="/" replace />
  const mudar = (c) => (e) => setDados({ ...dados, [c]: e.target.value })

  async function enviar(ev) {
    ev.preventDefault()
    const e = {}
    if (dados.nome.trim().length < 3) e.nome = 'Informe seu nome completo.'
    if (!EMAIL.test(dados.email)) e.email = 'Informe um e-mail válido.'
    if (dados.senha.length < 8) e.senha = 'A senha precisa ter pelo menos 8 caracteres.'
    else if (/^\d+$/.test(dados.senha) || /^[a-zA-Z]+$/.test(dados.senha)) e.senha = 'Use letras e números.'
    if (dados.confirmacao !== dados.senha) e.confirmacao = 'As senhas não conferem.'
    setErros(e)
    setErro(null)
    if (Object.keys(e).length) return
    setEnviando(true)
    try {
      await api.post('/auth/registro', { nome: dados.nome, email: dados.email, senha: dados.senha })
      await entrar(dados.email, dados.senha)
      navegar('/', { replace: true, state: { aviso: 'Conta criada. Bem-vindo(a) ao CampusFlow!' } })
    } catch (err) {
      if (err.campos && Object.keys(err.campos).length) setErros(err.campos)
      else setErro(err)
      setEnviando(false)
    }
  }

  return (
    <CartaoAcesso
      subtitulo="Crie sua conta de aluno. Professores são cadastrados pela coordenação."
      rodape={<>Já tem conta? <Link to="/entrar">Entrar</Link></>}
    >
      <form onSubmit={enviar} noValidate>
        <MensagemErro erro={erro} />
        <Campo label="Nome completo" autoComplete="name" value={dados.nome} onChange={mudar('nome')} erro={erros.nome} required />
        <Campo label="E-mail institucional" type="email" autoComplete="email" value={dados.email} onChange={mudar('email')} erro={erros.email} required />
        <Campo label="Senha" type="password" autoComplete="new-password" value={dados.senha} onChange={mudar('senha')}
               erro={erros.senha} dica="Mínimo de 8 caracteres, com letras e números." required />
        <Campo label="Confirme a senha" type="password" autoComplete="new-password" value={dados.confirmacao}
               onChange={mudar('confirmacao')} erro={erros.confirmacao} required />
        <button className="btn largo" disabled={enviando}>{enviando ? 'Criando conta…' : 'Criar conta'}</button>
      </form>
    </CartaoAcesso>
  )
}
