"""Ephemeral reader health. Never restore a stale connection as live."""
from alembic import op
import sqlalchemy as sa

revision="0006"
down_revision="0005"

def upgrade():
    op.create_table("reader_status",
        sa.Column("id",sa.Integer,primary_key=True,autoincrement=False),
        sa.Column("manager",sa.Text,nullable=False),
        sa.Column("state",sa.Text,nullable=False),
        sa.Column("message",sa.Text,nullable=False),
        sa.Column("updated",sa.DateTime(timezone=True),nullable=False))

def downgrade():
    op.drop_table("reader_status")
