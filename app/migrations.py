"""Idempotent schema updates for the independent prototype database."""

from sqlalchemy import text

from .db import engine


def upgrade():
    with engine.begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(247591)"))
        connection.execute(text("""
            DO $$ BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint WHERE conname = 'ck_users_role' AND conrelid = 'users'::regclass
                ) THEN
                    ALTER TABLE users ADD CONSTRAINT ck_users_role
                        CHECK (role IN ('patient', 'doctor', 'researcher', 'reviewer'));
                END IF;
                ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
            END $$;
        """))
        connection.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS specialization VARCHAR(120)"))
        connection.execute(text("ALTER TABLE appointments ADD COLUMN IF NOT EXISTS consultation_type VARCHAR(16) NOT NULL DEFAULT 'in_person'"))
        connection.execute(text("ALTER TABLE appointments ADD COLUMN IF NOT EXISTS meeting_id VARCHAR(64)"))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_appointments_meeting_id ON appointments (meeting_id)"))
        connection.execute(text("ALTER TABLE appointments DROP CONSTRAINT IF EXISTS appointments_doctor_id_starts_at_key"))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_appointments_booked_slot ON appointments (doctor_id, starts_at) WHERE status = 'booked'"))
