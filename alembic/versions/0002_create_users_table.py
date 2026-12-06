"""create users table

Revision ID: 0002
Revises: 0001
"""
import hashlib
import secrets
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PBKDF2_ITERATIONS = 120_000

users_table = sa.table(
    "users",
    sa.column("username", sa.String()),
    sa.column("password_hash", sa.String()),
    sa.column("role", sa.String()),
)


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}:{digest.hex()}"


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    # init_db() 可能已经用 create_all 建过这张表（测试路径）。
    if "users" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("username", sa.String(), nullable=False),
            sa.Column("password_hash", sa.String(), nullable=False),
            sa.Column("role", sa.String(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("username"),
            sqlite_autoincrement=True,
        )
    existing = {row[0] for row in bind.execute(sa.select(users_table.c.username))}
    if "admin" not in existing:
        op.bulk_insert(
            users_table,
            [
                {
                    "username": "admin",
                    "password_hash": _hash_password("secret"),
                    "role": "admin",
                }
            ],
        )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("users")
