import { useState } from 'react'
import { api } from '../../api/client'
import Campo from '../../components/Campo'
import { Conteudo, MensagemErro } from '../../components/Estados'
import { Pilula } from '../../components/Indicadores'
import Paginacao from '../../components/Paginacao'
import { useApi } from '../../hooks/useApi'

function FormDisciplina({ inicial, aoSalvar, aoCancelar }) {
  const [dados, setDados] = useState({ codigo: '', nome: '', ...inicial })
  const [erros, setErros] = useState({})
  const [erro, setErro] = useState(null)

  async function enviar(ev) {
    ev.preventDefault()
    const e = {}
    if (dados.codigo.trim().length < 2) e.codigo = 'Informe o código.'
    if (dados.nome.trim().length < 3) e.nome = 'Informe o nome.'
    setErros(e)
    setErro(null)
    if (Object.keys(e).length) return
    try {
      await aoSalvar({ codigo: dados.codigo, nome: dados.nome })
    } catch (err) {
      if (Object.keys(err.campos || {}).length) setErros(err.campos)
      else setErro(err)
    }
  }

  return (
    <form onSubmit={enviar} noValidate className="form-inline">
      <MensagemErro erro={erro} />
      <div className="linha-campos">
        <Campo label="Código" value={dados.codigo} onChange={(e) => setDados({ ...dados, codigo: e.target.value })} erro={erros.codigo} required maxLength={30} />
        <Campo label="Nome" value={dados.nome} onChange={(e) => setDados({ ...dados, nome: e.target.value })} erro={erros.nome} required maxLength={150} />
      </div>
      <div className="acoes">
        <button className="btn btn-pequeno">Salvar</button>
        {aoCancelar && <button type="button" className="btn btn-pequeno btn-fantasma" onClick={aoCancelar}>Cancelar</button>}
      </div>
    </form>
  )
}

function Professores({ disciplina, professores, aoSalvar }) {
  const [marcados, setMarcados] = useState(new Set(disciplina.professores.map((p) => p.id)))
  const [erro, setErro] = useState(null)
  const alternar = (id) => setMarcados((s) => { const n = new Set(s); n.has(id) ? n.delete(id) : n.add(id); return n })
  return (
    <fieldset className="grupo-campos">
      <legend>Professores de {disciplina.codigo}</legend>
      {professores.length === 0 && <p className="meta">Nenhum professor cadastrado. Cadastre em Usuários.</p>}
      {professores.map((p) => (
        <label key={p.id} className="check">
          <input type="checkbox" checked={marcados.has(p.id)} onChange={() => alternar(p.id)} /> {p.nome}
        </label>
      ))}
      <MensagemErro erro={erro} />
      <button type="button" className="btn btn-pequeno" onClick={async () => {
        try { await aoSalvar([...marcados]) } catch (e) { setErro(e) }
      }}>Salvar professores</button>
    </fieldset>
  )
}

export default function AdminDisciplinas() {
  const [busca, setBusca] = useState('')
  const [inativas, setInativas] = useState(false)
  const [pagina, setPagina] = useState(1)
  const [editando, setEditando] = useState(null) // id | 'nova' | 'prof-<id>'
  const [erro, setErro] = useState(null)
  const [aviso, setAviso] = useState(null)
  const estado = useApi(
    () => api.get('/disciplinas', { busca, incluir_inativas: inativas, pagina, tamanho: 10 }),
    [busca, inativas, pagina],
  )
  const professores = useApi(() => api.get('/usuarios', { papel: 'PROFESSOR', tamanho: 50 }), [])

  async function acao(fn, msg) {
    setErro(null)
    try {
      await fn()
      setEditando(null)
      setAviso(msg)
      estado.recarregar()
    } catch (e) {
      // Erros de campo aparecem no próprio formulário; os demais, no topo da página.
      if (!Object.keys(e.campos || {}).length) setErro(e)
      throw e
    }
  }

  return (
    <>
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">Administração</p>
          <h1>Disciplinas</h1>
        </div>
        <button type="button" className="btn" onClick={() => setEditando('nova')}>+ Nova disciplina</button>
      </div>
      <div aria-live="polite">{aviso && <div className="alerta alerta-sucesso">{aviso}</div>}</div>
      <MensagemErro erro={erro} />
      {editando === 'nova' && (
        <section className="bloco">
          <h2>Nova disciplina</h2>
          <FormDisciplina aoCancelar={() => setEditando(null)}
                          aoSalvar={(d) => acao(() => api.post('/disciplinas', d), 'Disciplina criada.')} />
        </section>
      )}
      <div className="filtros-barra">
        <div className="campo campo-busca">
          <label htmlFor="busca-disc">Buscar por código ou nome</label>
          <input id="busca-disc" type="search" value={busca} onChange={(e) => { setBusca(e.target.value); setPagina(1) }} />
        </div>
        <label className="check">
          <input type="checkbox" checked={inativas} onChange={(e) => { setInativas(e.target.checked); setPagina(1) }} />
          Mostrar desativadas
        </label>
      </div>
      <section className="bloco">
        <Conteudo estado={estado} vazio={estado.dados?.itens.length === 0} tituloVazio="Nenhuma disciplina encontrada.">
          <ul className="lista-admin">
            {estado.dados?.itens.map((d) => (
              <li key={d.id} className={d.ativo ? '' : 'inativo'}>
                {editando === d.id ? (
                  <FormDisciplina inicial={d} aoCancelar={() => setEditando(null)}
                                  aoSalvar={(dados) => acao(() => api.put(`/disciplinas/${d.id}`, dados), 'Disciplina atualizada.')} />
                ) : (
                  <>
                    <div className="lista-admin-info">
                      <strong>{d.codigo}</strong> {d.nome} {!d.ativo && <Pilula tipo="cinza">Desativada</Pilula>}
                      <span className="meta">
                        {d.professores.length ? d.professores.map((p) => p.nome).join(', ') : 'Sem professor vinculado'}
                      </span>
                    </div>
                    <div className="acoes">
                      <button type="button" className="link" onClick={() => setEditando(d.id)}>Editar</button>
                      <button type="button" className="link" onClick={() => setEditando(`prof-${d.id}`)}>Professores</button>
                      {d.ativo ? (
                        <button type="button" className="link perigo" onClick={() =>
                          window.confirm(`Desativar ${d.codigo}?`) && acao(() => api.del(`/disciplinas/${d.id}`), 'Disciplina desativada.').catch(() => {})
                        }>Desativar</button>
                      ) : (
                        <button type="button" className="link" onClick={() =>
                          acao(() => api.put(`/disciplinas/${d.id}`, { codigo: d.codigo, nome: d.nome, ativo: true }), 'Disciplina reativada.').catch(() => {})
                        }>Reativar</button>
                      )}
                    </div>
                  </>
                )}
                {editando === `prof-${d.id}` && (
                  <Professores disciplina={d} professores={professores.dados?.itens || []}
                               aoSalvar={(ids) => acao(() => api.put(`/disciplinas/${d.id}/professores`, { professor_ids: ids }), 'Professores atualizados.')} />
                )}
              </li>
            ))}
          </ul>
          <Paginacao pagina={estado.dados?.pagina} totalPaginas={estado.dados?.total_paginas} total={estado.dados?.total} aoMudar={setPagina} />
        </Conteudo>
      </section>
    </>
  )
}
