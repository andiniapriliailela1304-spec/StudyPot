"""Create the StudySpot relational schema.

Revision ID: 0001_initial_schema
Revises:
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="student"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("role IN ('student', 'admin')", name="ck_users_role"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "study_places",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("district", sa.String(length=100)),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("facilities", sa.Text()),
        sa.Column("access_type", sa.String(length=30), nullable=False, server_default="public"),
        sa.Column("total_seats", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("phone", sa.String(length=30)),
        sa.Column("website", sa.String(length=255)),
        sa.Column("verification_status", sa.String(length=30), nullable=False, server_default="unverified"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint(
            "verification_status IN ('unverified', 'verified', 'rejected')",
            name="ck_study_places_verification_status",
        ),
        sa.CheckConstraint("total_seats >= 0", name="ck_study_places_total_seats"),
    )
    op.create_index("ix_study_places_id", "study_places", ["id"])

    op.create_table(
        "criteria",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("type", sa.String(length=20), nullable=False),
        sa.CheckConstraint("weight > 0 AND weight <= 1", name="ck_criteria_weight"),
        sa.CheckConstraint("type IN ('benefit', 'cost')", name="ck_criteria_type"),
    )
    op.create_index("ix_criteria_id", "criteria", ["id"])

    op.create_table(
        "seats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("study_places.id"), nullable=False),
        sa.Column("seat_number", sa.String(length=20), nullable=False),
        sa.Column("qr_token", sa.String(length=255), nullable=False, unique=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="available"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("place_id", "seat_number", name="uq_seats_place_number"),
        sa.CheckConstraint(
            "status IN ('available', 'occupied')",
            name="ck_seats_status",
        ),
    )
    op.create_index("ix_seats_id", "seats", ["id"])
    op.create_index("ix_seats_place_status", "seats", ["place_id", "status"])

    op.create_table(
        "study_checkins",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("seat_id", sa.Integer(), sa.ForeignKey("seats.id"), nullable=False),
        sa.Column("checkin_time", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("checkout_time", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.CheckConstraint(
            "status IN ('active', 'completed', 'expired')",
            name="ck_study_checkins_status",
        ),
    )
    op.create_index("ix_study_checkins_id", "study_checkins", ["id"])
    op.create_index(
        "uq_study_checkins_active_user",
        "study_checkins",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
        sqlite_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "uq_study_checkins_active_seat",
        "study_checkins",
        ["seat_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
        sqlite_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_study_checkins_status_expiry",
        "study_checkins",
        ["status", "expires_at"],
    )

    op.create_table(
        "checkin_extensions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("checkin_id", sa.Integer(), sa.ForeignKey("study_checkins.id"), nullable=False),
        sa.Column("old_expiry", sa.DateTime(timezone=True), nullable=False),
        sa.Column("new_expiry", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint(
            "new_expiry > old_expiry",
            name="ck_extension_expiry_order",
        ),
    )
    op.create_index("ix_checkin_extensions_id", "checkin_extensions", ["id"])

    op.create_table(
        "place_scores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("place_id", sa.Integer(), sa.ForeignKey("study_places.id"), nullable=False),
        sa.Column("criteria_id", sa.Integer(), sa.ForeignKey("criteria.id"), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.UniqueConstraint(
            "place_id",
            "criteria_id",
            name="uq_place_scores_place_criteria",
        ),
        sa.CheckConstraint("score >= 1 AND score <= 5", name="ck_place_scores_range"),
    )
    op.create_index("ix_place_scores_id", "place_scores", ["id"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("activity", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_audit_logs_id", "audit_logs", ["id"])
    op.create_index("ix_audit_logs_user_created", "audit_logs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("place_scores")
    op.drop_table("checkin_extensions")
    op.drop_table("study_checkins")
    op.drop_table("seats")
    op.drop_table("criteria")
    op.drop_table("study_places")
    op.drop_table("users")
