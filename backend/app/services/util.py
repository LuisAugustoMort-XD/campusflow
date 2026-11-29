from contextlib import contextmanager
from datetime import date, datetime

from sqlalchemy.orm import Session

from ..config import get_settings


def hoje() -> date:
    return datetime.now(get_settings().tz).date()


def agora() -> datetime:
    return datetime.now(get_settings().tz)


@contextmanager
def transacao(db: Session):
    """Executa um bloco como uma única transação: tudo é gravado ou nada é."""
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise
