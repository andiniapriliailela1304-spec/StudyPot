"""Compatibility revision after the initial schema migration.

Revision ID: 0002_align_existing_schema
Revises: 0001_initial_schema

The initial migration (0001_initial_schema) already creates all constraints
and indexes required by the current SQLAlchemy models. Re-creating them here
causes duplicate-object errors on a clean database.

This no-op revision is retained so databases that have already recorded
revision 0002 keep a continuous Alembic history.
"""
from alembic import op  # noqa: F401


revision = "0002_align_existing_schema"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """No schema changes are needed; 0001 creates the complete schema."""
    pass


def downgrade() -> None:
    """Keep the schema intact; 0001 owns creation and removal of all objects."""
    pass
