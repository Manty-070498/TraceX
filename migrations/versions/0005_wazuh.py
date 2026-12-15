from alembic import op
import sqlalchemy as sa
revision="0005"
down_revision="0004"

def upgrade():
    op.create_table("wazuh_alerts",
        sa.Column("event_id",sa.Integer,sa.ForeignKey("events.id"),primary_key=True,autoincrement=False),
        *[sa.Column(k,sa.Text,nullable=False) for k in ("manager","agent_id","alert_id","rule_id","description","severity")],
        sa.Column("level",sa.Integer,nullable=False),
        sa.CheckConstraint("level BETWEEN 0 AND 16"))
    op.create_index("ix_wazuh_agent_rule","wazuh_alerts",["agent_id","rule_id"])

def downgrade():
    raise RuntimeError("Preserve alert provenance")
