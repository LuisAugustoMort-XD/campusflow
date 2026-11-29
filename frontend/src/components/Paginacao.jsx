export default function Paginacao({ pagina, totalPaginas, total, aoMudar }) {
  if (!totalPaginas || totalPaginas <= 1) {
    return total ? <p className="meta paginacao-info">{total} resultado{total === 1 ? '' : 's'}</p> : null
  }
  const paginas = []
  for (let p = Math.max(1, pagina - 2); p <= Math.min(totalPaginas, pagina + 2); p++) paginas.push(p)

  return (
    <nav className="paginacao" aria-label="Paginação">
      <button type="button" className="btn btn-pequeno btn-fantasma" disabled={pagina <= 1} onClick={() => aoMudar(pagina - 1)}>
        ← Anterior
      </button>
      <ul>
        {paginas.map((p) => (
          <li key={p}>
            <button
              type="button"
              className={p === pagina ? 'pagina ativa' : 'pagina'}
              aria-current={p === pagina ? 'page' : undefined}
              aria-label={`Página ${p}`}
              onClick={() => aoMudar(p)}
            >
              {p}
            </button>
          </li>
        ))}
      </ul>
      <button type="button" className="btn btn-pequeno btn-fantasma" disabled={pagina >= totalPaginas} onClick={() => aoMudar(pagina + 1)}>
        Próxima →
      </button>
      <span className="meta">{total} resultados</span>
    </nav>
  )
}
