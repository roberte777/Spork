"""rename mealie auth method to spork

Revision ID: c7e2a91b4f58
Revises: a136609cde0f
Create Date: 2026-12-04 00:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "c7e2a91b4f58"
down_revision: str | None = "a136609cde0f"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def _rename_auth_method(old: str, new: str) -> None:
    if op.get_context().dialect.name == "postgresql":
        # the column default follows the renamed value
        op.execute(f"ALTER TYPE authmethod RENAME VALUE '{old}' TO '{new}'")
        return

    op.execute(f"UPDATE users SET auth_method = '{new}' WHERE auth_method = '{old}'")
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column(
            "auth_method",
            existing_type=sa.Enum(new, "LDAP", "OIDC", "REVERSE_PROXY", name="authmethod"),
            existing_nullable=False,
            server_default=new,
        )


def upgrade():
    _rename_auth_method("MEALIE", "SPORK")


def downgrade():
    _rename_auth_method("SPORK", "MEALIE")
