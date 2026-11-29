import { Link } from 'react-router-dom'
import { formatarData } from '../util'
import { BarraProgresso, Pilula } from './Indicadores'

export default function CardTrabalho({ trabalho: t }) {
  return (
    <article className="card-trabalho">
      <div className="card-topo">
        <span className="disciplina">{t.disciplina.codigo}</span>
        {t.meu_papel === 'LIDER' && <Pilula>Líder</Pilula>}
        {!t.ativo && <Pilula tipo="cinza">Arquivado</Pilula>}
      </div>
      <h3>
        <Link to={`/trabalhos/${t.id}`} className="link-card">{t.nome}</Link>
      </h3>
      <p className="meta">
        Entrega {formatarData(t.prazo_entrega)}
        {t.atrasado && t.ativo && <span className="atraso"> · prazo encerrado</span>}
      </p>
      <p className="meta">
        {t.n_integrantes}/{t.max_integrantes} integrantes · líder {t.lider.nome}
      </p>
      <BarraProgresso valor={t.progresso} rotulo={`${t.nome}: ${t.progresso}% concluído`} />
      <p className="meta">
        {t.tarefas_concluidas} de {t.total_tarefas} tarefa{t.total_tarefas === 1 ? '' : 's'} concluída
        {t.tarefas_concluidas === 1 ? '' : 's'}
      </p>
    </article>
  )
}
