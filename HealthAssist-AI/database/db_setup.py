import sqlite3
import os

def init_db():
    # Ensure the database directory exists
    os.makedirs(os.path.dirname(__file__), exist_ok=True)
    db_path = os.path.join(os.path.dirname(__file__), 'records.db')
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create Doctors table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialty TEXT NOT NULL,
        hospital TEXT NOT NULL,
        availability TEXT NOT NULL
    )
    ''')
    
    # Create Appointments table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT NOT NULL,
        doctor_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        time TEXT NOT NULL,
        status TEXT DEFAULT 'Scheduled',
        FOREIGN KEY (doctor_id) REFERENCES doctors (id)
    )
    ''')
    
    # Create Health Records table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS health_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT NOT NULL,
        symptoms TEXT NOT NULL,
        diagnosis TEXT NOT NULL,
        severity TEXT NOT NULL,
        date_recorded TEXT NOT NULL
    )
    ''')
    
    # Create Document Analyses table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS document_analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT NOT NULL,
        file_name TEXT NOT NULL,
        file_type TEXT NOT NULL,
        analysis_json TEXT NOT NULL,
        date_recorded TEXT NOT NULL
    )
    ''')
    
    # Create Analytics Log table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS analytics_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        activity_type TEXT NOT NULL,
        patient_name TEXT,
        age TEXT,
        gender TEXT,
        input_data TEXT,
        primary_diagnosis TEXT,
        confidence INTEGER,
        severity TEXT,
        specialist TEXT,
        emergency_flag INTEGER,
        timestamp TEXT NOT NULL
    )
    ''')
    
    # Insert Demo Doctors
    cursor.execute("SELECT COUNT(*) FROM doctors")
    if cursor.fetchone()[0] == 0:
        demo_doctors = [
            ("Dr. Alice Smith", "General Physician", "City Health Clinic", "Mon-Fri, 9am-5pm"),
            ("Dr. Bob Johnson", "Dermatologist", "SkinCare Center", "Tue-Thu, 10am-4pm"),
            ("Dr. Carol Williams", "Cardiologist", "Heart Institute", "Mon-Wed, 8am-2pm"),
            ("Dr. David Brown", "Neurologist", "Brain & Spine Hospital", "Thu-Sat, 9am-1pm"),
            ("Dr. Emma Davis", "Pediatrician", "Children's Care", "Mon-Fri, 9am-6pm"),
            ("Dr. Frank Wilson", "Endocrinologist", "Diabetes Center", "Wed-Fri, 10am-5pm")
        ]
        cursor.executemany("INSERT INTO doctors (name, specialty, hospital, availability) VALUES (?, ?, ?, ?)", demo_doctors)
    
    # Insert Demo Health Record
    cursor.execute("SELECT COUNT(*) FROM health_records")
    if cursor.fetchone()[0] == 0:
        demo_records = [
            ("Demo User", "Fever, Cough, Fatigue", "Viral Infection", "Medium", "2023-10-01"),
            ("Demo User", "Itchy skin rash on arms", "Contact Dermatitis", "Low", "2023-11-15")
        ]
        cursor.executemany("INSERT INTO health_records (patient_name, symptoms, diagnosis, severity, date_recorded) VALUES (?, ?, ?, ?, ?)", demo_records)
        
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == "__main__":
    init_db()
