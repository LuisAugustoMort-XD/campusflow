"""Esquema inicial do CampusFlow

Revision ID: 0001_inicial
Revises:
Create Date: 2026-11-23
"""
import sqlalchemy as sa
from alembic import op

revision = "0001_inicial"
down_revision = None
branch_labels = None
depends_on = None


def _timestamps(*nomes):
    return [
        sa.Column(n, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False) for n in nomes
    ]


def upgrade() -> None:
    op.create_table(
        "usuario",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(150), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("senha_hash", sa.String(255), nullable=False),
        sa.Column("papel", sa.String(10), nullable=False),
        sa.Column("ativo", sa.Boolean, nullable=False),
        *_timestamps("criado_em"),
        sa.UniqueConstraint("email", name="usuario_email_key"),
        sa.CheckConstraint("papel IN ('ALUNO','PROFESSOR','ADMIN')", name="ck_usuario_papel"),
    )

    op.create_table(
        "disciplina",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("codigo", sa.String(30), nullable=False),
        sa.Column("nome", sa.String(150), nullable=False),
        sa.Column("ativo", sa.Boolean, nullable=False),
        *_timestamps("criado_em"),
        sa.UniqueConstraint("codigo", name="disciplina_codigo_key"),
    )

    op.create_table(
        "disciplina_professor",
        sa.Column("disciplina_id", sa.Integer, sa.ForeignKey("disciplina.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("professor_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "trabalho",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(150), nullable=False),
        sa.Column("descricao", sa.Text, nullable=False),
        sa.Column("prazo_entrega", sa.Date, nullable=False),
        sa.Column("max_integrantes", sa.SmallInteger, nullable=False),
        sa.Column("ativo", sa.Boolean, nullable=False),
        sa.Column("disciplina_id", sa.Integer, sa.ForeignKey("disciplina.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("lider_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        *_timestamps("criado_em", "atualizado_em"),
        sa.CheckConstraint("max_integrantes BETWEEN 2 AND 10", name="ck_trabalho_max_integrantes"),
    )
    # Índices das colunas usadas em busca e filtro
    op.create_index("ix_trabalho_nome", "trabalho", ["nome"])
    op.create_index("ix_trabalho_disciplina_id", "trabalho", ["disciplina_id"])
    op.create_index("ix_trabalho_lider_id", "trabalho", ["lider_id"])

    op.create_table(
        "participacao",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("trabalho_id", sa.Integer, sa.ForeignKey("trabalho.id", ondelete="CASCADE"), nullable=False),
        sa.Column("aluno_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("papel", sa.String(10), nullable=False),
        *_timestamps("entrou_em"),
        sa.UniqueConstraint("trabalho_id", "aluno_id", name="uq_participacao_trabalho_aluno"),
        sa.CheckConstraint("papel IN ('LIDER','INTEGRANTE')", name="ck_participacao_papel"),
    )
    op.create_index("ix_participacao_aluno_id", "participacao", ["aluno_id"])

    op.create_table(
        "convite",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("trabalho_id", sa.Integer, sa.ForeignKey("trabalho.id", ondelete="CASCADE"), nullable=False),
        sa.Column("convidado_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("convidado_por_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        *_timestamps("criado_em"),
        sa.Column("respondido_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('PENDENTE','ACEITO','RECUSADO','CANCELADO')", name="ck_convite_status"),
    )
    op.create_index("ix_convite_convidado_id", "convite", ["convidado_id"])
    op.create_index(
        "uq_convite_pendente", "convite", ["trabalho_id", "convidado_id"],
        unique=True, postgresql_where=sa.text("status = 'PENDENTE'"),
    )

    op.create_table(
        "tarefa",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("trabalho_id", sa.Integer, sa.ForeignKey("trabalho.id", ondelete="CASCADE"), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("detalhes", sa.Text, nullable=False),
        sa.Column("responsavel_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("prazo", sa.Date, nullable=False),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column("criada_por_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        *_timestamps("criado_em", "atualizado_em"),
        sa.CheckConstraint("status IN ('PENDENTE','EM_ANDAMENTO','CONCLUIDA')", name="ck_tarefa_status"),
        sa.CheckConstraint("char_length(titulo) > 0", name="ck_tarefa_titulo"),
    )
    op.create_index("ix_tarefa_trabalho_id", "tarefa", ["trabalho_id"])
    op.create_index("ix_tarefa_responsavel_id", "tarefa", ["responsavel_id"])
    op.create_index("ix_tarefa_status", "tarefa", ["status"])

    op.create_table(
        "arquivo",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("trabalho_id", sa.Integer, sa.ForeignKey("trabalho.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tarefa_id", sa.Integer, sa.ForeignKey("tarefa.id", ondelete="SET NULL"), nullable=True),
        sa.Column("enviado_por_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("caminho", sa.String(255), nullable=False),
        sa.Column("nome_original", sa.String(255), nullable=False),
        sa.Column("tipo_mime", sa.String(100), nullable=False),
        sa.Column("tamanho", sa.Integer, nullable=False),
        *_timestamps("enviado_em"),
        sa.UniqueConstraint("caminho", name="arquivo_caminho_key"),
        sa.CheckConstraint("tamanho > 0", name="ck_arquivo_tamanho"),
    )
    op.create_index("ix_arquivo_trabalho_id", "arquivo", ["trabalho_id"])
    op.create_index("ix_arquivo_tarefa_id", "arquivo", ["tarefa_id"])

    op.create_table(
        "comentario",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("trabalho_id", sa.Integer, sa.ForeignKey("trabalho.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tarefa_id", sa.Integer, sa.ForeignKey("tarefa.id", ondelete="CASCADE"), nullable=True),
        sa.Column("autor_id", sa.Integer, sa.ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("texto", sa.Text, nullable=False),
        *_timestamps("criado_em"),
        sa.CheckConstraint("char_length(texto) BETWEEN 1 AND 2000", name="ck_comentario_texto"),
    )
    op.create_index("ix_comentario_trabalho_id", "comentario", ["trabalho_id"])
    op.create_index("ix_comentario_tarefa_id", "comentario", ["tarefa_id"])


def downgrade() -> None:
    for tabela in (
        "comentario", "arquivo", "tarefa", "convite", "participacao",
        "trabalho", "disciplina_professor", "disciplina", "usuario",
    ):
        op.drop_table(tabela)
