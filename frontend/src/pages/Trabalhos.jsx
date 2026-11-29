import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import CardTrabalho from '../components/CardTrabalho'
import { Conteudo } from '../components/Estados'
import Paginacao from '../components/Paginacao'
import { useAuth } from '../context/AuthContext'
import { useApi } from '../hooks/useApi'

const TAMANHO = 9

/** Listagem com busca, filtro e paginação. Os filtros ficam na URL (dá para compartilhar o link). */
export default function Trabalhos() {
  const { usuario } = useAuth()
  const [params, setParams] = useSearchParams()
  const busca = params.get('busca') || ''
  const disciplinaId = params.get('disciplina_id') || ''
  const situacao = params.get('situacao') || 'ativos'
  const pagina = Number(params.get('pagina') || 1)
  const [termo, setTermo] = useState(busca)

  const disciplinas = useApi(
    () => (usuario.papel === 'PROFESSOR' ? api.get('/disciplinas/minhas') : api.get('/disciplinas', { tamanho: 100 }).then((r) => r.itens)),
    [usuario.papel],
  )
  const estado = useApi(
    () => api.get('/trabalhos', { busca, disciplina_id: disciplinaId, situacao, pagina, tamanho: TAMANHO }),
    [busca, disciplinaId, situacao, pagina],
  )

  function atualizar(novos) {
    const p = new URLSearchParams(params)
    Object.entries(novos).forEach(([k, v]) => (v ? p.set(k, v) : p.delete(k)))
    if (!('pagina' in novos)) p.delete('pagina')
    setParams(p)
  }

  // Busca enquanto digita, com uma pequena espera para não chamar a API a cada tecla.
  useEffect(() => {
    if (termo === busca) return
    const t = setTimeout(() => atualizar({ busca: termo.trim() }), 350)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [termo])

  const dados = estado.dados
  return (
    <>
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">{usuario.papel === 'PROFESSOR' ? 'Trabalhos das suas disciplinas' : 'Trabalhos de que você participa'}</p>
          <h1>Trabalhos</h1>
        </div>
        {usuario.papel === 'ALUNO' && <Link className="btn" to="/trabalhos/novo">+ Novo trabalho</Link>}
      </div>

      <form className="filtros-barra" role="search" onSubmit={(e) => { e.preventDefault(); atualizar({ busca: termo.trim() }) }}>
        <div className="campo campo-busca">
          <label htmlFor="busca">Buscar pelo nome</label>
          <input id="busca" type="search" value={termo} onChange={(e) => setTermo(e.target.value)} placeholder="Ex.: biblioteca" />
        </div>
        <div className="campo">
          <label htmlFor="filtro-disc">Disciplina</label>
          <select id="filtro-disc" value={disciplinaId} onChange={(e) => atualizar({ disciplina_id: e.target.value })}>
            <option value="">Todas</option>
            {disciplinas.dados?.map((d) => <option key={d.id} value={d.id}>{d.codigo} — {d.nome}</option>)}
          </select>
        </div>
        <div className="campo">
          <label htmlFor="filtro-sit">Situação</label>
          <select id="filtro-sit" value={situacao} onChange={(e) => atualizar({ situacao: e.target.value === 'ativos' ? '' : e.target.value })}>
            <option value="ativos">Ativos</option>
            <option value="arquivados">Arquivados</option>
            <option value="todos">Todos</option>
          </select>
        </div>
      </form>

      <div aria-live="polite" aria-busy={estado.carregando}>
        <Conteudo
          estado={estado}
          vazio={dados?.itens.length === 0}
          tituloVazio={busca || disciplinaId || situacao !== 'ativos' ? 'Nenhum trabalho encontrado com esses filtros.' : 'Nenhum trabalho por aqui ainda.'}
          acaoVazia={(busca || disciplinaId) && (
            <button type="button" className="btn btn-fantasma" onClick={() => { setTermo(''); setParams({}) }}>Limpar filtros</button>
          )}
        >
          <div className={estado.carregando ? 'cards recarregando' : 'cards'}>
            {dados?.itens.map((t) => <CardTrabalho key={t.id} trabalho={t} />)}
          </div>
          <Paginacao
            pagina={dados?.pagina}
            totalPaginas={dados?.total_paginas}
            total={dados?.total}
            aoMudar={(p) => { atualizar({ pagina: String(p) }); window.scrollTo(0, 0) }}
          />
        </Conteudo>
      </div>
    </>
  )
}
