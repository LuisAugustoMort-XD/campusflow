# Modelagem do banco de dados

O banco é criado **exclusivamente** pela migration `backend/alembic/versions/0001_inicial.py`
(`alembic upgrade head`). O arquivo `docs/der.png` tem o DER em imagem.

## 1. Modelo conceitual (DER)

```mermaid
erDiagram
    USUARIO ||--o{ PARTICIPACAO : "participa"
    USUARIO ||--o{ TRABALHO : "lidera"
    USUARIO }o--o{ DISCIPLINA : "leciona (N:N)"
    DISCIPLINA ||--o{ TRABALHO : "agrupa"
    TRABALHO ||--|{ PARTICIPACAO : "tem integrantes"
    TRABALHO ||--o{ CONVITE : "recebe"
    USUARIO ||--o{ CONVITE : "é convidado"
    TRABALHO ||--o{ TAREFA : "contém"
    USUARIO ||--o{ TAREFA : "é responsável"
    TRABALHO ||--o{ ARQUIVO : "guarda"
    TAREFA |o--o{ ARQUIVO : "anexa"
    TRABALHO ||--o{ COMENTARIO : "recebe"
    TAREFA |o--o{ COMENTARIO : "recebe"
    USUARIO ||--o{ COMENTARIO : "escreve"

    USUARIO { int id PK
      string nome
      string email UK
      string senha_hash
      string papel "ALUNO | PROFESSOR | ADMIN"
      bool ativo
      timestamptz criado_em }
    DISCIPLINA { int id PK
      string codigo UK
      string nome
      bool ativo }
    TRABALHO { int id PK
      string nome
      text descricao
      date prazo_entrega
      smallint max_integrantes
      bool ativo
      int disciplina_id FK
      int lider_id FK }
    PARTICIPACAO { int id PK
      int trabalho_id FK
      int aluno_id FK
      string papel "LIDER | INTEGRANTE" }
    CONVITE { int id PK
      int trabalho_id FK
      int convidado_id FK
      int convidado_por_id FK
      string status }
    TAREFA { int id PK
      int trabalho_id FK
      string titulo
      int responsavel_id FK
      date prazo
      string status }
    ARQUIVO { int id PK
      int trabalho_id FK
      int tarefa_id FK "opcional"
      string caminho UK
      int tamanho }
    COMENTARIO { int id PK
      int trabalho_id FK
      int tarefa_id FK "opcional"
      int autor_id FK
      text texto }
```

**Relações exigidas pelo enunciado**
- **N:N**: `usuario` (professor) × `disciplina`, pela tabela `disciplina_professor`;
  e `usuario` (aluno) × `trabalho`, pela tabela associativa com atributos `participacao` (papel, data de entrada).
- **Mestre-detalhe**: `trabalho` → `tarefa`, `trabalho` → `participacao`.
- **1:N**: disciplina → trabalho, trabalho → convite/arquivo/comentário, tarefa → comentário/arquivo.

## 2. Modelo lógico (PostgreSQL)

| Tabela | Colunas | Restrições |
|---|---|---|
| `usuario` | id, nome, email, senha_hash, papel, ativo, criado_em | PK; `email` UNIQUE; CHECK `papel IN ('ALUNO','PROFESSOR','ADMIN')`; tudo NOT NULL |
| `disciplina` | id, codigo, nome, ativo, criado_em | PK; `codigo` UNIQUE |
| `disciplina_professor` | disciplina_id, professor_id | PK composta; FKs `ON DELETE CASCADE` |
| `trabalho` | id, nome, descricao, prazo_entrega, max_integrantes, ativo, disciplina_id, lider_id, criado_em, atualizado_em | CHECK `max_integrantes BETWEEN 2 AND 10`; FK disciplina e líder `ON DELETE RESTRICT`; índices em `nome`, `disciplina_id`, `lider_id` |
| `participacao` | id, trabalho_id, aluno_id, papel, entrou_em | UNIQUE (`trabalho_id`, `aluno_id`); CHECK papel; FK trabalho `CASCADE`, aluno `RESTRICT` |
| `convite` | id, trabalho_id, convidado_id, convidado_por_id, status, criado_em, respondido_em | CHECK status; **índice único parcial** (`trabalho_id`, `convidado_id`) `WHERE status = 'PENDENTE'` |
| `tarefa` | id, trabalho_id, titulo, detalhes, responsavel_id, prazo, status, criada_por_id, criado_em, atualizado_em | CHECK status; CHECK título não vazio; FK trabalho `CASCADE`, usuários `RESTRICT`; índices em `trabalho_id`, `responsavel_id`, `status` |
| `arquivo` | id, trabalho_id, tarefa_id, enviado_por_id, caminho, nome_original, tipo_mime, tamanho, enviado_em | `caminho` UNIQUE; CHECK `tamanho > 0`; FK tarefa `ON DELETE SET NULL` |
| `comentario` | id, trabalho_id, tarefa_id, autor_id, texto, criado_em | CHECK `char_length(texto) BETWEEN 1 AND 2000`; FK tarefa `CASCADE` |

## 3. Decisões de modelagem (para a arguição)

- **Exclusão lógica (soft delete).** Trabalhos são *arquivados* (`ativo = false`) e disciplinas *desativadas*:
  eles têm histórico (tarefas, comentários, arquivos) que não pode sumir. Usuários também são desativados, não apagados;
  por isso as FKs para `usuario` usam `RESTRICT`.
- **Ações de exclusão definidas em todas as FKs.** O que pertence ao trabalho (participações, tarefas, convites,
  comentários, arquivos) usa `CASCADE`; o que aponta para usuário ou disciplina usa `RESTRICT`; o anexo de uma tarefa
  usa `SET NULL` (o arquivo continua no trabalho).
- **Valores monetários.** O domínio do CampusFlow não tem dinheiro, então não há colunas `NUMERIC(10,2)`.
  Se houvesse (ex.: uma taxa de inscrição), seria `NUMERIC` e nunca `FLOAT`: ponto flutuante binário não representa
  exatamente valores como 0,10, e somas acumulam erro de arredondamento; `NUMERIC` guarda o valor decimal exato.
- **Índices** nas colunas usadas em busca e filtro: `trabalho.nome` (busca), `trabalho.disciplina_id` (filtro),
  `tarefa.status` e `tarefa.responsavel_id` (Minhas tarefas), além das FKs.
- **Equivalente ao “carrinho”.** Não há carrinho. O estado compartilhado entre telas é o usuário autenticado e os
  convites pendentes, mantidos em Context API no front-end. Eles são buscados da API (não ficam só no navegador),
  porque convites são criados por outra pessoa (o líder) e precisam aparecer em qualquer dispositivo.

## 4. Operação de negócio transacional: aceitar convite

`POST /convites/{id}/aceitar` (`backend/app/services/convites.py`), em **uma única transação**:

1. Trava a linha do convite e a do trabalho (`SELECT … FOR UPDATE`), para que dois aceites simultâneos não passem do limite.
2. Confere a **regra de consistência**: o grupo não pode passar de `max_integrantes`, e o trabalho precisa estar ativo.
3. Atualiza `convite` (status `ACEITO`, `respondido_em`) **e** insere em `participacao`.

Se o grupo estiver completo, é feito rollback (nada é gravado) e a API devolve **409 Conflict** com a mensagem
“O grupo já está completo (3 de 3 vagas)…”. O teste `test_aceite_com_grupo_cheio_devolve_409_e_nao_grava_nada`
comprova isso, e o seed já traz o caso pronto para demonstrar (convite do Diego para “Grupo completo de Web”).
