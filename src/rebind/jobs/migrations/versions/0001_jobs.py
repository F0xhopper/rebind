"""Jobs, and the answers given to idempotency keys."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("book", sa.String(100), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("options", sa.JSON, nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("reason", sa.String(40)),
        sa.Column("error", sa.JSON),
        sa.Column("cancel", sa.Boolean, nullable=False),
        sa.Column("worker", sa.String(60)),
        sa.Column("lease_until", sa.Float, nullable=False),
        sa.Column("tries", sa.Integer, nullable=False),
        sa.Column("created", sa.Float, nullable=False),
        sa.Column("finished", sa.Float),
    )
    op.create_index("ix_jobs_book", "jobs", ["book"])
    op.create_index(
        "one_active_job_per_book", "jobs", ["book"], unique=True, sqlite_where=sa.text("state IN ('queued', 'running')")
    )
    op.create_table(
        "once",
        sa.Column("key", sa.String(300), primary_key=True),
        sa.Column("body", sa.String(64), nullable=False),
        sa.Column("status", sa.Integer),
        sa.Column("answer", sa.JSON),
        sa.Column("created", sa.Float, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("once")
    op.drop_table("jobs")
