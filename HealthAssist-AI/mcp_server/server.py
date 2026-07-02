import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'records.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Tool 1: get_doctor_list
def get_doctor_list(specialty=None):
    """Fetch doctors, optionally filtered by specialty."""
    conn = get_db_connection()
    if specialty:
        doctors = conn.execute('SELECT * FROM doctors WHERE specialty LIKE ?', ('%' + specialty + '%',)).fetchall()
    else:
        doctors = conn.execute('SELECT * FROM doctors').fetchall()
    conn.close()
    return [dict(ix) for ix in doctors]

# Tool 2: get_hospital_info
def get_hospital_info(doctor_id):
    """Fetch hospital and availability info for a specific doctor."""
    conn = get_db_connection()
    doctor = conn.execute('SELECT hospital, availability FROM doctors WHERE id = ?', (doctor_id,)).fetchone()
    conn.close()
    if doctor:
        return dict(doctor)
    return None

# Tool 3: save_health_record
def save_health_record(patient_name, symptoms, diagnosis, severity, date_recorded):
    """Save a new health record."""
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO health_records (patient_name, symptoms, diagnosis, severity, date_recorded) VALUES (?, ?, ?, ?, ?)',
        (patient_name, symptoms, diagnosis, severity, date_recorded)
    )
    conn.commit()
    conn.close()
    return True

# Tool 4: get_health_records
def get_health_records(patient_name):
    """Retrieve all health records for a specific patient."""
    conn = get_db_connection()
    records = conn.execute('SELECT * FROM health_records WHERE patient_name = ?', (patient_name,)).fetchall()
    conn.close()
    return [dict(ix) for ix in records]

# Extra tool for booking appointments
def book_appointment(patient_name, doctor_id, date, time):
    """Book an appointment."""
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO appointments (patient_name, doctor_id, date, time, status) VALUES (?, ?, ?, ?, ?)',
        (patient_name, doctor_id, date, time, 'Scheduled')
    )
    conn.commit()
    conn.close()
    return True

# Extra tool for retrieving appointments
def get_appointments(patient_name):
    """Retrieve all appointments for a specific patient."""
    conn = get_db_connection()
    appointments = conn.execute('''
        SELECT a.id, a.date, a.time, a.status, d.name as doctor_name, d.specialty, d.hospital
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        WHERE a.patient_name = ?
    ''', (patient_name,)).fetchall()
    conn.close()
    return [dict(ix) for ix in appointments]

# Tool 5: save_document_analysis
def save_document_analysis(patient_name, file_name, file_type, analysis_json, date_recorded):
    """Save a document analysis record."""
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO document_analyses (patient_name, file_name, file_type, analysis_json, date_recorded) VALUES (?, ?, ?, ?, ?)',
        (patient_name, file_name, file_type, analysis_json, date_recorded)
    )
    conn.commit()
    conn.close()
    return True

# Tool 6: get_document_analyses
def get_document_analyses(patient_name):
    """Retrieve all document analyses for a specific patient."""
    conn = get_db_connection()
    records = conn.execute('SELECT * FROM document_analyses WHERE patient_name = ?', (patient_name,)).fetchall()
    conn.close()
    return [dict(ix) for ix in records]

# Tool 7: save_analytics_log
def save_analytics_log(activity_type, patient_name, age, gender, input_data, primary_diagnosis, confidence, severity, specialist, emergency_flag, timestamp):
    """Save an activity log to the database for the executive dashboard and patient history."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
        'INSERT INTO analytics_log (activity_type, patient_name, age, gender, input_data, primary_diagnosis, confidence, severity, specialist, emergency_flag, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (activity_type, patient_name, age, gender, input_data, primary_diagnosis, confidence, severity, specialist, emergency_flag, timestamp)
        )
    return "Analytics log saved successfully"

# Tool 8: get_all_analytics
def get_all_analytics():
    """Retrieve all analytics logs."""
    conn = get_db_connection()
    records = conn.execute('SELECT * FROM analytics_log').fetchall()
    conn.close()
    return [dict(ix) for ix in records]
