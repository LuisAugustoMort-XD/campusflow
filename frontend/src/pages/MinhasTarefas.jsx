import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { Conteudo, MensagemErro } from '../components/Estados'
import Paginacao from '../components/Paginacao'
import { useApi } from '../hooks/useApi'
import { formatarData, STATUS_TAREFA } from '../util'

const FILTROS = [['ABERTAS', 'Em aberto'], ...Object.entries(STATUS_TAREFA), ['', 'Todas']]

export default function MinhasTarefas() {
  const [params, setParams] = useSearchParams()
  const filtro = params.get('status') ?? 'ABERTAS'
  const pagina = Number(params.get('pagina') || 1)
  const estado = useApi(() => api.get('/tarefas/minhas', { status: filtro, pagina, tamanho: 10 }), [filtro, pagina])
  const [erro, setErro] = useState(null)

  async function mudarStatus(t, status) {
    setErro(null)
    try {
      await api.patch(`/tarefas/${t.id}/status`, { status })
      estado.recarregar()
    } catch (e) {
      setErro(e)
    }
  }

  return (
    <>
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">Tudo o que está com você</p>
          <h1>Minhas tarefas</h1>
        </div>
      </div>
      <nav aria-label="Filtrar por status" className="filtros">
        {FILTROS.map(([valor, rotulo]) => (
          <button
            key={valor || 'todas'}
            type="button"
            aria-pressed={filtro === valor}
            className={filtro === valor ? 'filtro ativo' : 'filtro'}
            onClick={() => setParams({ status: valor })}
          >
            {rotulo}
          </button>
        ))}
      </nav>
      <MensagemErro erro={erro} />
      <section className="bloco">
        <Conteudo estado={estado} vazio={estado.dados?.itens.length === 0} tituloVazio="Nenhuma tarefa neste filtro.">
          <table className="tabela tabela-responsiva">
            <thead>
              <tr><th scope="col">Tarefa</th><th scope="col">Trabalho</th><th scope="col">Prazo</th><th scope="col">Status</th></tr>
            </thead>
            <tbody>
              {estado.dados?.itens.map((t) => (
                <tr key={t.id}>
                  <td data-rotulo="Tarefa"><Link to={`/tarefas/${t.id}`}><strong>{t.titulo}</strong></Link></td>
                  <td data-rotulo="Trabalho"><Link to={`/trabalhos/${t.trabalho_id}`}>{t.trabalho_nome}</Link></td>
                  <td data-rotulo="Prazo" className={t.atrasada ? 'atraso' : ''}>{formatarData(t.prazo)}</td>
                  <td data-rotulo="Status">
                    <label className="sr-only" htmlFor={`st-${t.id}`}>Status de {t.titulo}</label>
                    <select id={`st-${t.id}`} className={`select-status st-${t.status.toLowerCase()}`} value={t.status}
                            onChange={(e) => mudarStatus(t, e.target.value)}>
                      {Object.entries(STATUS_TAREFA).map(([v, r]) => <option key={v} value={v}>{r}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <Paginacao
            pagina={estado.dados?.pagina}
            totalPaginas={estado.dados?.total_paginas}
            total={estado.dados?.total}
            aoMudar={(p) => setParams({ status: filtro, pagina: String(p) })}
          />
        </Conteudo>
      </section>
    </>
  )
}
