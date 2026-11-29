import { useId, useRef, useState } from 'react'
import { abrirArquivo, api } from '../api/client'
import { useApi } from '../hooks/useApi'
import { formatarDataHora, tamanhoArquivo } from '../util'
import { Conteudo, MensagemErro } from './Estados'

const ACEITOS = '.pdf,.png,.jpg,.jpeg,.gif,.webp,.docx,.odt,.txt'
const LIMITE_MB = 10

export default function Arquivos({ trabalhoId, tarefaId, podeAnexar }) {
  const estado = useApi(
    () => api.get(`/trabalhos/${trabalhoId}/arquivos`, { tarefa_id: tarefaId }),
    [trabalhoId, tarefaId],
  )
  const [erro, setErro] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const entrada = useRef(null)
  const id = useId()

  async function enviar(ev) {
    ev.preventDefault()
    const arquivo = entrada.current?.files?.[0]
    setErro(null)
    if (!arquivo) return setErro(new Error('Selecione um arquivo.'))
    if (arquivo.size > LIMITE_MB * 1024 * 1024) return setErro(new Error(`O arquivo excede ${LIMITE_MB} MB.`))
    const form = new FormData()
    form.append('arquivo', arquivo)
    if (tarefaId) form.append('tarefa_id', tarefaId)
    setEnviando(true)
    try {
      const novo = await api.upload(`/trabalhos/${trabalhoId}/arquivos`, form)
      estado.setDados((l) => [novo, ...(l || [])])
      entrada.current.value = ''
    } catch (e) {
      setErro(e)
    } finally {
      setEnviando(false)
    }
  }

  async function excluir(a) {
    if (!window.confirm(`Remover “${a.nome_original}”?`)) return
    try {
      await api.del(`/arquivos/${a.id}`)
      estado.setDados((l) => l.filter((x) => x.id !== a.id))
    } catch (e) {
      setErro(e)
    }
  }

  async function baixar(a) {
    try {
      await abrirArquivo(a.id, a.nome_original)
    } catch (e) {
      setErro(e)
    }
  }

  const lista = estado.dados || []
  return (
    <section className="bloco" aria-labelledby={`${id}-titulo`}>
      <h2 id={`${id}-titulo`}>
        Arquivos <span className="contador">{lista.length}</span>
      </h2>
      <Conteudo estado={estado} vazio={lista.length === 0} tituloVazio="Nenhum arquivo anexado.">
        <ul className="arquivos">
          {lista.map((a) => (
            <li key={a.id} className="arquivo">
              <span className="ext" aria-hidden="true">{a.nome_original.split('.').pop().toUpperCase()}</span>
              <div className="arquivo-info">
                <button type="button" className="link" onClick={() => baixar(a)}>{a.nome_original}</button>
                <span className="meta">
                  {tamanhoArquivo(a.tamanho)} · {a.enviado_por.nome} · {formatarDataHora(a.enviado_em)}
                </span>
              </div>
              {a.pode_excluir && (
                <button type="button" className="link perigo" onClick={() => excluir(a)} aria-label={`Remover ${a.nome_original}`}>
                  Remover
                </button>
              )}
            </li>
          ))}
        </ul>
      </Conteudo>
      <MensagemErro erro={erro} />
      {podeAnexar && (
        <form className="envio" onSubmit={enviar}>
          <label htmlFor={id}>Anexar arquivo</label>
          <input id={id} ref={entrada} type="file" accept={ACEITOS} aria-describedby={`${id}-dica`} />
          <small id={`${id}-dica`} className="dica">PDF, imagens, DOCX, ODT ou TXT · até {LIMITE_MB} MB</small>
          <button className="btn btn-pequeno" disabled={enviando}>{enviando ? 'Enviando…' : 'Enviar'}</button>
        </form>
      )}
    </section>
  )
}
