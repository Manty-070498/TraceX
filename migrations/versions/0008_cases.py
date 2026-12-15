from alembic import op

revision = "0008"
down_revision = "0007"

def upgrade():
    op.execute("""
        CREATE TABLE case_history (
            incident_id integer REFERENCES incidents(id),
            version integer CHECK(version > 0),
            owner text NOT NULL,
            priority text NOT NULL,
            severity text NOT NULL,
            state text NOT NULL,
            note text NOT NULL,
            attachment integer REFERENCES evidence(id),
            actor text NOT NULL DEFAULT 'analyst',
            created TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (incident_id, version),
            UNIQUE (incident_id, attachment)
        )
    """)

def downgrade():
    raise RuntimeError("Preserve investigation history")


