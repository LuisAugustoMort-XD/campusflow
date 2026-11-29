import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import CardTrabalho from '../components/CardTrabalho'
import { Carregando, Conteudo, MensagemErro } from '../components/Estados'
import { StatusBadge } from '../components/Indicadores'
import { useAuth } from '../context/AuthContext'
import { useConvites } from '../context/ConvitesContext'
import { useApi } from '../hooks/useApi'
import { formatarData } from '../util'

export default function Painel() {
  const { usuario } = useAuth()
  if (usuario.papel === 'ADMIN') return <Navigate to="/admin/disciplinas" replace />
  if (usuario.papel === 'PROFESSOR') return <PainelProfessor />
  return <PainelAluno />
}

function Convites() {
  const { convites, carregando, erro, recarregar, responder } = useConvites()
  const [erroAcao, setErroAcao] = useState(null)
  const [ocupado, setOcupado] = useState(null)
  const navegar = useNavigate()

  async function agir(c, acao) {
    setErroAcao(null)
    setOcupado(c.id)
    try {
      const r = await responder(c.id, acao)
      if (acao === 'aceitar') navegar(`/trabalhos/${r.trabalho_id}`, { state: { aviso: `Você agora faz parte de “${c.trabalho.nome}”.` } })
    } catch (e) {
      setErroAcao(e)
    } finally {
      setOcupado(null)
    }
  }

  if (carregando && !convites.length) return null
  if (erro) return <MensagemErro erro={erro} aoTentarNovamente={recarregar} />
  if (!convites.length) return null
  return (
    <section id="convites" className="bloco destaque" aria-labelledby="titulo-convites">
      <h2 id="titulo-convites">Convites pendentes</h2>
      <MensagemErro erro={erroAcao} />
      <ul className="lista-simples">
        {convites.map((c) => (
          <li key={c.id} className="linha-convite">
            <div>
              <strong>{c.trabalho.nome}</strong>
              <span className="meta">{c.trabalho.disciplina.nome} · convidado por {c.convidado_por.nome}</span>
            </div>
            <div className="acoes">
              <button className="btn btn-pequeno" disabled={ocupado === c.id} onClick={() => agir(c, 'aceitar')}>Aceitar</button>
              <button className="btn btn-pequeno btn-fantasma" disabled={ocupado === c.id} onClick={() => agir(c, 'recusar')}>Recusar</button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function PainelAluno() {
  const { usuario } = useAuth()
  const trabalhos = useApi(() => api.get('/trabalhos', { tamanho: 6 }), [])
  const tarefas = useApi(() => api.get('/tarefas/minhas', { tamanho: 6 }), [])

  return (
    <>
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">Olá, {usuario.nome.split(' ')[0]}</p>
          <h1>Seu painel</h1>
        </div>
        <Link className="btn" to="/trabalhos/novo">+ Novo trabalho</Link>
      </div>
      <Convites />
      <div className="grade-painel">
        <section aria-labelledby="titulo-trab">
          <div className="titulo-secao">
            <h2 id="titulo-trab">Trabalhos em andamento</h2>
            <Link to="/trabalhos">Ver todos →</Link>
          </div>
          <Conteudo
            estado={trabalhos}
            vazio={trabalhos.dados?.itens.length === 0}
            tituloVazio="Você ainda não participa de nenhum trabalho."
            acaoVazia={<><p>Crie um trabalho para se tornar líder, ou aguarde o convite de um colega.</p><Link className="btn" to="/trabalhos/novo">Criar trabalho</Link></>}
          >
            <div className="cards">
              {trabalhos.dados?.itens.map((t) => <CardTrabalho key={t.id} trabalho={t} />)}
            </div>
          </Conteudo>
        </section>
        <aside className="bloco" aria-labelledby="titulo-tarefas">
          <h2 id="titulo-tarefas">Suas próximas tarefas</h2>
          <Conteudo estado={tarefas} vazio={tarefas.dados?.itens.length === 0} tituloVazio="Nenhuma tarefa em aberto. 🎉">
            <ul className="lista-simples">
              {tarefas.dados?.itens.map((t) => (
                <li key={t.id}>
                  <Link className="item-tarefa" to={`/tarefas/${t.id}`}>
                    <span className="item-titulo">{t.titulo}</span>
                    <span className="meta">{t.trabalho_nome}</span>
                    <span className="item-rodape">
                      <StatusBadge status={t.status} />
                      <span className={t.atrasada ? 'data atraso' : 'data'}>{formatarData(t.prazo)}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </Conteudo>
          <Link className="link-mais" to="/minhas-tarefas">Ver todas →</Link>
        </aside>
      </div>
    </>
  )
}

function PainelProfessor() {
  const { usuario } = useAuth()
  const disciplinas = useApi(() => api.get('/disciplinas/minhas'), [])
  const trabalhos = useApi(() => api.get('/trabalhos', { tamanho: 6 }), [])

  if (disciplinas.carregando && !disciplinas.dados) return <Carregando />
  return (
    <>
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">Área do professor · {usuario.nome}</p>
          <h1>Acompanhamento dos grupos</h1>
        </div>
      </div>
      <section className="bloco" aria-labelledby="titulo-disc">
        <h2 id="titulo-disc">Suas disciplinas</h2>
        <Conteudo
          estado={disciplinas}
          vazio={disciplinas.dados?.length === 0}
          tituloVazio="Nenhuma disciplina vinculada a você. Peça à coordenação para vinculá-lo(a)."
        >
          <ul className="chips">
            {disciplinas.dados?.map((d) => (
              <li key={d.id}>
                <Link className="chip" to={`/trabalhos?disciplina_id=${d.id}`}>
                  <strong>{d.codigo}</strong> {d.nome}
                </Link>
              </li>
            ))}
          </ul>
        </Conteudo>
      </section>
      <section aria-labelledby="titulo-prox">
        <div className="titulo-secao">
          <h2 id="titulo-prox">Próximas entregas</h2>
          <Link to="/trabalhos">Ver todos →</Link>
        </div>
        <Conteudo estado={trabalhos} vazio={trabalhos.dados?.itens.length === 0} tituloVazio="Nenhum trabalho nas suas disciplinas ainda.">
          <div className="cards">
            {trabalhos.dados?.itens.map((t) => <CardTrabalho key={t.id} trabalho={t} />)}
          </div>
        </Conteudo>
      </section>
    </>
  )
}
