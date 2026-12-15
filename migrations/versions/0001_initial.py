from alembic import op
from backend.schema_v1 import Base

revision = "0001"
down_revision = None

def upgrade():
    bind = op.get_bind()
    Base.metadata.create_all(bind, checkfirst=False)
    if bind.dialect.name == "postgresql":
        op.execute("""CREATE FUNCTION tracex_protect_records() RETURNS trigger
                      LANGUAGE plpgsql AS $$ BEGIN
                      RAISE EXCEPTION 'Evidence and custody records are append-only';
                      END; $$""")
        for table in ("evidence","custody"):
            op.execute(f"""CREATE TRIGGER protect_{table}
                BEFORE UPDATE OR DELETE OR TRUNCATE ON {table}
                FOR EACH STATEMENT EXECUTE FUNCTION tracex_protect_records()""")

def downgrade():
    raise RuntimeError("Automatic removal disabled to preserve evidence")
