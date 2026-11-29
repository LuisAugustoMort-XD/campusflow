import { useId, useState } from 'react'
import { api } from '../api/client'
import { useApi } from '../hooks/useApi'
import { formatarDataHora } from '../util'
import { Conteudo, MensagemErro } from './Estados'
import { Pilula } from './Indicadores'

export default function Comentarios({ trabalhoId, tarefaId, podeComentar, titulo = 'Comentários', avisoSemPermissao }) {
  const estado = useApi(
    () => api.get(`/trabalhos/${trabalhoId}/comentarios`, { tarefa_id: tarefaId }),
    [trabalhoId, tarefaId],
  )
  const [texto, setTexto] = useState('')
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const idCampo = useId()

  async function enviar(ev) {
    ev.preventDefault()
    if (!texto.trim()) {
      setErro(new Error('Escreva o comentário antes de enviar.'))
      return
    }
    setEnviando(true)
    setErro(null)
    try {
      const novo = await api.post(`/trabalhos/${trabalhoId}/comentarios`, { texto, tarefa_id: tarefaId ?? null })
      estado.setDados((lista) => [...(lista || []), novo])
      setTexto('')
    } catch (e) {
      setErro(e)
    } finally {
      setEnviando(false)
    }
  }

  const lista = estado.dados || []
  return (
    <section className="bloco" aria-labelledby={`${idCampo}-titulo`}>
      <h2 id={`${idCampo}-titulo`}>
        {titulo} <span className="contador">{lista.length}</span>
      </h2>
      <Conteudo estado={estado} vazio={lista.length === 0} tituloVazio="Nenhum comentário ainda.">
        <ul className="comentarios">
          {lista.map((c) => (
            <li key={c.id} className={c.autor.papel === 'PROFESSOR' ? 'comentario do-professor' : 'comentario'}>
              <div className="comentario-topo">
                <strong>{c.autor.nome}</strong>
                {c.autor.papel === 'PROFESSOR' && <Pilula tipo="prof">Professor</Pilula>}
                {c.autor_eh_lider && <Pilula>Líder</Pilula>}
                <time className="meta" dateTime={c.criado_em}>{formatarDataHora(c.criado_em)}</time>
              </div>
              <p>{c.texto}</p>
            </li>
          ))}
        </ul>
      </Conteudo>
      {podeComentar ? (
        <form onSubmit={enviar} className="form-comentario">
          <label htmlFor={idCampo} className="sr-only">Novo comentário</label>
          <textarea
            id={idCampo}
            rows={3}
            maxLength={2000}
            placeholder="Escreva um comentário…"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
          />
          <MensagemErro erro={erro} />
          <button className="btn btn-pequeno" disabled={enviando}>{enviando ? 'Enviando…' : 'Comentar'}</button>
        </form>
      ) : (
        avisoSemPermissao && <p className="meta aviso">{avisoSemPermissao}</p>
      )}
    </section>
  )
}
