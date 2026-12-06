"""regras de exclusao: materias, conteudos e provas

Revision ID: a08f469f9631
Revises: f6c0e8d15ea1
Create Date: 2026-12-05 22:18:33.896674

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a08f469f9631'
down_revision: Union[str, None] = 'f6c0e8d15ea1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


REGRAS = [
    ("topicos", "disciplina_id", "disciplinas", "CASCADE"),
    ("cronograma", "disciplina_id", "disciplinas", "CASCADE"),
    ("sessoes_estudo", "disciplina_id", "disciplinas", "SET NULL"),
    ("sessoes_estudo", "topico_id", "topicos", "SET NULL"),
    ("revisoes", "topico_id", "topicos", "CASCADE"),
    ("anotacoes", "topico_id", "topicos", "CASCADE"),
    ("anotacao_versoes", "anotacao_id", "anotacoes", "CASCADE"),
    # Materiais de IA contam na cota mensal: NUNCA cascade, senão apagar devolve a geração
    ("materiais_estudo", "topico_id", "topicos", "SET NULL"),
    # Apagar a prova apaga as matérias dela (apague esta linha se não quiser isso)
    ("disciplinas", "prova_id", "provas", "CASCADE"),
]


def upgrade() -> None:
    inspetor = sa.inspect(op.get_bind())
    tabelas = set(inspetor.get_table_names())

    for tabela, coluna, pai, regra in REGRAS:
        if tabela not in tabelas or pai not in tabelas:
            print(f"[pulado] {tabela}.{coluna}: a tabela não existe")
            continue

        colunas = {c["name"]: c for c in inspetor.get_columns(tabela)}
        if coluna not in colunas:
            print(f"[pulado] {tabela}.{coluna}: a coluna não existe")
            continue

        for fk in inspetor.get_foreign_keys(tabela):
            if fk["constrained_columns"] == [coluna] and fk["referred_table"] == pai:
                op.drop_constraint(fk["name"], tabela, type_="foreignkey")

        if regra == "SET NULL" and not colunas[coluna]["nullable"]:
            op.alter_column(tabela, coluna, existing_type=sa.Integer(), nullable=True)

        op.create_foreign_key(
            f"{tabela}_{coluna}_fkey", tabela, pai, [coluna], ["id"], ondelete=regra
        )
        print(f"[ok] {tabela}.{coluna} -> {pai}: {regra}")


def downgrade() -> None:
    # Não revertemos de propósito: voltar para "bloquear ao apagar" reintroduz o erro 500.
    pass