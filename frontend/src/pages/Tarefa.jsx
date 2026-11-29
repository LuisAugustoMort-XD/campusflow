import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Arquivos from '../components/Arquivos'
import Comentarios from '../components/Comentarios'
import { Carregando, MensagemErro } from '../components/Estados'
import FormTarefa from '../components/FormTarefa'
import { StatusBadge } from '../components/Indicadores'
import { useApi } from '../hooks/useApi'
import { formatarData, STATUS_TAREFA } from '../util'
import { Trilha } from './TrabalhoDetalhe'

export function TarefaDetalhe() {
  const { id } = useParams()
  const estado = useApi(() => api.get(`/tarefas/${id}`), [id])
  const [erro, setErro] = useState(null)
  const [salvando, setSalvando] = useState(false)

  if (estado.carregando && !estado.dados) return <Carregando />
  if (estado.erro) return <MensagemErro erro={estado.erro} aoTentarNovamente={estado.recarregar} />
  const t = estado.dados

  async function mudarStatus(status) {
    setErro(null)
    setSalvando(true)
    try {
      estado.setDados(await api.patch(`/tarefas/${t.id}/status`, { status }))
    } catch (e) {
      setErro(e)
    } finally {
      setSalvando(false)
    }
  }

  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], [t.trabalho_nome, `/trabalhos/${t.trabalho_id}`], ['Tarefa']]} />
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">{t.trabalho_nome}</p>
          <h1>{t.titulo}</h1>
          <p className="meta">
            Responsável: <strong>{t.responsavel.nome}</strong> · Prazo{' '}
            <strong className={t.atrasada ? 'atraso' : ''}>{formatarData(t.prazo)}</strong>
            {t.atrasada && ' (atrasada)'} · <StatusBadge status={t.status} />
          </p>
        </div>
        {t.permissoes.editar && <Link className="btn btn-fantasma" to={`/tarefas/${t.id}/editar`}>Editar / reatribuir</Link>}
      </div>
      {t.detalhes && <p className="descricao">{t.detalhes}</p>}

      {t.permissoes.alterar_status && (
        <section className="bloco destaque" aria-labelledby="titulo-status">
          <h2 id="titulo-status">Atualizar status</h2>
          <fieldset className="seletor-status" disabled={salvando}>
            <legend className="sr-only">Status da tarefa</legend>
            {Object.entries(STATUS_TAREFA).map(([valor, rotulo]) => (
              <label key={valor} className={`opcao st-${valor.toLowerCase()}${t.status === valor ? ' marcada' : ''}`}>
                <input type="radio" name="status" value={valor} checked={t.status === valor} onChange={() => mudarStatus(valor)} />
                {rotulo}
              </label>
            ))}
          </fieldset>
          <MensagemErro erro={erro} />
        </section>
      )}

      <div className="grade-detalhe">
        <Comentarios trabalhoId={t.trabalho_id} tarefaId={t.id} podeComentar={t.permissoes.comentar} />
        <Arquivos trabalhoId={t.trabalho_id} tarefaId={t.id} podeAnexar={t.permissoes.anexar} />
      </div>
    </>
  )
}

function useTrabalho(trabalhoId) {
  return useApi(() => (trabalhoId ? api.get(`/trabalhos/${trabalhoId}`) : Promise.resolve(null)), [trabalhoId])
}

export function TarefaNova() {
  const { id } = useParams()
  const navegar = useNavigate()
  const trabalho = useTrabalho(id)
  if (trabalho.carregando) return <Carregando />
  if (trabalho.erro) return <MensagemErro erro={trabalho.erro} />
  const t = trabalho.dados
  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], [t.nome, `/trabalhos/${t.id}`], ['Nova tarefa']]} />
      <div className="formulario">
        <h1>Criar tarefa</h1>
        {t.integrantes.length < 2 && (
          <div className="alerta alerta-info">
            Dica: <Link to={`/trabalhos/${t.id}/integrantes`}>convide integrantes</Link> para distribuir as tarefas.
          </div>
        )}
        <FormTarefa
          trabalho={t}
          integrantes={t.integrantes}
          rotuloBotao="Criar tarefa"
          aoCancelar={() => navegar(`/trabalhos/${t.id}`)}
          aoSalvar={async (dados) => {
            const nova = await api.post(`/trabalhos/${t.id}/tarefas`, dados)
            navegar(`/trabalhos/${t.id}`, { state: { aviso: `Tarefa atribuída a ${nova.responsavel.nome}.` } })
          }}
        />
      </div>
    </>
  )
}

export function TarefaEditar() {
  const { id } = useParams()
  const navegar = useNavigate()
  const tarefa = useApi(() => api.get(`/tarefas/${id}`), [id])
  const trabalho = useTrabalho(tarefa.dados?.trabalho_id)
  const [erro, setErro] = useState(null)

  if (tarefa.carregando || trabalho.carregando || !trabalho.dados) {
    if (tarefa.erro) return <MensagemErro erro={tarefa.erro} />
    return <Carregando />
  }
  const t = tarefa.dados
  const tr = trabalho.dados

  async function excluir() {
    if (!window.confirm('Excluir esta tarefa, seus comentários e anexos?')) return
    try {
      await api.del(`/tarefas/${t.id}`)
      navegar(`/trabalhos/${tr.id}`, { state: { aviso: 'Tarefa excluída.' } })
    } catch (e) {
      setErro(e)
    }
  }

  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], [tr.nome, `/trabalhos/${tr.id}`], ['Editar tarefa']]} />
      <div className="formulario">
        <h1>Editar tarefa</h1>
        <FormTarefa
          trabalho={tr}
          integrantes={tr.integrantes}
          inicial={{ titulo: t.titulo, detalhes: t.detalhes, responsavel_id: String(t.responsavel.id), prazo: t.prazo }}
          rotuloBotao="Salvar"
          aoCancelar={() => navegar(`/tarefas/${t.id}`)}
          aoSalvar={async (dados) => {
            await api.put(`/tarefas/${t.id}`, dados)
            navegar(`/tarefas/${t.id}`, { state: { aviso: 'Tarefa atualizada.' } })
          }}
        />
        <div className="zona-perigo">
          <MensagemErro erro={erro} />
          <button type="button" className="link perigo" onClick={excluir}>Excluir tarefa</button>
        </div>
      </div>
    </>
  )
}
