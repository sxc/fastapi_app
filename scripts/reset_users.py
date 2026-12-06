"""Create demo users when they are missing.

Run from the project root:  python -m scripts.reset_users
"""
from app.database import SessionLocal, init_db
from app.db_models import UserDB
from app.services.auth_service import ADMIN_ROLE, DEFAULT_ROLE, hash_password

DEMO_USERS = (
    ("alice", "password123", DEFAULT_ROLE),
    ("bob", "secret", ADMIN_ROLE),
)


def main() -> None:
    init_db()
    with SessionLocal() as db:
        existing = {user.username for user in db.query(UserDB).all()}
        for username, password, role in DEMO_USERS:
            if username not in existing:
                db.add(
                    UserDB(
                        username=username,
                        password_hash=hash_password(password),
                        role=role,
                    )
                )
        db.commit()
    print("Users created successfully.")


if __name__ == "__main__":
    main()
