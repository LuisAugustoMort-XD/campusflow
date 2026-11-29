import { useState } from 'react'
import { api } from '../../api/client'
import Campo from '../../components/Campo'
import { Conteudo, MensagemErro } from '../../components/Estados'
import { Pilula } from '../../components/Indicadores'
import Paginacao from '../../components/Paginacao'
import { useAuth } from '../../context/AuthContext'
import { useApi } from '../../hooks/useApi'
import { PAPEIS } from '../../util'

function NovoUsuario({ aoCriar, aoCancelar }) {
  const [dados, setDados] = useState({ nome: '', email: '', senha: '', papel: 'PROFESSOR' })
  const [erros, setErros] = useState({})
  const [erro, setErro] = useState(null)
  const mudar = (c) => (e) => setDados({ ...dados, [c]: e.target.value })

  async function enviar(ev) {
    ev.preventDefault()
    const e = {}
    if (dados.nome.trim().length < 3) e.nome = 'Informe o nome.'
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(dados.email)) e.email = 'E-mail inválido.'
    if (dados.senha.length < 8) e.senha = 'Mínimo de 8 caracteres.'
    setErros(e)
    setErro(null)
    if (Object.keys(e).length) return
    try {
      await aoCriar(dados)
    } catch (err) {
      if (Object.keys(err.campos || {}).length) setErros(err.campos)
      else setErro(err)
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      <MensagemErro erro={erro} />
      <div className="linha-campos">
        <Campo label="Nome" value={dados.nome} onChange={mudar('nome')} erro={erros.nome} required />
        <Campo label="E-mail" type="email" value={dados.email} onChange={mudar('email')} erro={erros.email} required />
      </div>
      <div className="linha-campos">
        <Campo label="Senha inicial" type="password" autoComplete="new-password" value={dados.senha} onChange={mudar('senha')}
               erro={erros.senha} dica="Letras e números" required />
        <Campo label="Perfil" como="select" value={dados.papel} onChange={mudar('papel')} erro={erros.papel}>
          {Object.entries(PAPEIS).map(([v, r]) => <option key={v} value={v}>{r}</option>)}
        </Campo>
      </div>
      <div className="acoes">
        <button className="btn btn-pequeno">Cadastrar</button>
        <button type="button" className="btn btn-pequeno btn-fantasma" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}

export default function AdminUsuarios() {
  const { usuario: eu } = useAuth()
  const [busca, setBusca] = useState('')
  const [papel, setPapel] = useState('')
  const [pagina, setPagina] = useState(1)
  const [criando, setCriando] = useState(false)
  const [erro, setErro] = useState(null)
  const [aviso, setAviso] = useState(null)
  const estado = useApi(() => api.get('/usuarios', { busca, papel, pagina, tamanho: 10 }), [busca, papel, pagina])

  async function alternarAtivo(u) {
    setErro(null)
    try {
      await api.patch(`/usuarios/${u.id}`, { ativo: !u.ativo })
      setAviso(`${u.nome} foi ${u.ativo ? 'desativado(a)' : 'reativado(a)'}.`)
      estado.recarregar()
    } catch (e) {
      setErro(e)
    }
  }

  return (
    <>
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">Administração</p>
          <h1>Usuários</h1>
        </div>
        <button type="button" className="btn" onClick={() => setCriando(true)}>+ Novo usuário</button>
      </div>
      <div aria-live="polite">{aviso && <div className="alerta alerta-sucesso">{aviso}</div>}</div>
      <MensagemErro erro={erro} />
      {criando && (
        <section className="bloco">
          <h2>Novo usuário</h2>
          <NovoUsuario
            aoCancelar={() => setCriando(false)}
            aoCriar={async (d) => {
              const u = await api.post('/usuarios', d)
              setCriando(false)
              setAviso(`${u.nome} cadastrado(a) como ${PAPEIS[u.papel].toLowerCase()}.`)
              estado.recarregar()
            }}
          />
        </section>
      )}
      <div className="filtros-barra">
        <div className="campo campo-busca">
          <label htmlFor="busca-usu">Buscar por nome ou e-mail</label>
          <input id="busca-usu" type="search" value={busca} onChange={(e) => { setBusca(e.target.value); setPagina(1) }} />
        </div>
        <div className="campo">
          <label htmlFor="filtro-papel">Perfil</label>
          <select id="filtro-papel" value={papel} onChange={(e) => { setPapel(e.target.value); setPagina(1) }}>
            <option value="">Todos</option>
            {Object.entries(PAPEIS).map(([v, r]) => <option key={v} value={v}>{r}</option>)}
          </select>
        </div>
      </div>
      <section className="bloco">
        <Conteudo estado={estado} vazio={estado.dados?.itens.length === 0} tituloVazio="Nenhum usuário encontrado.">
          <table className="tabela tabela-responsiva">
            <thead>
              <tr><th scope="col">Nome</th><th scope="col">E-mail</th><th scope="col">Perfil</th><th scope="col">Situação</th></tr>
            </thead>
            <tbody>
              {estado.dados?.itens.map((u) => (
                <tr key={u.id} className={u.ativo ? '' : 'inativo'}>
                  <td data-rotulo="Nome"><strong>{u.nome}</strong></td>
                  <td data-rotulo="E-mail">{u.email}</td>
                  <td data-rotulo="Perfil"><Pilula tipo={u.papel === 'PROFESSOR' ? 'prof' : ''}>{PAPEIS[u.papel]}</Pilula></td>
                  <td data-rotulo="Situação">
                    {u.id === eu.id ? <span className="meta">Você</span> : (
                      <button type="button" className={u.ativo ? 'link perigo' : 'link'} onClick={() => alternarAtivo(u)}>
                        {u.ativo ? 'Desativar' : 'Reativar'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <Paginacao pagina={estado.dados?.pagina} totalPaginas={estado.dados?.total_paginas} total={estado.dados?.total} aoMudar={setPagina} />
        </Conteudo>
      </section>
    </>
  )
}
