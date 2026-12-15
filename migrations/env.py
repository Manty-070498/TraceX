from alembic import context
from backend.schema_v1 import Base
from backend.storage import engine

def run(connection=None):
    options = dict(target_metadata=Base.metadata)
    if connection is None:
        options.update(url="postgresql+psycopg://", literal_binds=True)
    else:
        options.update(connection=connection)
    context.configure(**options)
    with context.begin_transaction():
        context.run_migrations()

if context.is_offline_mode():
    run()
elif "connection" in context.config.attributes:
    run(context.config.attributes["connection"])
else:
    with engine().connect() as conn:
        run(conn)
