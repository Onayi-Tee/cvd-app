# Clinical Database Architecture

## System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                    CDSS Web Application                         │
│                   (React + TypeScript)                          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ HTTP/JSON
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                    FastAPI Backend                              │
│  /api/auth/login    /api/patients    /api/predictions          │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ SQLAlchemy ORM
                         │
┌────────────────────────▼────────────────────────────────────────┐
│              Database Layer (db_models.py)                      │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  AuthenticationService      PatientService              │   │
│  │  ├─ register_clinician      ├─ add_patient             │   │
│  │  ├─ authenticate_clinician  ├─ get_patient             │   │
│  │  └─ password hashing        ├─ list_patients           │   │
│  │                             └─ generate_patient_code   │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         │ MySQL Connector
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                MySQL Database (cdss_clinic)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │    users     │  │   patients   │  │ predictions  │          │
│  ├──────────────┤  ├──────────────┤  ├──────────────┤          │
│  │ id (PK)      │  │ id (PK)      │  │ id (PK)      │          │
│  │ username ✓   │  │ patient_code │  │ patient_id*  │          │
│  │ password     │  │ name         │  │ risk_score   │          │
│  │ role         │  │ date_of_birth│  │ risk_level   │          │
│  │ email        │  │ gender       │  │ confidence   │          │
│  │ is_active    │  │ created_by*  │  │ shap_values  │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
```

*PK = Primary Key, ✓ = Unique, * = Foreign Key

---

## Data Flow: Clinician Registration

```
┌─────────────────┐
│ Clinician Form  │
│ username        │
│ password        │
│ email           │
│ role            │
└────────┬────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   FastAPI Endpoint                     │
│   POST /api/auth/register              │
└────────┬────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   AuthenticationService                │
│   .register_clinician()                │
│                                        │
│   1. Validate inputs                   │
│   2. Check duplicates                  │
│   3. Hash password (bcrypt)            │
│   4. Store in database                 │
└────────┬────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   MySQL Database                       │
│   INSERT INTO users (                  │
│     username, password_hash, role, ... │
│   ) VALUES (...)                       │
└────────┬────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   Response to Frontend                 │
│   {                                    │
│     "success": true,                   │
│     "message": "Registered",           │
│     "user_id": 1                       │
│   }                                    │
└────────────────────────────────────────┘
```

---

## Data Flow: Clinician Login

```
┌─────────────────┐
│   Login Form    │
│   username      │
│   password      │
└────────┬────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   FastAPI Endpoint                     │
│   POST /api/auth/login                 │
└────────┬────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   AuthenticationService                │
│   .authenticate_clinician()            │
│                                        │
│   1. Query user by username            │
│   2. Verify bcrypt password hash       │
│   3. Update last_login timestamp       │
│   4. Return user object                │
└────────┬────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────┐
│   Response to Frontend                 │
│   {                                    │
│     "success": true,                   │
│     "message": "Welcome!",             │
│     "user_id": 1,                      │
│     "role": "doctor"                   │
│   }                                    │
└────────────────────────────────────────┘
```

---

## Data Flow: Create Patient (Auto-Generate Code)

```
┌──────────────────────┐
│   Patient Form       │
│   name               │
│   date_of_birth      │
│   gender             │
│   email              │
│   clinician_id       │
└────────┬─────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│   FastAPI Endpoint                       │
│   POST /api/patients                     │
│   (authenticated, clinician_id)          │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│   PatientService.add_patient()           │
│                                          │
│   1. Validate inputs                     │
│      - name length                       │
│      - date_of_birth in past             │
│      - gender in [M, F, O]               │
│      - clinician exists                  │
│                                          │
│   2. Generate patient_code:              │
│      - COUNT(*) FROM patients → 42       │
│      - next_num = 42 + 1 = 43            │
│      - LPAD(43, 4, '0') = "0043"         │
│      - patient_code = "PAT-0043"         │
│                                          │
│   3. Create Patient object               │
│   4. Store in database                   │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│   MySQL Database                         │
│   INSERT INTO patients (                 │
│     patient_code, name,                  │
│     date_of_birth, gender,               │
│     created_by, ...                      │
│   ) VALUES (                             │
│     "PAT-0043", "John Doe",              │
│     "1965-03-15", "Male",                │
│     1, ...                               │
│   )                                      │
│                                          │
│   UNIQUE constraint on patient_code      │
│   ensures no duplicates                  │
└────────┬─────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│   Response to Frontend                   │
│   {                                      │
│     "success": true,                     │
│     "message": "Patient added",          │
│     "patient_code": "PAT-0043",          │
│     "patient_id": 1                      │
│   }                                      │
└──────────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────┐
│   Frontend Display                       │
│   Patient Code: PAT-0043                 │
│   Name: John Doe                         │
│   DOB: 1965-03-15 (Age: 60)              │
│   Gender: Male                           │
│   Created: 2024-06-07                    │
└──────────────────────────────────────────┘
```

---

## Password Security Flow

```
┌──────────────────────────────────────────────────────┐
│   User enters password: "MyPassword123"               │
└────────────┬─────────────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────────────┐
│   set_password() method                              │
│                                                      │
│   password = "MyPassword123"                         │
│                                                      │
│   1. Generate bcrypt salt (12 rounds)                │
│      salt = bcrypt.gensalt(rounds=12)                │
│                                                      │
│   2. Hash password with salt                         │
│      hash = bcrypt.hashpw(                           │
│        password.encode(),                            │
│        salt                                          │
│      )                                               │
│      → hash = "$2b$12$abc...xyz..."                  │
│                                                      │
│   3. Store hash in database                          │
│      password_hash = "$2b$12$abc...xyz..."          │
└────────────┬─────────────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────────────┐
│   Database Storage                                   │
│                                                      │
│   users table:                                       │
│   ┌──────────────────────────────────────────────┐   │
│   │ username    │ password_hash                  │   │
│   ├──────────────────────────────────────────────┤   │
│   │ dr_smith    │ $2b$12$abc...xyz...           │   │
│   └──────────────────────────────────────────────┘   │
│                                                      │
│   Note: Original password never stored!             │
└────────────┬─────────────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────────────┐
│   Login: User enters password                        │
│   input = "MyPassword123"                            │
└────────────┬─────────────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────────────┐
│   verify_password() method                           │
│                                                      │
│   1. Retrieve stored hash from database              │
│      stored_hash = "$2b$12$abc...xyz..."            │
│                                                      │
│   2. Compare input password with stored hash         │
│      bcrypt.checkpw(                                 │
│        input.encode(),                               │
│        stored_hash.encode()                          │
│      )                                               │
│      → Returns: True/False                           │
│                                                      │
│   3. Timing-safe comparison                          │
│      (prevents timing attacks)                       │
└────────────┬─────────────────────────────────────────┘
             │
      ┌──────┴──────┐
      ▼             ▼
    ✓ True        ✗ False
    Grant         Deny
    access        access
