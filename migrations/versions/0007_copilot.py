from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"

def upgrade():
    op.create_table("copilot_turns",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("thread",sa.String(36),nullable=False),
        sa.Column("incident",sa.Integer,sa.ForeignKey("incidents.id")),
        sa.Column("question",sa.Text,nullable=False),
        sa.Column("answer",sa.Text,nullable=False),
        sa.Column("mode",sa.Text,nullable=False),
        sa.Column("created",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index("ix_copilot_thread","copilot_turns",["thread","id"])

def downgrade():
    raise RuntimeError("Preserve local conversation history")
