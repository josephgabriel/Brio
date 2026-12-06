"""sessoes_estudo disciplina_id set null

Revision ID: f6c0e8d15ea1
Revises: 46f9214e181a
Create Date: 2026-12-05 21:54:46.130708

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f6c0e8d15ea1'
down_revision: Union[str, None] = '46f9214e181a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE sessoes_estudo ALTER COLUMN disciplina_id DROP NOT NULL")
    op.execute(
        "ALTER TABLE sessoes_estudo DROP CONSTRAINT IF EXISTS sessoes_estudo_disciplina_id_fkey"
    )
    op.create_foreign_key(
        "sessoes_estudo_disciplina_id_fkey",
        "sessoes_estudo",
        "disciplinas",
        ["disciplina_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("sessoes_estudo_disciplina_id_fkey", "sessoes_estudo", type_="foreignkey")
    op.create_foreign_key(
        "sessoes_estudo_disciplina_id_fkey",
        "sessoes_estudo",
        "disciplinas",
        ["disciplina_id"],
        ["id"],
    )
