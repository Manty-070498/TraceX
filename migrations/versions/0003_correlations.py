from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"

def upgrade():
    op.create_table("correlations",
        sa.Column("login_id", sa.Integer, sa.ForeignKey("events.id"), primary_key=True, autoincrement=False),
        sa.Column("incident_id", sa.Integer, sa.ForeignKey("incidents.id"), unique=True, nullable=False),
        sa.Column("minutes", sa.Integer, nullable=False),
        sa.Column("active", sa.Boolean, nullable=False))

def downgrade():
    raise RuntimeError("Preserve correlation history")
