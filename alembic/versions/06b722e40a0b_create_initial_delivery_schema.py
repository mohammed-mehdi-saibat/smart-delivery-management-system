"""create initial delivery schema

Revision ID: 06b722e40a0b
Revises:
Create Date: 2026-12-21 07:14:01.770248

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ENUM

# revision identifiers, used by Alembic.
revision: str = "06b722e40a0b"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


statut_colis = ENUM(
    "cree",
    "collecte",
    "en_stock",
    "en_transit",
    "livre",
    name="statut_colis",
    create_type=False,
)


priorite_colis = ENUM(
    "basse", "normale", "haute", name="priorite_colis", create_type=False
)


def upgrade() -> None:
    statut_colis.create(op.get_bind())
    priorite_colis.create(op.get_bind())
    op.create_table(
        "clients_expediteurs",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("nom", sa.String(), nullable=False),
        sa.Column("prenom", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("telephone", sa.String(), nullable=False),
        sa.Column("adresse", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "destinataires",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("nom", sa.String(), nullable=False),
        sa.Column("prenom", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("telephone", sa.String(), nullable=False),
        sa.Column("adresse", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "zones",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("nom", sa.String(), nullable=False),
        sa.Column("code_postal", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "livreurs",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("nom", sa.String(), nullable=False),
        sa.Column("prenom", sa.String(), nullable=False),
        sa.Column("telephone", sa.String(), nullable=False),
        sa.Column("vehicule", sa.String(), nullable=False),
        sa.Column("id_zone", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_livreurs_id_zone"), "livreurs", ["id_zone"], unique=False)
    op.create_table(
        "colis",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("poids", sa.Numeric(precision=10, scale=3), nullable=False),
        sa.Column("statut", statut_colis, nullable=False),
        sa.Column("priorite", priorite_colis, nullable=False),
        sa.Column("ville_destination", sa.String(length=100), nullable=False),
        sa.Column("id_livreur", sa.Integer(), nullable=True),
        sa.Column("id_client_expediteur", sa.Integer(), nullable=False),
        sa.Column("id_destinataire", sa.Integer(), nullable=False),
        sa.Column("id_zone", sa.Integer(), nullable=False),
        sa.Column(
            "date_creation",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "poids > 0 AND poids < 'Infinity'::numeric", name="ck_colis_poids"
        ),
        sa.ForeignKeyConstraint(
            ["id_client_expediteur"], ["clients_expediteurs.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["id_destinataire"], ["destinataires.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["id_livreur"], ["livreurs.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_colis_id_client_expediteur"),
        "colis",
        ["id_client_expediteur"],
        unique=False,
    )
    op.create_index(
        op.f("ix_colis_id_destinataire"), "colis", ["id_destinataire"], unique=False
    )
    op.create_index(op.f("ix_colis_id_livreur"), "colis", ["id_livreur"], unique=False)
    op.create_index(op.f("ix_colis_id_zone"), "colis", ["id_zone"], unique=False)
    op.create_table(
        "historique_livraison",
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("id_colis", sa.Integer(), nullable=False),
        sa.Column("statut", statut_colis, nullable=False),
        sa.Column(
            "date_changement",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("commentaire", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["id_colis"], ["colis.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_historique_livraison_id_colis"),
        "historique_livraison",
        ["id_colis"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("historique_livraison")
    op.drop_table("colis")
    op.drop_table("livreurs")
    op.drop_table("zones")
    op.drop_table("destinataires")
    op.drop_table("clients_expediteurs")
    priorite_colis.drop(op.get_bind())
    statut_colis.drop(op.get_bind())
