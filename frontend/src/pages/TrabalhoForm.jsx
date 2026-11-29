import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { Carregando, MensagemErro } from '../components/Estados'
import FormTrabalho from '../components/FormTrabalho'
import { useApi } from '../hooks/useApi'
import { Trilha } from './TrabalhoDetalhe'

export function TrabalhoNovo() {
  const navegar = useNavigate()
  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], ['Novo']]} />
      <div className="formulario">
        <h1>Criar trabalho</h1>
        <p className="meta">Ao criar o trabalho, você será automaticamente definido(a) como líder do grupo.</p>
        <FormTrabalho
          rotuloBotao="Criar trabalho"
          aoCancelar={() => navegar(-1)}
          aoSalvar={async (dados) => {
            const t = await api.post('/trabalhos', dados)
            navegar(`/trabalhos/${t.id}`, { state: { aviso: 'Trabalho criado. Você é o líder deste grupo.' } })
          }}
        />
      </div>
    </>
  )
}

export function TrabalhoEditar() {
  const { id } = useParams()
  const navegar = useNavigate()
  const estado = useApi(() => api.get(`/trabalhos/${id}`), [id])
  if (estado.carregando) return <Carregando />
  if (estado.erro) return <MensagemErro erro={estado.erro} aoTentarNovamente={estado.recarregar} />
  const t = estado.dados
  if (!t.permissoes.gerenciar) return <MensagemErro erro={new Error('Apenas o líder pode editar este trabalho.')} />
  return (
    <>
      <Trilha itens={[['Trabalhos', '/trabalhos'], [t.nome, `/trabalhos/${t.id}`], ['Editar']]} />
      <div className="formulario">
        <h1>Editar informações do trabalho</h1>
        <FormTrabalho
          inicial={{
            nome: t.nome, disciplina_id: String(t.disciplina.id), descricao: t.descricao,
            prazo_entrega: t.prazo_entrega, max_integrantes: t.max_integrantes,
          }}
          rotuloBotao="Salvar alterações"
          aoCancelar={() => navegar(`/trabalhos/${t.id}`)}
          aoSalvar={async (dados) => {
            await api.put(`/trabalhos/${t.id}`, dados)
            navegar(`/trabalhos/${t.id}`, { state: { aviso: 'Informações atualizadas.' } })
          }}
        />
      </div>
    </>
  )
}