```

---

## Patient Code Generation Logic

```
┌─────────────────────────────────────────────────────┐
│   New Patient Request                               │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│   PatientService.generate_patient_code()            │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│   COUNT existing patients                           │
│                                                     │
│   SELECT COUNT(*) FROM patients                     │
│   → Result: 42 patients already exist               │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│   Calculate next sequence                           │
│                                                     │
│   next_num = 42 + 1 = 43                            │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│   Format with zero padding                          │
│                                                     │
│   LPAD(43, 4, '0') = "0043"                         │
│   (Pad to 4 digits with leading zeros)              │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│   Prefix with "PAT-"                                │
│                                                     │
│   CONCAT('PAT-', '0043') = "PAT-0043"               │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│   Return final code: "PAT-0043"                     │
│                                                     │
│   Sequence:                                         │
│   PAT-0001, PAT-0002, PAT-0003, ..., PAT-0043       │
│                                                     │
│   Range: PAT-0001 to PAT-9999 (9,999 patients max) │
└─────────────────────────────────────────────────────┘
```

---

## Database Relationships

### Users → Patients (One-to-Many)
```
One doctor can create many patients:

Doctor: Dr. Smith (id=1)
  ├── Patient 1: John Doe (patient_code=PAT-0001)
  ├── Patient 2: Jane Doe (patient_code=PAT-0002)
  └── Patient 3: Bob Smith (patient_code=PAT-0003)

Database:
patients.created_by = 1 (references users.id)
FOREIGN KEY (created_by) REFERENCES users(id)
```

### Patients → Predictions (One-to-Many)
```
One patient can have many predictions:

Patient: John Doe (id=1)
  ├── Prediction 1: Risk=0.65 (2024-01-15)
  ├── Prediction 2: Risk=0.72 (2024-02-10)
  └── Prediction 3: Risk=0.68 (2024-03-05)

