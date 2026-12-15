from alembic import op
import sqlalchemy as sa

revision="0009"
down_revision="0008"

def upgrade():
    op.execute("CREATE TABLE role_keys (username TEXT PRIMARY KEY, digest TEXT NOT NULL)")
    op.execute("CREATE TABLE notice_reads (username TEXT, notice TEXT, PRIMARY KEY(username,notice))")
    op.create_table("audit_log",sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("created",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.Column("actor",sa.Text,nullable=False),sa.Column("action",sa.Text,nullable=False),
        sa.Column("status",sa.Integer,nullable=False))

def downgrade():
    raise RuntimeError("Preserve audit history")

