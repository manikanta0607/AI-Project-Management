"""Add employee account invitations.

Revision ID: 0009_employee_invitations
Revises: 0008_client_portal
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa


revision = "0009_employee_invitations"
down_revision = "0008_client_portal"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "employee_invitations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["employee_id"], ["employees.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash", name="uq_employee_invitations_token_hash"),
    )
    op.create_index("ix_employee_invitations_organization_id", "employee_invitations", ["organization_id"])
    op.create_index("ix_employee_invitations_employee_id", "employee_invitations", ["employee_id"])


def downgrade() -> None:
    op.drop_table("employee_invitations")
