
import json

from medifact.db.database import get_connection, new_id, now


def create_laboratory_report(
    patient_id,
    report_date,
    laboratory_name=None,
    report_type=None,
    source=None,
    notes=None,
):
    """Create a laboratory report for a patient."""

    if not patient_id or not report_date:
        raise ValueError("Patient ID and report date are required.")

    timestamp = now()
    report_id = new_id()

    with get_connection() as connection:

        patient = connection.execute(
            "SELECT id FROM patients WHERE id = ?",
            (patient_id,),
        ).fetchone()

        if not patient:
            raise ValueError("Patient not found.")

        connection.execute(
            """
            INSERT INTO laboratory_reports (
                id, patient_id, report_date,
                laboratory_name, report_type,
                source, notes, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report_id,
                patient_id,
                report_date,
                laboratory_name,
                report_type,
                source,
                notes,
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
                "LaboratoryReport",
                report_id,
                json.dumps({"patient_id": patient_id}),
                timestamp,
            ),
        )

    return report_id


def add_laboratory_result(
    report_id,
    test_name,
    result_value=None,
    unit=None,
    reference_range=None,
    recorded_interpretation=None,
):
    """Add a result to an existing laboratory report."""

    if not report_id or not test_name:
        raise ValueError("Report ID and test name are required.")

    timestamp = now()
    result_id = new_id()

    with get_connection() as connection:

        report = connection.execute(
            """
            SELECT id, patient_id
            FROM laboratory_reports
            WHERE id = ?
            """,
            (report_id,),
        ).fetchone()

        if not report:
            raise ValueError("Laboratory report not found.")

        connection.execute(
            """
            INSERT INTO laboratory_results (
                id, report_id, patient_id,
                test_name, result_value, unit,
                reference_range, recorded_interpretation,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                result_id,
                report_id,
                report["patient_id"],
                test_name,
                result_value,
                unit,
                reference_range,
                recorded_interpretation,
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
                "LaboratoryResult",
                result_id,
                json.dumps({
                    "report_id": report_id,
                    "test_name": test_name,
                }),
                timestamp,
            ),
        )

    return result_id


def get_patient_laboratory_reports(patient_id):
    """Retrieve all laboratory reports for one patient."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM laboratory_reports
            WHERE patient_id = ?
            ORDER BY report_date DESC
            """,
            (patient_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_report_results(report_id):
    """Retrieve results belonging to one laboratory report."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM laboratory_results
            WHERE report_id = ?
            ORDER BY test_name
            """,
            (report_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_patient_laboratory_history(patient_id):
    """Retrieve all recorded laboratory results for a patient."""

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                lr.*,
                rp.report_date,
                rp.laboratory_name,
                rp.report_type
            FROM laboratory_results lr
            JOIN laboratory_reports rp
                ON rp.id = lr.report_id
            WHERE lr.patient_id = ?
            ORDER BY rp.report_date DESC, lr.test_name
            """,
            (patient_id,),
        ).fetchall()

        return [dict(row) for row in rows]
