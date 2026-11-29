// Cliente HTTP da API: injeta o JWT, padroniza erros e trata sessão expirada.
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

const CHAVE_TOKEN = 'campusflow.token'

export const token = {
  obter: () => localStorage.getItem(CHAVE_TOKEN),
  salvar: (t) => localStorage.setItem(CHAVE_TOKEN, t),
  limpar: () => localStorage.removeItem(CHAVE_TOKEN),
}

export class ApiErro extends Error {
  constructor(status, corpo) {
    const erro = corpo?.erro ?? {}
    super(erro.mensagem || 'Não foi possível completar a operação.')
    this.status = status
    this.codigo = erro.codigo || 'ERRO'
    // { nomeDoCampo: "mensagem" } para exibir junto de cada campo do formulário
    this.campos = Object.fromEntries((erro.campos || []).filter((c) => c.campo).map((c) => [c.campo, c.mensagem]))
  }
}

async function requisicao(metodo, caminho, { corpo, form, params } = {}) {
  const url = new URL(API_URL + caminho)
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, v)
  })

  const headers = {}
  const t = token.obter()
  if (t) headers.Authorization = `Bearer ${t}`
  let body
  if (form) body = form
  else if (corpo !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(corpo)
  }

  let resposta
  try {
    resposta = await fetch(url, { method: metodo, headers, body })
  } catch {
    throw new ApiErro(0, { erro: { mensagem: 'Sem conexão com o servidor. Verifique se a API está no ar.' } })
  }

  if (resposta.status === 401 && t) {
    token.limpar()
    window.dispatchEvent(new Event('campusflow:sessao-expirada'))
  }
  if (resposta.status === 204) return null
  const dados = await resposta.json().catch(() => null)
  if (!resposta.ok) throw new ApiErro(resposta.status, dados)
  return dados
}

export const api = {
  get: (c, params) => requisicao('GET', c, { params }),
  post: (c, corpo) => requisicao('POST', c, { corpo }),
  put: (c, corpo) => requisicao('PUT', c, { corpo }),
  patch: (c, corpo) => requisicao('PATCH', c, { corpo }),
  del: (c) => requisicao('DELETE', c),
  upload: (c, form) => requisicao('POST', c, { form }),
}

// Download protegido: o arquivo só sai com o token, então baixamos como blob.
export async function abrirArquivo(id, nome) {
  const resposta = await fetch(`${API_URL}/arquivos/${id}`, {
    headers: { Authorization: `Bearer ${token.obter()}` },
  })
  if (!resposta.ok) throw new ApiErro(resposta.status, await resposta.json().catch(() => null))
  const url = URL.createObjectURL(await resposta.blob())
  const a = document.createElement('a')
  a.href = url
  a.download = nome
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 10000)
}
