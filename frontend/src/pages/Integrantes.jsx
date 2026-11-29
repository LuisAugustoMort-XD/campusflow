import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api/client'
import Campo from '../components/Campo'
import { Carregando, Conteudo, MensagemErro } from '../components/Estados'
import { Pilula } from '../components/Indicadores'
import { useApi } from '../hooks/useApi'
import { formatarData, iniciais } from '../util'
import { Trilha } from './TrabalhoDetalhe'

export default function Integrantes() {
  const { id } = useParams()
  const trabalho = useApi(() => api.get(`/trabalhos/${id}`), [id])
  const podeGerenciar = trabalho.dados?.permissoes.gerenciar
  const convites = useApi(
    () => (podeGerenciar ? api.get(`/trabalhos/${id}/convites`) : Promise.resolve([])),
    [id, podeGerenciar],
  )
  const [email, setEmail] = useState('')
  const [erroEmail, setErroEmail] = useState(null)
  const [erro, setErro] = useState(null)
  const [aviso, setAviso] = useState(null)
  const [enviando, setEnviando] = useState(false)

  if (trabalho.carregando && !trabalho.dados) return <Carregando />
  if (trabalho.erro) return <MensagemErro erro={trabalho.erro} aoTentarNovamente={trabalho.recarregar} />
  const t = trabalho.dados

  async function convidar(ev) {
    ev.preventDefault()
    setErro(null)
    setAviso(null)
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setErroEmail('Informe um e-mail válido.')
    setErroEmail(null)
    setEnviando(true)
    try {
      const c = await api.post(`/trabalhos/${id}/convites`, { email })
      convites.setDados((l) => [c, ...(l || [])])
      setAviso(`Convite enviado para ${c.convidado.nome}.`)
      setEmail('')
    } catch (e) {
      if (e.campos?.email) setErroEmail(e.campos.email)
      else setErro(e)
    } finally {
      setEnviando(false)
    }
  }

  async function cancelar(c) {
    try {
      await api.del(`/convites/${c.id}`)
      convites.setDados((l) => l.filter((x) => x.id !== c.id))
    } catch (e) {
      setErro(e)
    }
  }

  async function remover(p) {
    if (!window.confirm(`Remover ${p.aluno.nome} do grupo?`)) return
    try {
      await api.del(`/trabalhos/${id}/integrantes/${p.aluno.id}`)
      trabalho.recarregar()
    } catch (e) {
      setErro(e)
    }
  }

  const vagas = t.max_integrantes - t.n_integrantes - (convites.dados?.length || 0)
  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], [t.nome, `/trabalhos/${t.id}`], ['Integrantes']]} />
      <div className="cabecalho">
        <div>
          <p className="sobretitulo">{t.nome}</p>
          <h1>Integrantes do grupo</h1>
          <p className="meta">{t.n_integrantes} de {t.max_integrantes} vagas ocupadas</p>
        </div>
      </div>
      <MensagemErro erro={erro} />
      <div className="grade-detalhe">
        <section className="bloco" aria-labelledby="titulo-membros">
          <h2 id="titulo-membros">Membros</h2>
          <ul className="lista-pessoas grande">
            {t.integrantes.map((p) => (
              <li key={p.aluno.id}>
                <span className="avatar" aria-hidden="true">{iniciais(p.aluno.nome)}</span>
                <div>
                  <strong>{p.aluno.nome}</strong>
                  <br />
                  <span className="meta">{p.aluno.email}</span>
                </div>
                <Pilula tipo={p.papel === 'LIDER' ? 'forte' : ''}>{p.papel === 'LIDER' ? 'Líder' : 'Integrante'}</Pilula>
                {podeGerenciar && p.papel !== 'LIDER' && (
                  <button type="button" className="link perigo" onClick={() => remover(p)} aria-label={`Remover ${p.aluno.nome}`}>
                    Remover
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>

        {podeGerenciar && (
          <div>
            <section className="bloco" aria-labelledby="titulo-convidar">
              <h2 id="titulo-convidar">Convidar aluno</h2>
              <div aria-live="polite">{aviso && <div className="alerta alerta-sucesso">{aviso}</div>}</div>
              {vagas > 0 ? (
                <form onSubmit={convidar} noValidate>
                  <Campo label="E-mail institucional do aluno" type="email" value={email}
                         onChange={(e) => setEmail(e.target.value)} erro={erroEmail} required />
                  <button className="btn" disabled={enviando}>{enviando ? 'Enviando…' : 'Enviar convite'}</button>
                </form>
              ) : (
                <p className="meta">Todas as vagas estão ocupadas ou reservadas por convites pendentes.</p>
              )}
            </section>
            <section className="bloco" aria-labelledby="titulo-pendentes">
              <h2 id="titulo-pendentes">Convites pendentes</h2>
              <Conteudo estado={convites} vazio={convites.dados?.length === 0} tituloVazio="Nenhum convite aguardando resposta.">
                <ul className="lista-simples">
                  {convites.dados?.map((c) => (
                    <li key={c.id} className="linha-convite">
                      <div>
                        <strong>{c.convidado.nome}</strong>
                        <span className="meta">{c.convidado.email} · {formatarData(c.criado_em)}</span>
                      </div>
                      <button type="button" className="link perigo" onClick={() => cancelar(c)}>Cancelar</button>
                    </li>
                  ))}
                </ul>
              </Conteudo>
            </section>
          </div>
        )}
      </div>
    </>
  )
}
