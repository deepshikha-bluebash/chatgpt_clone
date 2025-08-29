from logging.config import fileConfig
import os
from alembic import context
from sqlalchemy import engine_from_config, pool
from dotenv import load_dotenv
from app.database.models import Base
target_metadata = Base.metadata

# ------------------------
# Load environment variables
# ------------------------
load_dotenv()

# Import your Base
from app.database.models import Base

# ------------------------
# Alembic Config
# ------------------------
config = context.config
fileConfig(config.config_file_name)

# ------------------------
# Target Metadata for 'autogenerate'
# ------------------------
target_metadata = Base.metadata

# ------------------------
# Use DATABASE_URL from .env (same as db.py)
# ------------------------
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not set in .env file!")


def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        {"sqlalchemy.url": DATABASE_URL},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
