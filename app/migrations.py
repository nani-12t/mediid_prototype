"""Idempotent schema updates for the independent prototype database."""

from sqlalchemy import text

from .db import engine


def upgrade():
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE appointments DROP CONSTRAINT IF EXISTS appointments_doctor_id_starts_at_key"))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_appointments_booked_slot ON appointments (doctor_id, starts_at) WHERE status = 'booked'"))
