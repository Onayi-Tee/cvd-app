import mysql.connector
from mysql.connector import Error

try:
    # Connect to MySQL server (no specific database)
    conn = mysql.connector.connect(
        host='127.0.0.1',
        port=3306,
        user='root',
        password='Onayi123'
    )
    
    if conn.is_connected():
        print("✓ MySQL connection successful")
        cursor = conn.cursor()
        
        # Create database if not exists
        cursor.execute("CREATE DATABASE IF NOT EXISTS cvd_app CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        print("✓ Database 'cvd_app' ready")
        
        # Select database
        cursor.execute("USE cvd_app;")
        
        # Create patients table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id VARCHAR(255) PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            age INT,
            gender VARCHAR(50),
            assigned_clinician VARCHAR(255),
            visit_date VARCHAR(50),
            medical_conditions JSON,
            current_medications JSON,
            history JSON,
            total_cholesterol DOUBLE,
            blood_pressure VARCHAR(50),
            fasting_glucose DOUBLE,
            triglycerides DOUBLE,
            ldl_cholesterol DOUBLE,
            hdl_cholesterol DOUBLE,
            hemoglobin_a1c DOUBLE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)
        print("✓ Table 'patients' created")
        
        # Create predictions table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id VARCHAR(255) PRIMARY KEY,
            patient_id VARCHAR(255),
            risk_score DOUBLE,
            risk_level VARCHAR(50),
            probability DOUBLE,
            confidence DOUBLE,
            model_name VARCHAR(100),
            timestamp DATETIME,
            shap_values JSON,
            explanation TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
            INDEX idx_patient_id (patient_id),
            INDEX idx_timestamp (timestamp)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)
        print("✓ Table 'predictions' created")
        
        # Create prediction_records table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS prediction_records (
            id VARCHAR(255) PRIMARY KEY,
            patient_id VARCHAR(255),
            patient_name VARCHAR(255),
            prediction_id VARCHAR(255),
            timestamp DATETIME,
            notes TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
            FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE CASCADE,
            INDEX idx_patient_id (patient_id),
            INDEX idx_timestamp (timestamp)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)
        print("✓ Table 'prediction_records' created")
        
        # Show tables
        cursor.execute("SHOW TABLES;")
        tables = cursor.fetchall()
        print(f"\n✓ Database tables created: {[t[0] for t in tables]}")
        
        # Show patient table structure
        cursor.execute("DESC patients;")
        columns = cursor.fetchall()
        print(f"\n✓ Patients table columns:")
        for col in columns:
            print(f"  - {col[0]}: {col[1]}")
        
        # Show predictions table structure
        cursor.execute("DESC predictions;")
        columns = cursor.fetchall()
        print(f"\n✓ Predictions table columns:")
        for col in columns:
            print(f"  - {col[0]}: {col[1]}")
        
        cursor.close()
        conn.commit()
        conn.close()
        print("\n✓ All tables created successfully!")
        
except Error as e:
    print(f"✗ Error: {e}")
