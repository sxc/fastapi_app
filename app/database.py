from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "sqlite:///./products.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


DEFAULT_USERS = (("admin", "secret", "admin"),)


def init_db() -> None:
    """仅用于测试与本地初始化；生产请用 alembic upgrade head。"""
    from app import db_models
    from app.services.auth_service import hash_password

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for username, password, role in DEFAULT_USERS:
            exists = db.query(db_models.UserDB).filter_by(username=username).first()
            if exists is None:
                db.add(
                    db_models.UserDB(
                        username=username,
                        password_hash=hash_password(password),
                        role=role,
                    )
                )
        db.commit()
