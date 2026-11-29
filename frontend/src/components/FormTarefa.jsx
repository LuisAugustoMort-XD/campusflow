import { useState } from 'react'
import { formatarData, hojeISO } from '../util'
import Campo from './Campo'
import { MensagemErro } from './Estados'

export default function FormTarefa({ trabalho, integrantes, inicial, aoSalvar, rotuloBotao, aoCancelar }) {
  const [dados, setDados] = useState({ titulo: '', detalhes: '', responsavel_id: '', prazo: '', ...inicial })
  const [erros, setErros] = useState({})
  const [erroGeral, setErroGeral] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const mudar = (campo) => (ev) => setDados((d) => ({ ...d, [campo]: ev.target.value }))

  function validar() {
    const e = {}
    if (dados.titulo.trim().length < 3) e.titulo = 'Descreva a tarefa (mínimo 3 letras).'
    if (!dados.responsavel_id) e.responsavel_id = 'Selecione o responsável.'
    if (!dados.prazo) e.prazo = 'Informe o prazo.'
    else if (dados.prazo > trabalho.prazo_entrega) e.prazo = `Até a entrega do trabalho (${formatarData(trabalho.prazo_entrega)}).`
    return e
  }

  async function enviar(ev) {
    ev.preventDefault()
    const e = validar()
    setErros(e)
    setErroGeral(null)
    if (Object.keys(e).length) return
    setEnviando(true)
    try {
      await aoSalvar({ ...dados, responsavel_id: Number(dados.responsavel_id) })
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
      <Campo label="Descrição da tarefa" value={dados.titulo} onChange={mudar('titulo')} erro={erros.titulo} required maxLength={200} />
      <Campo label="Detalhes" como="textarea" rows={3} value={dados.detalhes} onChange={mudar('detalhes')} erro={erros.detalhes} dica="Opcional" />
      <div className="linha-campos">
        <Campo label="Responsável" como="select" value={dados.responsavel_id} onChange={mudar('responsavel_id')} erro={erros.responsavel_id} required>
          <option value="">Selecione</option>
          {integrantes.map((i) => (
            <option key={i.aluno.id} value={i.aluno.id}>{i.aluno.nome}</option>
          ))}
        </Campo>
        <Campo
          label="Prazo"
          type="date"
          min={hojeISO()}
          max={trabalho.prazo_entrega}
          value={dados.prazo}
          onChange={mudar('prazo')}
          erro={erros.prazo}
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