Database:
predictions.patient_id = 1 (references patients.id)
FOREIGN KEY (patient_id) REFERENCES patients(id)
```

---

## Access Control (Role-Based)

```
┌──────────────────────────────────────────────────┐
│   Clinician Login → Role Assigned                │
└────────────────┬─────────────────────────────────┘
                 │
        ┌────────┼────────┬────────────┐
        ▼        ▼        ▼            ▼
    Doctor    Nurse     Admin      System
      │         │        │           │
      ├─✓  Create patient
      ├─✓  View patients
      ├─✓  Edit patients
      ├─✓  View predictions
      ├─✓  Run predictions
      │
      └─✗  Delete (hard)
      └─✗  View audit logs
      └─✗  Manage users

      │
      Nurse
      ├─✓  Create patient (optional)
      ├─✓  View patients
      ├─✗  Edit patients
      ├─✓  View predictions
      ├─✗  Run predictions
      │
      └─✗  Delete
      └─✗  Manage users

      │
      Admin
      ├─✓  All permissions
      ├─✓  Manage users
      ├─✓  View audit logs
      ├─✓  Manage roles
      └─✓  Database administration
```

---

## Error Handling Pattern

```
┌──────────────────────────────────┐
│   Service Method Called           │
└────────────────┬─────────────────┘
                 │
                 ▼
┌──────────────────────────────────┐
│   Validation                      │
│   ├─ Input checks                │
│   ├─ Data type checks            │
│   ├─ Permission checks           │
│   └─ Uniqueness checks           │
└────────────────┬─────────────────┘
                 │
         ┌───────┴────────┐
         ▼                ▼
    ✓ Valid          ✗ Invalid
       │                 │
       ▼                 ▼
   Process           Raise Error
       │                 │
       ▼                 ▼
   Commit           Rollback
       │             Return
       ▼         (False, message, None)
   Success
       │
       ▼
   Return
   (True, message, object)
```

---

## Performance Indexes

```
Table: users
┌─────────────────────────────────────┐
│ Column      │ Type    │ Index       │
├─────────────────────────────────────┤
│ id          │ INT     │ PRIMARY KEY │
│ username    │ VARCHAR │ UNIQUE      │  ← Fast login
│ role        │ ENUM    │ INDEX       │  ← Fast role queries
│ email       │ VARCHAR │ UNIQUE      │
│ is_active   │ BOOL    │             │
└─────────────────────────────────────┘

Table: patients
┌─────────────────────────────────────┐
│ Column        │ Type │ Index       │
├─────────────────────────────────────┤
│ id            │ INT  │ PRIMARY KEY │
│ patient_code  │ STR  │ UNIQUE      │  ← Fast lookup
│ name          │ STR  │ INDEX       │  ← Search by name
│ created_by    │ INT  │ INDEX       │  ← List clinician's patients
│ date_created  │ TS   │ INDEX       │  ← Time-based queries
│ is_active     │ BOOL │             │  ← Filter active
└─────────────────────────────────────┘
```

---

## Integration Points

```
┌──────────────────────────────────────────────────────┐
│          Your Existing CDSS Frontend                 │
│          (React + TypeScript)                        │
└────────────────┬─────────────────────────────────────┘
                 │
                 │ HTTP REST API
                 │
┌────────────────▼─────────────────────────────────────┐
│          Your FastAPI Backend                        │
│  /api/auth/                                          │
│  /api/patients/                                      │
│  /api/predictions/  (existing BEHRT endpoints)       │
└────────────────┬─────────────────────────────────────┘
                 │
                 │ SQLAlchemy ORM
                 │
┌────────────────▼─────────────────────────────────────┐
│          NEW: Database Models                        │
│  • db_models.py (User, Patient, Prediction)          │
│  • AuthenticationService                             │
│  • PatientService                                    │
│  • db_integration.py (High-level wrapper)            │
└────────────────┬─────────────────────────────────────┘
                 │
                 │ MySQL Connector
                 │
┌────────────────▼─────────────────────────────────────┐
│          MySQL Database (NEW)                        │
│  cdss_clinic:                                        │
│  • users table (clinician auth)                      │
│  • patients table (with auto-codes)                  │
│  • predictions table (BEHRT results)                 │
└──────────────────────────────────────────────────────┘
```

---

## Session & Transaction Flow

```
┌─────────────────────────────┐
│   Client Request            │
└────────────┬────────────────┘
             │
             ▼
┌─────────────────────────────┐
│   Create SQLAlchemy Session │
│   session = SessionLocal()   │
└────────────┬────────────────┘
             │
             ▼
┌─────────────────────────────┐
│   Execute Business Logic    │
│   • Query database          │
│   • Create/update objects   │
│   • Validate data           │
└────────────┬────────────────┘
             │
      ┌──────┴────────┐
      ▼               ▼
   Success         Error
      │               │
      ▼               ▼
   COMMIT         ROLLBACK
      │               │
      ▼               ▼
  Return          Return
  Data            Error msg
      │               │
      └───────┬───────┘
              ▼
      ┌──────────────────────┐
      │ Close Session        │
      │ session.close()      │
      └──────────────────────┘
```

---

**Architecture Version**: 1.0  
**Last Updated**: 2026-06-07  
**Status**: Production Ready
