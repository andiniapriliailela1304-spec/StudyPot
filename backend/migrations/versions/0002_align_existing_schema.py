"""Align constraints and indexes on the pre-existing StudySpot schema.

Revision ID: 0002_align_existing_schema
Revises: 0001_initial_schema
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_align_existing_schema"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Check constraints: data was checked before this migration.
    op.create_check_constraint("ck_users_role", "users", "role IN ('student', 'admin')")
    op.create_check_constraint(
        "ck_study_places_verification_status", "study_places",
        "verification_status IN ('unverified', 'verified', 'rejected')",
    )
    op.create_check_constraint("ck_study_places_total_seats", "study_places", "total_seats >= 0")
    op.create_check_constraint("ck_criteria_weight", "criteria", "weight > 0 AND weight <= 1")
    op.create_check_constraint("ck_criteria_type", "criteria", "type IN ('benefit', 'cost')")
    op.create_check_constraint("ck_seats_status", "seats", "status IN ('available', 'occupied')")
    op.create_check_constraint(
        "ck_study_checkins_status", "study_checkins",
        "status IN ('active', 'completed', 'expired')",
    )
    op.create_check_constraint(
        "ck_extension_expiry_order", "checkin_extensions", "new_expiry > old_expiry"
    )
    op.create_check_constraint(
        "ck_place_scores_range", "place_scores", "score >= 1 AND score <= 5"
    )

    # Unique constraints: duplicates were checked before this migration.
    op.create_unique_constraint("uq_seats_place_number", "seats", ["place_id", "seat_number"])
    op.create_unique_constraint(
        "uq_place_scores_place_criteria", "place_scores", ["place_id", "criteria_id"]
    )

    # Indexes used by the application.
    op.create_index("ix_seats_place_status", "seats", ["place_id", "status"])
    op.create_index(
        "uq_study_checkins_active_user", "study_checkins", ["user_id"],
        unique=True, postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "uq_study_checkins_active_seat", "study_checkins", ["seat_id"],
        unique=True, postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        "ix_study_checkins_status_expiry", "study_checkins", ["status", "expires_at"]
    )
    op.create_index("ix_audit_logs_user_created", "audit_logs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_user_created", table_name="audit_logs")
    op.drop_index("ix_study_checkins_status_expiry", table_name="study_checkins")
    op.drop_index("uq_study_checkins_active_seat", table_name="study_checkins")
    op.drop_index("uq_study_checkins_active_user", table_name="study_checkins")
    op.drop_index("ix_seats_place_status", table_name="seats")
    op.drop_constraint("uq_place_scores_place_criteria", "place_scores", type_="unique")
    op.drop_constraint("uq_seats_place_number", "seats", type_="unique")
    op.drop_constraint("ck_place_scores_range", "place_scores", type_="check")
    op.drop_constraint("ck_extension_expiry_order", "checkin_extensions", type_="check")
    op.drop_constraint("ck_study_checkins_status", "study_checkins", type_="check")
    op.drop_constraint("ck_seats_status", "seats", type_="check")
    op.drop_constraint("ck_criteria_type", "criteria", type_="check")
    op.drop_constraint("ck_criteria_weight", "criteria", type_="check")
    op.drop_constraint("ck_study_places_total_seats", "study_places", type_="check")
    op.drop_constraint("ck_study_places_verification_status", "study_places", type_="check")
    op.drop_constraint("ck_users_role", "users", type_="check")
