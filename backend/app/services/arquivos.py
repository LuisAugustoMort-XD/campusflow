"""UC05: anexos. Os arquivos ficam em disco (volume), fora de qualquer pasta pública;
o banco guarda só os metadados e o caminho."""
import os
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from ..config import get_settings
from ..core.errors import ArquivoGrande, NaoEncontrado, Proibido, RequisicaoInvalida
from ..models import Arquivo, Tarefa, Usuario
from ..schemas.tarefa import ArquivoOut
from ..schemas.usuario import UsuarioResumo
from .permissoes import Acesso, acessar_trabalho

ASSINATURAS = {
    "pdf": [b"%PDF"],
    "png": [b"\x89PNG\r\n\x1a\n"],
    "jpg": [b"\xff\xd8\xff"],
    "jpeg": [b"\xff\xd8\xff"],
    "gif": [b"GIF87a", b"GIF89a"],
    "webp": [b"RIFF"],
    "docx": [b"PK\x03\x04"],
    "odt": [b"PK\x03\x04"],
}
MIME = {
    "pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "gif": "image/gif", "webp": "image/webp", "txt": "text/plain",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "odt": "application/vnd.oasis.opendocument.text",
}
_BLOCO = 1024 * 256


def _raiz() -> Path:
    return Path(get_settings().upload_dir)


def _montar(arquivo: Arquivo, acesso: Acesso) -> ArquivoOut:
    return ArquivoOut(
        id=arquivo.id,
        nome_original=arquivo.nome_original,
        tipo_mime=arquivo.tipo_mime,
        tamanho=arquivo.tamanho,
        tarefa_id=arquivo.tarefa_id,
        enviado_por=UsuarioResumo.model_validate(arquivo.enviado_por),
        enviado_em=arquivo.enviado_em,
        pode_excluir=acesso.trabalho.ativo and (arquivo.enviado_por_id == acesso.usuario.id or acesso.lider),
    )


def _tarefa_do_trabalho(db: Session, trabalho_id: int, tarefa_id: int | None) -> Tarefa | None:
    if tarefa_id is None:
        return None
    tarefa = db.get(Tarefa, tarefa_id)
    if tarefa is None or tarefa.trabalho_id != trabalho_id:
        raise NaoEncontrado("Tarefa não encontrada neste trabalho.")
    return tarefa


def listar(db: Session, usuario: Usuario, trabalho_id: int, tarefa_id: int | None) -> list[ArquivoOut]:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    _tarefa_do_trabalho(db, trabalho_id, tarefa_id)
    consulta = (
        select(Arquivo)
        .where(Arquivo.trabalho_id == trabalho_id)
        .options(joinedload(Arquivo.enviado_por))
        .order_by(Arquivo.enviado_em.desc())
    )
    consulta = consulta.where(Arquivo.tarefa_id == tarefa_id if tarefa_id else Arquivo.tarefa_id.is_(None))
    return [_montar(a, acesso) for a in db.scalars(consulta)]


async def enviar(
    db: Session, usuario: Usuario, trabalho_id: int, tarefa_id: int | None, upload: UploadFile
) -> ArquivoOut:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_ativo()
    tarefa = _tarefa_do_trabalho(db, trabalho_id, tarefa_id)
    if not acesso.pode_anexar(tarefa):
        raise Proibido("Você só pode anexar arquivos no trabalho ou nas suas próprias tarefas.")

    s = get_settings()
    nome = os.path.basename(upload.filename or "").strip()[:255]
    ext = os.path.splitext(nome)[1].lower().lstrip(".")
    if not nome or ext not in s.extensoes:
        raise RequisicaoInvalida(
            f"Formato não permitido. Aceitos: {', '.join(sorted(s.extensoes))}.", campo="arquivo"
        )

    limite = s.limite_arquivo_mb * 1024 * 1024
    relativo = Path("trabalhos") / str(trabalho_id) / f"{uuid.uuid4().hex}.{ext}"
    destino = _raiz() / relativo
    destino.parent.mkdir(parents=True, exist_ok=True)

    tamanho = 0
    try:
        with open(destino, "wb") as saida:
            primeiro = True
            while bloco := await upload.read(_BLOCO):
                if primeiro:
                    assinaturas = ASSINATURAS.get(ext)
                    if assinaturas and not any(bloco.startswith(a) for a in assinaturas):
                        raise RequisicaoInvalida(
                            "O conteúdo do arquivo não corresponde à extensão informada.", campo="arquivo"
                        )
                    primeiro = False
                tamanho += len(bloco)
                if tamanho > limite:
                    raise ArquivoGrande(f"O arquivo excede o limite de {s.limite_arquivo_mb} MB.", campo="arquivo")
                saida.write(bloco)
        if tamanho == 0:
            raise RequisicaoInvalida("O arquivo está vazio.", campo="arquivo")

        arquivo = Arquivo(
            trabalho_id=trabalho_id, tarefa_id=tarefa.id if tarefa else None, enviado_por_id=usuario.id,
            caminho=str(relativo), nome_original=nome, tipo_mime=MIME.get(ext, "application/octet-stream"),
            tamanho=tamanho,
        )
        db.add(arquivo)
        db.commit()
    except Exception:
        db.rollback()
        destino.unlink(missing_ok=True)
        raise
    db.refresh(arquivo)
    return _montar(arquivo, acesso)


def para_download(db: Session, usuario: Usuario, arquivo_id: int) -> tuple[Path, Arquivo]:
    arquivo = db.get(Arquivo, arquivo_id)
    if arquivo is None:
        raise NaoEncontrado("Arquivo não encontrado.")
    acessar_trabalho(db, usuario, arquivo.trabalho_id)
    caminho = _raiz() / arquivo.caminho
    if not caminho.is_file():
        raise NaoEncontrado("O arquivo não está mais disponível no servidor.")
    return caminho, arquivo


def excluir(db: Session, usuario: Usuario, arquivo_id: int) -> None:
    arquivo = db.get(Arquivo, arquivo_id)
    if arquivo is None:
        raise NaoEncontrado("Arquivo não encontrado.")
    acesso = acessar_trabalho(db, usuario, arquivo.trabalho_id)
    acesso.exigir_ativo()
    if not (arquivo.enviado_por_id == usuario.id or acesso.lider):
        raise Proibido("Apenas quem enviou o arquivo ou o líder pode excluí-lo.")
    caminho = arquivo.caminho
    db.delete(arquivo)
    db.commit()
    apagar_do_disco([caminho])


def da_tarefa(db: Session, tarefa_id: int) -> list[Arquivo]:
    return list(db.scalars(select(Arquivo).where(Arquivo.tarefa_id == tarefa_id)))


def excluir_da_tarefa(db: Session, tarefa_id: int) -> None:
    db.execute(delete(Arquivo).where(Arquivo.tarefa_id == tarefa_id))


def apagar_do_disco(caminhos: list[str]) -> None:
    for c in caminhos:
        (_raiz() / c).unlink(missing_ok=True)
