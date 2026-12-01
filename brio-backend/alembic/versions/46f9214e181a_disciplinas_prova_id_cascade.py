"""disciplinas prova_id cascade

Revision ID: 46f9214e181a
Revises: 207d56c55a21
Create Date: 2026-12-01 18:32:16.415320

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '46f9214e181a'
down_revision: Union[str, None] = '207d56c55a21'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("disciplinas_prova_id_fkey", "disciplinas", type_="foreignkey")
    op.create_foreign_key(
        "disciplinas_prova_id_fkey",
        "disciplinas",
        "provas",
        ["prova_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("disciplinas_prova_id_fkey", "disciplinas", type_="foreignkey")
    op.create_foreign_key(
        "disciplinas_prova_id_fkey", "disciplinas", "provas", ["prova_id"], ["id"]
    )
