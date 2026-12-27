
"""add case insensitive unique indexes for users

Revision ID: 9ff70ca0dcc3
Revises: a65494c0a36f
"""

import sqlalchemy as sa
from alembic import op


revision = "9ff70ca0dcc3"
down_revision = "a65494c0a36f"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "uq_users_username_lower",
        "users",
        [sa.text("lower(username)")],
        unique=True
    )

    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True
    )


def downgrade():
    op.drop_index(
        "uq_users_email_lower",
        table_name="users"
    )

    op.drop_index(
        "uq_users_username_lower",
        table_name="users"
    )
