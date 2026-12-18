
SCHEMA_VERSION = 2

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY,
    patient_code TEXT UNIQUE NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT,
    date_of_birth TEXT,
    sex TEXT,
    phone TEXT,
    email TEXT,
    address TEXT,
    blood_group TEXT,
    allergies TEXT,
    chronic_conditions TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prescriptions (
    id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    prescription_date TEXT NOT NULL,
    prescriber TEXT,
    source TEXT,
    original_text TEXT,
    notes TEXT,
    verification_status TEXT DEFAULT 'Unverified',
    created_at TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS medications (
    id TEXT PRIMARY KEY,
    prescription_id TEXT NOT NULL,
    patient_id TEXT NOT NULL,
    medicine_name TEXT NOT NULL,
    strength TEXT,
    dosage TEXT,
    frequency TEXT,
    route TEXT,
    duration TEXT,
    instructions TEXT,
    status TEXT DEFAULT 'Active',
    created_at TEXT NOT NULL,
    FOREIGN KEY (prescription_id) REFERENCES prescriptions(id),
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS dose_events (
    id TEXT PRIMARY KEY,
    medication_id TEXT NOT NULL,
    patient_id TEXT NOT NULL,
    event_date TEXT NOT NULL,
    event_time TEXT,
    status TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (medication_id) REFERENCES medications(id),
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS history_events (
    id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    event_date TEXT NOT NULL,
    event_type TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    source TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS laboratory_reports (
    id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    report_date TEXT NOT NULL,
    laboratory_name TEXT,
    report_type TEXT,
    source TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS laboratory_results (
    id TEXT PRIMARY KEY,
    report_id TEXT NOT NULL,
    patient_id TEXT NOT NULL,
    test_name TEXT NOT NULL,
    result_value TEXT,
    unit TEXT,
    reference_range TEXT,
    recorded_interpretation TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (report_id) REFERENCES laboratory_reports(id),
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS safety_flags (
    id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    flag_type TEXT NOT NULL,
    severity TEXT DEFAULT 'Review',
    description TEXT NOT NULL,
    status TEXT DEFAULT 'Open',
    reviewed_by TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id TEXT PRIMARY KEY,
    user_name TEXT,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,
    details TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS app_metadata (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE INDEX IF NOT EXISTS idx_prescriptions_patient
ON prescriptions(patient_id);

CREATE INDEX IF NOT EXISTS idx_medications_patient
ON medications(patient_id);

CREATE INDEX IF NOT EXISTS idx_dose_events_medication
ON dose_events(medication_id);

CREATE INDEX IF NOT EXISTS idx_history_patient
ON history_events(patient_id);

CREATE INDEX IF NOT EXISTS idx_laboratory_patient
ON laboratory_reports(patient_id);

CREATE INDEX IF NOT EXISTS idx_safety_patient
ON safety_flags(patient_id);
"""
