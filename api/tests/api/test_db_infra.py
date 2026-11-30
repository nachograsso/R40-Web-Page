"""La infraestructura de tests contra el Postgres de test funciona."""

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session


def test_health_contra_postgres_real(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_migraciones_aplicadas(db: Session) -> None:
    assert db.execute(text("SELECT to_regclass('alembic_version')")).scalar_one() is not None


def test_commit_dentro_de_un_test_no_persiste(db: Session, engine: Engine) -> None:
    db.execute(text("CREATE TABLE _aislamiento (id int)"))
    db.execute(text("INSERT INTO _aislamiento VALUES (1)"))
    db.commit()

    assert db.execute(text("SELECT count(*) FROM _aislamiento")).scalar_one() == 1
    with engine.connect() as other:
        assert other.execute(text("SELECT to_regclass('_aislamiento')")).scalar_one() is None
