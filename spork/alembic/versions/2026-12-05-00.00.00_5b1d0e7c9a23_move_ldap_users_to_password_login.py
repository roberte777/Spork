"""move ldap users to password login

Revision ID: 5b1d0e7c9a23
Revises: c7e2a91b4f58
Create Date: 2026-12-05 00:00:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "5b1d0e7c9a23"
down_revision: str | None = "c7e2a91b4f58"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade():
    # LDAP login is gone. These users keep their accounts and set a password with a reset link.
    # Postgres can't drop an enum value, so the unused 'LDAP' label stays in the authmethod type.
    op.execute("UPDATE users SET auth_method = 'SPORK' WHERE auth_method = 'LDAP'")


def downgrade():
    pass
