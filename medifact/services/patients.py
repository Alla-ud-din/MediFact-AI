
import json
import uuid

from medifact.db.database import get_connection, new_id, now


# Fields staff are permitted to update through this service.
ALLOWED_UPDATE_FIELDS = {
    "first_name",
    "last_name",
    "date_of_birth",
    "sex",
    "phone",
    "email",
    "address",
    "blood_group",
    "allergies",
    "chronic_conditions",
    "notes",
}


def generate_patient_code():
    """Generate a human-readable, unique patient reference."""
    return f"MF-{uuid.uuid4().hex[:8].upper()}"


def create_patient(
    first_name,
    last_name=None,
    date_of_birth=None,
    sex=None,
    phone=None,
    email=None,
    address=None,
    blood_group=None,
    allergies=None,
    chronic_conditions=None,
    notes=None,
):
    """Register a patient and record the registration in the audit log."""

    first_name = str(first_name or "").strip()

    if not first_name:
        raise ValueError("Patient first name is required.")

    patient_id = new_id()
    patient_code = generate_patient_code()
    timestamp = now()

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO patients (
                id,
                patient_code,
                first_name,
                last_name,
                date_of_birth,
                sex,
                phone,
                email,
                address,
                blood_group,
                allergies,
                chronic_conditions,
                notes,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_id,
                patient_code,
                first_name,
                last_name,
                date_of_birth,
                sex,
                phone,
                email,
                address,
                blood_group,
                allergies,
                chronic_conditions,
                notes,
                timestamp,
                timestamp,
            ),
        )

        # Add registration to the patient's medical history.
        connection.execute(
            """
            INSERT INTO history_events (
                id,
                patient_id,
                event_date,
                event_type,
                title,
                description,
                source,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id(),
                patient_id,
                timestamp[:10],
                "Registration",
                "Patient registered",
                "Patient record created in MediFact.",
                "MediFact",
                timestamp,
            ),
        )

        # Audit registration.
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
                "System",
                "CREATE",
                "Patient",
                patient_id,
                json.dumps({
                    "patient_code": patient_code,
                }),
                timestamp,
            ),
        )

    return patient_id


def get_patient(patient_id):
    """Retrieve one patient by internal ID."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM patients
            WHERE id = ?
            """,
            (patient_id,),
        ).fetchone()

        return dict(row) if row else None


def get_patient_by_code(patient_code):
    """Retrieve one patient by their MediFact reference."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM patients
            WHERE patient_code = ?
            """,
            (patient_code,),
        ).fetchone()

        return dict(row) if row else None


def get_all_patients(limit=500):
    """Retrieve patients, newest registrations first."""

    limit = max(1, min(int(limit), 5000))

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM patients
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        return [dict(row) for row in rows]


def search_patients(search_term):
    """Search patients by name, patient code, phone, or email."""

    search_term = str(search_term or "").strip()

    if not search_term:
        return get_all_patients()

    pattern = f"%{search_term}%"

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM patients
            WHERE
                patient_code LIKE ?
                OR first_name LIKE ?
                OR last_name LIKE ?
                OR phone LIKE ?
                OR email LIKE ?
            ORDER BY created_at DESC
            LIMIT 500
            """,
            (
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
            ),
        ).fetchall()

        return [dict(row) for row in rows]


def update_patient(patient_id, updates):
    """Update permitted patient fields and record the change."""

    if not isinstance(updates, dict):
        raise ValueError("Updates must be provided as a dictionary.")

    clean_updates = {}

    for field, value in updates.items():

        if field not in ALLOWED_UPDATE_FIELDS:
            raise ValueError(f"Field cannot be updated: {field}")

        clean_updates[field] = value

    if not clean_updates:
        raise ValueError("No valid fields were provided.")

    if "first_name" in clean_updates:
        clean_updates["first_name"] = str(
            clean_updates["first_name"] or ""
        ).strip()

        if not clean_updates["first_name"]:
            raise ValueError("Patient first name cannot be empty.")

    timestamp = now()

    with get_connection() as connection:

        existing = connection.execute(
            "SELECT id FROM patients WHERE id = ?",
            (patient_id,),
        ).fetchone()

        if not existing:
            raise ValueError("Patient not found.")

        fields = list(clean_updates.keys())

        assignments = ", ".join(
            f"{field} = ?" for field in fields
        )

        values = [clean_updates[field] for field in fields]

        connection.execute(
            f"""
            UPDATE patients
            SET {assignments}, updated_at = ?
            WHERE id = ?
            """,
            (*values, timestamp, patient_id),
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
                "System",
                "UPDATE",
                "Patient",
                patient_id,
                json.dumps({
                    "updated_fields": fields,
                }),
                timestamp,
            ),
        )

    return True
