import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Arquivos from '../components/Arquivos'
import Comentarios from '../components/Comentarios'
import { Carregando, Conteudo, MensagemErro } from '../components/Estados'
import { BarraProgresso, Pilula, StatusBadge } from '../components/Indicadores'
import { useAuth } from '../context/AuthContext'
import { useApi } from '../hooks/useApi'
import { formatarData, iniciais, STATUS_TAREFA } from '../util'

export function Trilha({ itens }) {
  return (
    <nav aria-label="Trilha" className="trilha">
      <ol>
        {itens.map(([rotulo, to], i) => (
          <li key={i}>{to ? <Link to={to}>{rotulo}</Link> : <span aria-current="page">{rotulo}</span>}</li>
        ))}
      </ol>
    </nav>
  )
}

function TabelaTarefas({ trabalhoId, usuarioId }) {
  const [status, setStatus] = useState('')
  const estado = useApi(() => api.get(`/trabalhos/${trabalhoId}/tarefas`, { status }), [trabalhoId, status])
  return (
    <section className="bloco" aria-labelledby="titulo-tarefas">
      <div className="titulo-secao">
        <h2 id="titulo-tarefas">Tarefas</h2>
        <label className="filtro-inline">
          <span className="sr-only">Filtrar por status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">Todos os status</option>
            {Object.entries(STATUS_TAREFA).map(([v, r]) => <option key={v} value={v}>{r}</option>)}
          </select>
        </label>
      </div>
      <Conteudo
        estado={estado}
        vazio={estado.dados?.length === 0}
        tituloVazio={status ? 'Nenhuma tarefa com esse status.' : 'Ainda não existem atividades registradas neste trabalho.'}
      >
        <table className="tabela tabela-responsiva">
          <thead>
            <tr><th scope="col">Tarefa</th><th scope="col">Responsável</th><th scope="col">Prazo</th><th scope="col">Status</th></tr>
          </thead>
          <tbody>
            {estado.dados?.map((t) => (
              <tr key={t.id} className={t.responsavel.id === usuarioId ? 'minha' : ''}>
                <td data-rotulo="Tarefa">
                  <span>
                    <Link to={`/tarefas/${t.id}`}><strong>{t.titulo}</strong></Link>
                    {t.n_comentarios > 0 && (
                      <small className="meta"> · {t.n_comentarios} comentário{t.n_comentarios > 1 ? 's' : ''}</small>
                    )}
                  </span>
                </td>
                <td data-rotulo="Responsável">
                  {t.responsavel.nome} {t.responsavel.id === usuarioId && <Pilula>você</Pilula>}
                </td>
                <td data-rotulo="Prazo" className={t.atrasada ? 'atraso' : ''}>
                  {formatarData(t.prazo)}{t.atrasada && <span className="sr-only"> (atrasada)</span>}
                </td>
                <td data-rotulo="Status"><StatusBadge status={t.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Conteudo>
    </section>
  )
}

export default function TrabalhoDetalhe() {
  const { id } = useParams()
  const { usuario } = useAuth()
  const navegar = useNavigate()
  const estado = useApi(() => api.get(`/trabalhos/${id}`), [id])
  const [erroAcao, setErroAcao] = useState(null)

  if (estado.carregando && !estado.dados) return <Carregando />
  if (estado.erro) return <MensagemErro erro={estado.erro} aoTentarNovamente={estado.recarregar} />
  const t = estado.dados
  const ehLider = t.meu_papel === 'LIDER'

  async function arquivar() {
    if (!window.confirm('Arquivar este trabalho? Ele ficará somente leitura até ser reativado.')) return
    try {
      await api.del(`/trabalhos/${t.id}`)
      navegar('/trabalhos', { state: { aviso: `“${t.nome}” foi arquivado.` } })
    } catch (e) {
      setErroAcao(e)
    }
  }

  async function reativar() {
    try {
      estado.setDados(await api.post(`/trabalhos/${t.id}/reativar`))
    } catch (e) {
      setErroAcao(e)
    }
  }

  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], [t.nome]]} />
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">{t.disciplina.codigo} — {t.disciplina.nome}</p>
          <h1>{t.nome} {!t.ativo && <Pilula tipo="cinza">Arquivado</Pilula>}</h1>
          <p className="meta">
            Líder: <strong>{t.lider.nome}</strong> · Entrega{' '}
            <strong className={t.atrasado ? 'atraso' : ''}>{formatarData(t.prazo_entrega)}</strong>
          </p>
        </div>
        {ehLider && (
          <div className="acoes">
            {t.ativo ? (
              <>
                <button type="button" className="btn btn-fantasma" onClick={arquivar}>Arquivar</button>
                <Link className="btn btn-fantasma" to={`/trabalhos/${t.id}/editar`}>Editar</Link>
                <Link className="btn" to={`/trabalhos/${t.id}/tarefas/nova`}>+ Nova tarefa</Link>
              </>
            ) : (
              <button type="button" className="btn" onClick={reativar}>Reativar trabalho</button>
            )}
          </div>
        )}
      </div>
      <MensagemErro erro={erroAcao} />
      {!t.ativo && <div className="alerta alerta-info">Trabalho arquivado: somente leitura.</div>}

      <p className="descricao">{t.descricao}</p>

      <div className="resumo">
        <div className="resumo-progresso">
          <BarraProgresso valor={t.progresso} grossa />
          <span><strong>{t.progresso}%</strong> concluído</span>
        </div>
        <div className="resumo-num"><StatusBadge status="PENDENTE" /> {t.contagem.PENDENTE}</div>
        <div className="resumo-num"><StatusBadge status="EM_ANDAMENTO" /> {t.contagem.EM_ANDAMENTO}</div>
        <div className="resumo-num"><StatusBadge status="CONCLUIDA" /> {t.contagem.CONCLUIDA}</div>
      </div>

      <div className="grade-detalhe">
        <div>
          <TabelaTarefas trabalhoId={t.id} usuarioId={usuario.id} />
          <Comentarios
            trabalhoId={t.id}
            titulo="Comentários gerais"
            podeComentar={t.permissoes.comentar_geral}
            avisoSemPermissao={usuario.papel === 'ALUNO' && t.ativo ? 'Integrantes comentam apenas nas próprias tarefas.' : null}
          />
        </div>
        <div>
          <section className="bloco" aria-labelledby="titulo-integrantes">
            <h2 id="titulo-integrantes">
              Integrantes <span className="contador">{t.n_integrantes}/{t.max_integrantes}</span>
            </h2>
            <ul className="lista-pessoas">
              {t.integrantes.map((p) => (
                <li key={p.aluno.id}>
                  <span className="avatar" aria-hidden="true">{iniciais(p.aluno.nome)}</span>
                  {p.aluno.nome} {p.papel === 'LIDER' && <Pilula>Líder</Pilula>}
                </li>
              ))}
            </ul>
            <Link className="link-mais" to={`/trabalhos/${t.id}/integrantes`}>
              {t.permissoes.gerenciar ? 'Gerenciar integrantes →' : 'Ver integrantes →'}
            </Link>
          </section>
          <Arquivos trabalhoId={t.id} podeAnexar={t.permissoes.anexar} />
        </div>
      </div>
    </>
  )
}
