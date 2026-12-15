"""Version 1 des paramètres de scoring : 60 / 40 / 40 / 10, active."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = sa.table("parametre_scoring", sa.column("version"), sa.column("actif", sa.Boolean))
    # Les seuils viennent des valeurs par défaut du schéma de référence.
    op.execute(table.insert().values(version=1, actif=True))


def downgrade() -> None:
    op.execute("DELETE FROM parametre_scoring WHERE version = 1")
