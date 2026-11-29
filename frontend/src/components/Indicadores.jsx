import { STATUS_TAREFA } from '../util'

export function StatusBadge({ status }) {
  return <span className={`status st-${status.toLowerCase()}`}>{STATUS_TAREFA[status] ?? status}</span>
}

export function BarraProgresso({ valor, rotulo, grossa = false }) {
  return (
    <div
      className={grossa ? 'barra grossa' : 'barra'}
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={valor}
      aria-label={rotulo || `${valor}% concluído`}
    >
      <span style={{ width: `${valor}%` }} />
    </div>
  )
}

export function Pilula({ children, tipo = '' }) {
  return <span className={`pilula ${tipo}`}>{children}</span>
}
