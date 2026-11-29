import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import RotaProtegida from './components/RotaProtegida'
import { AuthProvider } from './context/AuthContext'
import { ConvitesProvider } from './context/ConvitesContext'
import { Cadastro, Entrar } from './pages/Acesso'
import AdminDisciplinas from './pages/admin/Disciplinas'
import AdminUsuarios from './pages/admin/Usuarios'
import Integrantes from './pages/Integrantes'
import MinhasTarefas from './pages/MinhasTarefas'
import Painel from './pages/Painel'
import Perfil from './pages/Perfil'
import { TarefaDetalhe, TarefaEditar, TarefaNova } from './pages/Tarefa'
import TrabalhoDetalhe from './pages/TrabalhoDetalhe'
import { TrabalhoEditar, TrabalhoNovo } from './pages/TrabalhoForm'
import Trabalhos from './pages/Trabalhos'

function NaoEncontrado() {
  return (
    <div className="vazio grande">
      <h1>Página não encontrada</h1>
      <Link className="btn" to="/">Voltar ao início</Link>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ConvitesProvider>
          <Routes>
            <Route path="/entrar" element={<Entrar />} />
            <Route path="/cadastro" element={<Cadastro />} />

            <Route element={<RotaProtegida />}>
              <Route element={<Layout />}>
                <Route index element={<Painel />} />
                <Route path="perfil" element={<Perfil />} />

                <Route element={<RotaProtegida papeis={['ALUNO', 'PROFESSOR']} />}>
                  <Route path="trabalhos" element={<Trabalhos />} />
                  <Route path="trabalhos/:id" element={<TrabalhoDetalhe />} />
                  <Route path="trabalhos/:id/integrantes" element={<Integrantes />} />
                  <Route path="tarefas/:id" element={<TarefaDetalhe />} />
                </Route>

                <Route element={<RotaProtegida papeis={['ALUNO']} />}>
                  <Route path="trabalhos/novo" element={<TrabalhoNovo />} />
                  <Route path="trabalhos/:id/editar" element={<TrabalhoEditar />} />
                  <Route path="trabalhos/:id/tarefas/nova" element={<TarefaNova />} />
                  <Route path="tarefas/:id/editar" element={<TarefaEditar />} />
                  <Route path="minhas-tarefas" element={<MinhasTarefas />} />
                </Route>

                <Route path="admin" element={<RotaProtegida papeis={['ADMIN']} />}>
                  <Route path="disciplinas" element={<AdminDisciplinas />} />
                  <Route path="usuarios" element={<AdminUsuarios />} />
                </Route>

                <Route path="*" element={<NaoEncontrado />} />
              </Route>
            </Route>
          </Routes>
        </ConvitesProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
