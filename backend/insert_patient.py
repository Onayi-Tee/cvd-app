import sqlite3

def insert():
    conn = sqlite3.connect('cvd_app.db')
    cur = conn.cursor()
    # Check if PAT-0001 exists
    cur.execute("SELECT 1 FROM patients WHERE id = ?", ('PAT-0001',))
    if cur.fetchone():
        print('Patient PAT-0001 already exists')
        conn.close()
        return
    cur.execute(
        "INSERT INTO patients (id, name, age, gender, assigned_clinician, visit_date, medical_conditions, current_medications, history, total_cholesterol, blood_pressure, fasting_glucose, triglycerides, ldl_cholesterol, hdl_cholesterol, hemoglobin_a1c, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'))",
        ('PAT-0001', 'John Doe', 60, 'Male', 'dr_smith', '2026-06-07', '[]', '[]', '[]', None, None, None, None, None, None, None)
    )
    conn.commit()
    conn.close()
    print('Inserted PAT-0001')

if __name__ == '__main__':
    insert()
