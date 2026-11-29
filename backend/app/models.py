"""Modelos SQLAlchemy (camada de acesso a dados).

As restrições aqui espelham a migration `alembic/versions/0001_inicial.py`,
que é a única forma de criar o banco.
"""
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Papel(StrEnum):
    ALUNO = "ALUNO"
    PROFESSOR = "PROFESSOR"
    ADMIN = "ADMIN"


class PapelGrupo(StrEnum):
    LIDER = "LIDER"
    INTEGRANTE = "INTEGRANTE"


class StatusConvite(StrEnum):
    PENDENTE = "PENDENTE"
    ACEITO = "ACEITO"
    RECUSADO = "RECUSADO"
    CANCELADO = "CANCELADO"


class StatusTarefa(StrEnum):
    PENDENTE = "PENDENTE"
    EM_ANDAMENTO = "EM_ANDAMENTO"
    CONCLUIDA = "CONCLUIDA"


# N:N disciplina × professor
disciplina_professor = Table(
    "disciplina_professor",
    Base.metadata,
    Column("disciplina_id", ForeignKey("disciplina.id", ondelete="CASCADE"), primary_key=True),
    Column("professor_id", ForeignKey("usuario.id", ondelete="CASCADE"), primary_key=True),
)


class Usuario(Base):
    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    papel: Mapped[str] = mapped_column(String(10), default=Papel.ALUNO)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    disciplinas: Mapped[list["Disciplina"]] = relationship(
        secondary=disciplina_professor, back_populates="professores"
    )

    __table_args__ = (CheckConstraint("papel IN ('ALUNO','PROFESSOR','ADMIN')", name="ck_usuario_papel"),)


class Disciplina(Base):
    __tablename__ = "disciplina"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True)
    nome: Mapped[str] = mapped_column(String(150))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    professores: Mapped[list[Usuario]] = relationship(
        secondary=disciplina_professor, back_populates="disciplinas", order_by="Usuario.nome"
    )


class Trabalho(Base):
    __tablename__ = "trabalho"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150), index=True)
    descricao: Mapped[str] = mapped_column(Text)
    prazo_entrega: Mapped[date] = mapped_column(Date)
    max_integrantes: Mapped[int] = mapped_column(SmallInteger, default=5)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    disciplina_id: Mapped[int] = mapped_column(ForeignKey("disciplina.id", ondelete="RESTRICT"), index=True)
    lider_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"), index=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    disciplina: Mapped[Disciplina] = relationship()
    lider: Mapped[Usuario] = relationship()
    participacoes: Mapped[list["Participacao"]] = relationship(
        back_populates="trabalho", cascade="all, delete-orphan"
    )
    tarefas: Mapped[list["Tarefa"]] = relationship(back_populates="trabalho", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("max_integrantes BETWEEN 2 AND 10", name="ck_trabalho_max_integrantes"),
    )


class Participacao(Base):
    __tablename__ = "participacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    trabalho_id: Mapped[int] = mapped_column(ForeignKey("trabalho.id", ondelete="CASCADE"))
    aluno_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"), index=True)
    papel: Mapped[str] = mapped_column(String(10), default=PapelGrupo.INTEGRANTE)
    entrou_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    trabalho: Mapped[Trabalho] = relationship(back_populates="participacoes")
    aluno: Mapped[Usuario] = relationship()

    __table_args__ = (
        UniqueConstraint("trabalho_id", "aluno_id", name="uq_participacao_trabalho_aluno"),
        CheckConstraint("papel IN ('LIDER','INTEGRANTE')", name="ck_participacao_papel"),
    )


class Convite(Base):
    __tablename__ = "convite"

    id: Mapped[int] = mapped_column(primary_key=True)
    trabalho_id: Mapped[int] = mapped_column(ForeignKey("trabalho.id", ondelete="CASCADE"))
    convidado_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"), index=True)
    convidado_por_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(String(10), default=StatusConvite.PENDENTE)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    respondido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    trabalho: Mapped[Trabalho] = relationship()
    convidado: Mapped[Usuario] = relationship(foreign_keys=[convidado_id])
    convidado_por: Mapped[Usuario] = relationship(foreign_keys=[convidado_por_id])

    __table_args__ = (
        CheckConstraint("status IN ('PENDENTE','ACEITO','RECUSADO','CANCELADO')", name="ck_convite_status"),
        # Um único convite pendente por aluno em cada trabalho
        Index(
            "uq_convite_pendente", "trabalho_id", "convidado_id",
            unique=True, postgresql_where=text("status = 'PENDENTE'"),
        ),
    )


class Tarefa(Base):
    __tablename__ = "tarefa"

    id: Mapped[int] = mapped_column(primary_key=True)
    trabalho_id: Mapped[int] = mapped_column(ForeignKey("trabalho.id", ondelete="CASCADE"), index=True)
    titulo: Mapped[str] = mapped_column(String(200))
    detalhes: Mapped[str] = mapped_column(Text, default="")
    responsavel_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"), index=True)
    prazo: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(15), default=StatusTarefa.PENDENTE, index=True)
    criada_por_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    trabalho: Mapped[Trabalho] = relationship(back_populates="tarefas")
    responsavel: Mapped[Usuario] = relationship(foreign_keys=[responsavel_id])

    __table_args__ = (
        CheckConstraint("status IN ('PENDENTE','EM_ANDAMENTO','CONCLUIDA')", name="ck_tarefa_status"),
        CheckConstraint("char_length(titulo) > 0", name="ck_tarefa_titulo"),
    )


class Arquivo(Base):
    __tablename__ = "arquivo"

    id: Mapped[int] = mapped_column(primary_key=True)
    trabalho_id: Mapped[int] = mapped_column(ForeignKey("trabalho.id", ondelete="CASCADE"), index=True)
    tarefa_id: Mapped[int | None] = mapped_column(ForeignKey("tarefa.id", ondelete="SET NULL"), index=True)
    enviado_por_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"))
    caminho: Mapped[str] = mapped_column(String(255), unique=True)
    nome_original: Mapped[str] = mapped_column(String(255))
    tipo_mime: Mapped[str] = mapped_column(String(100))
    tamanho: Mapped[int] = mapped_column(Integer)
    enviado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    enviado_por: Mapped[Usuario] = relationship()

    __table_args__ = (CheckConstraint("tamanho > 0", name="ck_arquivo_tamanho"),)


class Comentario(Base):
    __tablename__ = "comentario"

    id: Mapped[int] = mapped_column(primary_key=True)
    trabalho_id: Mapped[int] = mapped_column(ForeignKey("trabalho.id", ondelete="CASCADE"), index=True)
    tarefa_id: Mapped[int | None] = mapped_column(ForeignKey("tarefa.id", ondelete="CASCADE"), index=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("usuario.id", ondelete="RESTRICT"))
    texto: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    autor: Mapped[Usuario] = relationship()

    __table_args__ = (
        CheckConstraint("char_length(texto) BETWEEN 1 AND 2000", name="ck_comentario_texto"),
    )
