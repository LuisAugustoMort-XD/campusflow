// Estados padrão de qualquer tela que consome a API.

export function Carregando({ texto = 'Carregando…' }) {
  return (
    <div className="estado" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <span>{texto}</span>
    </div>
  )
}

export function MensagemErro({ erro, aoTentarNovamente }) {
  if (!erro) return null
  return (
    <div className="alerta alerta-erro" role="alert">
      <p>{erro.message || String(erro)}</p>
      {aoTentarNovamente && (
        <button type="button" className="btn btn-pequeno btn-fantasma" onClick={aoTentarNovamente}>
          Tentar novamente
        </button>
      )}
    </div>
  )
}

export function EstadoVazio({ titulo, children }) {
  return (
    <div className="vazio">
      <p className="vazio-titulo">{titulo}</p>
      {children}
    </div>
  )
}

/** Envolve o conteúdo de uma busca: mostra carregando, erro ou vazio, ou o conteúdo. */
export function Conteudo({ estado, vazio, tituloVazio, children, acaoVazia }) {
  const { carregando, erro, recarregar, dados } = estado
  if (carregando && !dados) return <Carregando />
  if (erro) return <MensagemErro erro={erro} aoTentarNovamente={recarregar} />
  if (vazio) return <EstadoVazio titulo={tituloVazio}>{acaoVazia}</EstadoVazio>
  return children
}
