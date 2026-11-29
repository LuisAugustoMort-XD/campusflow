import { useState } from 'react'
import { api } from '../api/client'
import { useApi } from '../hooks/useApi'
import { hojeISO } from '../util'
import Campo from './Campo'
import { MensagemErro } from './Estados'

const VAZIO = { nome: '', disciplina_id: '', descricao: '', prazo_entrega: '', max_integrantes: 5 }

function validar(d) {
  const e = {}
  if (d.nome.trim().length < 3) e.nome = 'Informe um nome com pelo menos 3 letras.'
  if (!d.disciplina_id) e.disciplina_id = 'Selecione a disciplina.'
  if (!d.descricao.trim()) e.descricao = 'Descreva o trabalho.'
  if (!d.prazo_entrega) e.prazo_entrega = 'Informe o prazo de entrega.'
  const m = Number(d.max_integrantes)
  if (!Number.isInteger(m) || m < 2 || m > 10) e.max_integrantes = 'Entre 2 e 10 integrantes.'
  return e
}

export default function FormTrabalho({ inicial, aoSalvar, rotuloBotao, aoCancelar }) {
  const [dados, setDados] = useState({ ...VAZIO, ...inicial })
  const [erros, setErros] = useState({})
  const [erroGeral, setErroGeral] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const disciplinas = useApi(() => api.get('/disciplinas', { tamanho: 100 }), [])

  const mudar = (campo) => (ev) => setDados((d) => ({ ...d, [campo]: ev.target.value }))

  async function enviar(ev) {
    ev.preventDefault()
    const e = validar(dados)
    setErros(e)
    setErroGeral(null)
    if (Object.keys(e).length) return
    setEnviando(true)
    try {
      await aoSalvar({
        ...dados,
        disciplina_id: Number(dados.disciplina_id),
        max_integrantes: Number(dados.max_integrantes),
      })
    } catch (err) {
      setErros(err.campos || {})
      if (!Object.keys(err.campos || {}).length) setErroGeral(err)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form onSubmit={enviar} noValidate>
      <MensagemErro erro={erroGeral} />
      <Campo label="Nome do trabalho" value={dados.nome} onChange={mudar('nome')} erro={erros.nome} required maxLength={150} />
      <Campo
        label="Disciplina"
        como="select"
        value={dados.disciplina_id}
        onChange={mudar('disciplina_id')}
        erro={erros.disciplina_id || (disciplinas.erro && 'Não foi possível carregar as disciplinas.')}
        required
        disabled={disciplinas.carregando}
      >
        <option value="">{disciplinas.carregando ? 'Carregando…' : 'Selecione a disciplina'}</option>
        {disciplinas.dados?.itens.map((d) => (
          <option key={d.id} value={d.id}>{d.codigo} — {d.nome}</option>
        ))}
      </Campo>
      <Campo label="Descrição" como="textarea" rows={4} value={dados.descricao} onChange={mudar('descricao')} erro={erros.descricao} required />
      <div className="linha-campos">
        <Campo
          label="Prazo de entrega"
          type="date"
          min={hojeISO()}
          value={dados.prazo_entrega}
          onChange={mudar('prazo_entrega')}
          erro={erros.prazo_entrega}
          required
        />
        <Campo
          label="Máximo de integrantes"
          type="number"
          min={2}
          max={10}
          value={dados.max_integrantes}
          onChange={mudar('max_integrantes')}
          erro={erros.max_integrantes}
          dica="Inclui o líder"
          required
        />
      </div>
      <div className="acoes">
        <button className="btn" disabled={enviando}>{enviando ? 'Salvando…' : rotuloBotao}</button>
        <button type="button" className="btn btn-fantasma" onClick={aoCancelar}>Cancelar</button>
      </div>
    </form>
  )
}
