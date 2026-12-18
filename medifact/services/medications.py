
import json

from medifact.db.database import get_connection, new_id, now


VALID_MEDICATION_STATUSES = {
    "Active",
    "Paused",
    "Discontinued",
}

VALID_EVENT_STATUSES = {
    "Taken",
    "Missed",
    "Delayed",
    "Not Recorded",
}


def get_medication(medication_id):
    """Retrieve one medication."""

    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT *
            FROM medications
            WHERE id = ?
            """,
            (medication_id,),
        ).fetchone()

        return dict(row) if row else None


def get_patient_medications(patient_id):
    """Retrieve all medications belonging to one patient."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                m.*,
                p.prescription_date,
                p.prescriber,
                p.verification_status
            FROM medications m
            JOIN prescriptions p
                ON p.id = m.prescription_id
            WHERE m.patient_id = ?
            ORDER BY m.created_at DESC
            """,
            (patient_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def update_medication_status(
    medication_id,
    status,
    user_name="System",
    notes=None,
):
    """Update the documented status of a medication."""

    if status not in VALID_MEDICATION_STATUSES:
        raise ValueError("Invalid medication status.")

    timestamp = now()

    with get_connection() as connection:

        medication = connection.execute(
            """
            SELECT id, patient_id
            FROM medications
            WHERE id = ?
            """,
            (medication_id,),
        ).fetchone()

        if not medication:
            raise ValueError("Medication not found.")

        connection.execute(
            """
            UPDATE medications
            SET status = ?
            WHERE id = ?
            """,
            (status, medication_id),
        )

        connection.execute(
            """
            INSERT INTO audit_log (
                id,
                user_name,
                action,
                entity_type,
                entity_id,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                user_name,
                "MEDICATION_STATUS_UPDATE",
                "Medication",
                medication_id,
                json.dumps({
                    "patient_id": medication["patient_id"],
                    "status": status,
                    "notes": notes,
                }),
                timestamp,
            ),
        )

    return True


def record_medication_event(
    medication_id,
    event_date,
    status,
    event_time=None,
    notes=None,
    user_name="System",
):
    """
    Record a medication event.

    This records what staff document; it does not establish
    that a patient actually took a medication.
    """

    if status not in VALID_EVENT_STATUSES:
        raise ValueError("Invalid medication event status.")

    if not event_date:
        raise ValueError("Event date is required.")

    timestamp = now()
    event_id = new_id()

    with get_connection() as connection:

        medication = connection.execute(
            """
            SELECT id, patient_id
            FROM medications
            WHERE id = ?
            """,
            (medication_id,),
        ).fetchone()

        if not medication:
            raise ValueError("Medication not found.")

        connection.execute(
            """
            INSERT INTO dose_events (
                id,
                medication_id,
                patient_id,
                event_date,
                event_time,
                status,
                notes,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                medication_id,
                medication["patient_id"],
                str(event_date),
                event_time,
                status,
                notes,
                timestamp,
            ),
        )

        connection.execute(
            """
            INSERT INTO audit_log (
                id,
                user_name,
                action,
                entity_type,
                entity_id,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                user_name,
                "MEDICATION_EVENT",
                "Medication",
                medication_id,
                json.dumps({
                    "event_id": event_id,
                    "patient_id": medication["patient_id"],
                    "event_date": str(event_date),
                    "event_time": event_time,
                    "status": status,
                }),
                timestamp,
            ),
        )

    return event_id


def get_medication_events(medication_id):
    """Retrieve the event history for one medication."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM dose_events
            WHERE medication_id = ?
            ORDER BY event_date DESC, event_time DESC, created_at DESC
            """,
            (medication_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_patient_medication_events(patient_id):
    """Retrieve all medication events for one patient."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                d.*,
                m.medicine_name
            FROM dose_events d
            JOIN medications m
                ON m.id = d.medication_id
            WHERE d.patient_id = ?
            ORDER BY d.event_date DESC, d.created_at DESC
            """,
            (patient_id,),
        ).fetchall()

        return [dict(row) for row in rows]
