
import json

from medifact.db.database import get_connection, new_id, now


def create_safety_flag(
    patient_id,
    flag_type,
    description,
    severity="Review",
):
    """Create a staff-review flag for a patient."""

    if not patient_id or not flag_type or not description:
        raise ValueError("Patient, flag type and description are required.")

    timestamp = now()
    flag_id = new_id()

    with get_connection() as connection:

        patient = connection.execute(
            "SELECT id FROM patients WHERE id = ?",
            (patient_id,),
        ).fetchone()

        if not patient:
            raise ValueError("Patient not found.")

        connection.execute(
            """
            INSERT INTO safety_flags (
                id, patient_id, flag_type, severity,
                description, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, 'Open', ?)
            """,
            (
                flag_id,
                patient_id,
                flag_type,
                severity,
                description,
                timestamp,
            ),
        )

        connection.execute(
            """
            INSERT INTO audit_log (
                id, user_name, action, entity_type,
                entity_id, details, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                "System",
                "CREATE",
                "SafetyFlag",
                flag_id,
                json.dumps({"flag_type": flag_type}),
                timestamp,
            ),
        )

    return flag_id


def get_patient_flags(patient_id):
    """Retrieve safety flags belonging to one patient."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM safety_flags
            WHERE patient_id = ?
            ORDER BY created_at DESC
            """,
            (patient_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_open_flags():
    """Retrieve all flags requiring staff attention."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                sf.*,
                p.patient_code,
                p.first_name,
                p.last_name
            FROM safety_flags sf
            JOIN patients p ON p.id = sf.patient_id
            WHERE sf.status = 'Open'
            ORDER BY sf.created_at DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def review_safety_flag(flag_id, reviewed_by, decision="Reviewed"):
    """Record a staff review decision."""

    if not reviewed_by or not reviewed_by.strip():
        raise ValueError("Reviewer name is required.")

    allowed_decisions = {"Reviewed", "Resolved", "Dismissed"}

    if decision not in allowed_decisions:
        raise ValueError("Invalid review decision.")

    timestamp = now()

    with get_connection() as connection:

        flag = connection.execute(
            "SELECT id FROM safety_flags WHERE id = ?",
            (flag_id,),
        ).fetchone()

        if not flag:
            raise ValueError("Safety flag not found.")

        connection.execute(
            """
            UPDATE safety_flags
            SET status = ?,
                reviewed_by = ?,
                reviewed_at = ?
            WHERE id = ?
            """,
            (
                decision,
                reviewed_by.strip(),
                timestamp,
                flag_id,
            ),
        )

        connection.execute(
            """
            INSERT INTO audit_log (
                id, user_name, action, entity_type,
                entity_id, details, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                reviewed_by.strip(),
                "REVIEW",
                "SafetyFlag",
                flag_id,
                json.dumps({"decision": decision}),
                timestamp,
            ),
        )

    return True


def check_patient_data_quality(patient_id):
    """
    Identify basic missing-information issues.
    These are administrative data-quality checks,
    not clinical safety assessments.
    """

    with get_connection() as connection:

        patient = connection.execute(
            "SELECT * FROM patients WHERE id = ?",
            (patient_id,),
        ).fetchone()

        if not patient:
            raise ValueError("Patient not found.")

        patient = dict(patient)

    issues = []

    required_fields = {
        "date_of_birth": "Date of birth is missing.",
        "sex": "Sex is not documented.",
        "phone": "Contact number is missing.",
    }

    for field, message in required_fields.items():
        if not patient.get(field):
            issues.append({
                "type": "Missing Information",
                "field": field,
                "description": message,
            })

    return issues
