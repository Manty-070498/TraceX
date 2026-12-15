from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"

def upgrade():
    op.create_table("attack_reviews",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("incident_id",sa.Integer,sa.ForeignKey("incidents.id"),nullable=False),
        sa.Column("event_id",sa.Integer,sa.ForeignKey("events.id"),nullable=False),
        sa.Column("ruleset",sa.Text,nullable=False),
        sa.Column("technique",sa.Text,nullable=False),
        sa.Column("analyst",sa.Text,nullable=False),
        sa.Column("note",sa.Text,nullable=False),
        sa.Column("created",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    op.create_index("ix_reviews_case","attack_reviews",["incident_id","event_id","id"])
    if op.get_bind().dialect.name=="postgresql":
        op.execute("""CREATE TRIGGER protect_attack_reviews BEFORE UPDATE OR DELETE OR TRUNCATE
            ON attack_reviews FOR EACH STATEMENT EXECUTE FUNCTION tracex_protect_records()""")

def downgrade():
    raise RuntimeError("Preserve analyst review history")
