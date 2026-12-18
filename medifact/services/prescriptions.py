
from medifact.db.database import get_connection, new_id, now


VALID_VERIFICATION_STATUSES = {
    "Unverified",
    "Needs Review",
    "Verified",
}


def create_prescription(
    patient_id,
    prescription_date,
    prescriber=None,
    source=None,
    original_text=None,
    notes=None,
    medications=None,
    user_name="System",
):
    """
    Create a prescription and its associated medications
    in one database transaction.

    The original prescription wording is preserved.
    No medication doses are calculated or modified.
    """

    if not patient_id:
        raise ValueError("Patient ID is required.")

    if not prescription_date:
        raise ValueError("Prescription date is required.")

    medications = medications or []

    prescription_id = new_id()
    timestamp = now()

    with get_connection() as connection:

        patient = connection.execute(
            "SELECT id FROM patients WHERE id = ?",
            (patient_id,),
        ).fetchone()

        if not patient:
            raise ValueError("Patient not found.")

        connection.execute(
            """
            INSERT INTO prescriptions (
                id,
                patient_id,
                prescription_date,
                prescriber,
                source,
                original_text,
                notes,
                verification_status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prescription_id,
                patient_id,
                str(prescription_date),
                prescriber,
                source,
                original_text,
                notes,
                "Unverified",
                timestamp,
            ),
        )

        medication_ids = []

        for medicine in medications:

            if not isinstance(medicine, dict):
                raise ValueError(
                    "Each medication must be a dictionary."
                )

            medicine_name = str(
                medicine.get("medicine_name") or ""
            ).strip()

            if not medicine_name:
                raise ValueError(
                    "Every medication must have a medicine name."
                )

            medication_id = new_id()

            connection.execute(
                """
                INSERT INTO medications (
                    id,
                    prescription_id,
                    patient_id,
                    medicine_name,
                    strength,
                    dosage,
                    frequency,
                    route,
                    duration,
                    instructions,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    medication_id,
                    prescription_id,
                    patient_id,
                    medicine_name,
                    medicine.get("strength"),
                    medicine.get("dosage"),
                    medicine.get("frequency"),
                    medicine.get("route"),
                    medicine.get("duration"),
                    medicine.get("instructions"),
                    "Active",
                    timestamp,
                ),
            )

            medication_ids.append(medication_id)

        import json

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
                "CREATE",
                "Prescription",
                prescription_id,
                json.dumps({
                    "patient_id": patient_id,
                    "medication_count": len(medication_ids),
                }),
                timestamp,
            ),
        )

    return {
        "prescription_id": prescription_id,
        "medication_ids": medication_ids,
    }


def get_prescription(prescription_id):
    """Retrieve one prescription with its associated medications."""

    with get_connection() as connection:

        prescription = connection.execute(
            """
            SELECT *
            FROM prescriptions
            WHERE id = ?
            """,
            (prescription_id,),
        ).fetchone()

        if not prescription:
            return None

        result = dict(prescription)

        rows = connection.execute(
            """
            SELECT *
            FROM medications
            WHERE prescription_id = ?
            ORDER BY created_at
            """,
            (prescription_id,),
        ).fetchall()

        result["medications"] = [
            dict(row) for row in rows
        ]

        return result


def get_patient_prescriptions(patient_id):
    """Retrieve all prescriptions belonging to one patient."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM prescriptions
            WHERE patient_id = ?
            ORDER BY prescription_date DESC, created_at DESC
            """,
            (patient_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def update_verification_status(
    prescription_id,
    status,
    user_name,
    notes=None,
):
    """
    Record a human review decision.

    'Verified' must only be selected after an authorized
    human has actually checked the prescription.
    """

    if status not in VALID_VERIFICATION_STATUSES:
        raise ValueError("Invalid verification status.")

    if not user_name or not str(user_name).strip():
        raise ValueError("Reviewer name is required.")

    import json

    timestamp = now()

    with get_connection() as connection:

        prescription = connection.execute(
            """
            SELECT id, patient_id
            FROM prescriptions
            WHERE id = ?
            """,
            (prescription_id,),
        ).fetchone()

        if not prescription:
            raise ValueError("Prescription not found.")

        connection.execute(
            """
            UPDATE prescriptions
            SET verification_status = ?
            WHERE id = ?
            """,
            (status, prescription_id),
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
                str(user_name).strip(),
                "PRESCRIPTION_REVIEW",
                "Prescription",
                prescription_id,
                json.dumps({
                    "patient_id": prescription["patient_id"],
                    "verification_status": status,
                    "review_notes": notes,
                }),
                timestamp,
            ),
        )

    return True
