# Clinical Database Setup Guide

## Overview

This package provides:
1. **MySQL Schema** - Two main tables (users, patients) with secure design
2. **SQLAlchemy ORM** - Python models for database interactions
3. **Authentication Service** - Secure clinician registration and login
4. **Patient Service** - Auto-generated sequential patient codes

## Prerequisites

- MySQL 8.0+
- Python 3.8+
- pip package manager

## Installation

### 1. Install Dependencies

```bash
cd backend
pip install -r db_requirements.txt
```

### 2. Setup MySQL Database

#### Option A: Manual Setup (Recommended for first-time)

```bash
# Login to MySQL
mysql -u root -p

# Then run the schema file
source database_schema.sql;
```

#### Option B: Python-based Setup

```python
from db_models import init_db
init_db()
```

### 3. Configure Environment

Create a `.env` file in the backend directory:

```
DATABASE_URL=mysql+mysqlconnector://root:your_password@localhost:3306/cdss_clinic
LOG_LEVEL=INFO
```

Or use default (assumes MySQL root with no password):
```
DATABASE_URL=mysql+mysqlconnector://root@localhost:3306/cdss_clinic
```

## Database Schema

### Users Table
- **id**: Auto-increment primary key
- **username**: Unique, indexed for fast lookups
- **password_hash**: bcrypt hashed password (never store plain text)
- **role**: Enum (doctor, nurse, admin) - control permissions
- **email**: Optional, unique
- **is_active**: Soft delete flag - set to FALSE instead of deleting
- **last_login**: Track user activity

```sql
-- Indexes ensure fast authentication queries
INDEX idx_username (username);
INDEX idx_role (role);
```

### Patients Table
- **id**: Auto-increment primary key
- **patient_code**: Auto-generated sequential code (PAT-0001, PAT-0002, etc.)
- **name, date_of_birth, gender**: Core patient demographics
- **created_by**: Foreign key to users table - tracks which clinician added patient
- **date_created**: Audit trail
- **is_active**: Soft delete for inactive patients

```sql
-- All clinical queries will filter by is_active = TRUE
-- This ensures inactive records remain in database for audit purposes
INDEX idx_patient_code (patient_code);
INDEX idx_created_by (created_by);
```

### Predictions Table
- Links predictions to patients and clinicians
- Stores BEHRT model outputs (risk scores, probabilities)
- Stores SHAP values as JSON for explainability
- Immutable audit trail (never delete, only create)

## Usage Examples

### 1. Initialize Database

```python
from db_models import init_db

# Create all tables
init_db()
print("Database ready!")
```

### 2. Register a Clinician

```python
from db_models import AuthenticationService

success, message, user = AuthenticationService.register_clinician(
    username='dr_smith',
    password='SecurePass123!',      # Min 8 chars, should be strong
    role='doctor',                  # doctor, nurse, or admin
    email='smith@clinic.com',
    first_name='John',
    last_name='Smith'
)

if success:
    print(f"Registered: {user.username} (ID: {user.id})")
    clinician_id = user.id
else:
    print(f"Registration failed: {message}")
```

### 3. Authenticate a Clinician

```python
from db_models import AuthenticationService

success, message, user = AuthenticationService.authenticate_clinician(
    username='dr_smith',
    password='SecurePass123!'
)

if success:
    print(f"Authenticated: {user.first_name} {user.last_name}")
    # Use user.id for subsequent operations
else:
    print(f"Authentication failed: {message}")
    # Invalid username or password
```

### 4. Add a Patient (with Auto-Generated Code)

```python
from db_models import PatientService
from datetime import date

success, message, patient = PatientService.add_patient(
    name='John Doe',
    date_of_birth=date(1965, 3, 15),
    gender='Male',
    created_by_id=clinician_id,
    email='john.doe@email.com',
    phone='555-0001',
    city='New York',
    state='NY'
)

if success:
    print(f"Patient added: {patient.patient_code}")
    print(f"Name: {patient.name}")
    print(f"Age: {patient.get_age()}")
else:
    print(f"Failed to add patient: {message}")
```

### 5. Retrieve Patient

```python
from db_models import PatientService

# Get by ID
patient = PatientService.get_patient(patient_id=1)

# Get by patient code
patient = PatientService.get_patient_by_code('PAT-0001')

if patient:
    print(f"{patient.patient_code}: {patient.name}")
else:
    print("Patient not found")
```

### 6. List Patients for a Clinician

```python
from db_models import PatientService

patients = PatientService.list_patients(
    created_by_id=clinician_id,
    limit=50  # Default 50, adjust as needed
)

for patient in patients:
    print(f"{patient.patient_code} | {patient.name:20} | Age: {patient.get_age()}")
```

## Security Features

### Password Security
- ✅ **bcrypt hashing**: Industry-standard with 12 salt rounds
- ✅ **Minimum requirements**: 8 characters enforced
- ✅ **Never stored in plain text**: Uses secure hash-verify pattern
- ✅ **Timing-safe comparison**: bcrypt guards against timing attacks

```python
# How passwords are handled
user = User(username='dr_smith')
user.set_password('SecurePass123!')  # Hashed to $2b$12$...
user.verify_password('SecurePass123!')  # Returns True
user.verify_password('WrongPassword')   # Returns False
```

### Database Security
- ✅ **Foreign Key Constraints**: Prevent orphaned records
- ✅ **Unique Constraints**: Enforce data integrity
- ✅ **Role-Based Access**: doctor, nurse, admin roles
- ✅ **Soft Deletes**: Set `is_active=FALSE` instead of DELETE
- ✅ **Audit Trail**: `created_by` and timestamps on all records
- ✅ **Connection Pooling**: Secure, recycled connections

### Patient Code Generation
- ✅ **Sequential & Unique**: PAT-0001, PAT-0002, etc.
- ✅ **Automatic**: Generated server-side, never by user
- ✅ **No collision risk**: Database UNIQUE constraint

## Integration with FastAPI

```python
# main.py
from fastapi import FastAPI, Depends, HTTPException, status
from db_models import AuthenticationService, PatientService, User
from pydantic import BaseModel

app = FastAPI()

class LoginRequest(BaseModel):
    username: str
    password: str

class PatientCreate(BaseModel):
    name: str
    date_of_birth: str
    gender: str
    email: str = None

@app.post('/auth/register')
async def register(username: str, password: str, role: str = 'doctor'):
    success, message, user = AuthenticationService.register_clinician(
        username=username,
        password=password,
        role=role
    )
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {'message': message, 'user_id': user.id}

@app.post('/auth/login')
async def login(request: LoginRequest):
    success, message, user = AuthenticationService.authenticate_clinician(
        username=request.username,
        password=request.password
    )
    if not success:
        raise HTTPException(status_code=401, detail=message)
    # Return JWT token or session here
    return {'message': message, 'user_id': user.id}

@app.post('/patients')
async def create_patient(patient: PatientCreate, current_user: User = Depends(get_current_user)):
    success, message, new_patient = PatientService.add_patient(
        name=patient.name,
        date_of_birth=patient.date_of_birth,
        gender=patient.gender,
        created_by_id=current_user.id,
        email=patient.email
    )
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return {
        'patient_code': new_patient.patient_code,
        'patient_id': new_patient.id,
        'name': new_patient.name
    }
```

## Common Issues & Solutions

### Issue 1: "No module named 'mysql'"
```bash
pip install mysql-connector-python
```

### Issue 2: "Connection refused"
- Check MySQL service is running: `sudo systemctl status mysql`
- Verify credentials in DATABASE_URL
- Ensure database exists: `CREATE DATABASE cdss_clinic;`

### Issue 3: "Integrity Error - Duplicate entry"
- Patient code already exists (shouldn't happen with auto-generation)
- Email/username/MRN already in database
- Check database constraints

### Issue 4: Password verification fails
- Make sure password was hashed with `set_password()` method
- Don't store raw password directly: `user.password_hash = 'plaintext'` ❌
- Always use: `user.set_password('plaintext')` ✅

## Performance Tips

1. **Connection pooling** already configured with:
   - Pool pre-ping (verify connections)
   - Pool recycle (1 hour)
   - Minimize connection overhead

2. **Indexes** on frequently queried fields:
   - username (for login)
   - patient_code (for patient lookup)
   - created_by (for listing clinician's patients)
   - is_active (for filtering active records)

3. **Batch operations**:
   ```python
   # Good - single session
   session = SessionLocal()
   for patient_data in many_patients:
       patient = Patient(**patient_data)
       session.add(patient)
   session.commit()
   session.close()
   ```

## Testing

Run the script directly to test all functionality:

```bash
python db_models.py
```

Output example:
```
============================================================
Clinical Decision Support System - Database Setup
============================================================

1. REGISTERING CLINICIANS
------------------------------------------------------------
Result: Clinician "dr_smith" registered successfully
Result: Clinician "nurse_jane" registered successfully

2. AUTHENTICATING CLINICIAN
------------------------------------------------------------
Result: Welcome, John!
Wrong password attempt: Invalid username or password

3. ADDING PATIENTS WITH AUTO-GENERATED CODES
------------------------------------------------------------
Patient 1: Patient "John Doe" added successfully with code PAT-0001
  Code: PAT-0001, Age: 59
Patient 2: Patient "Jane Smith" added successfully with code PAT-0002
  Code: PAT-0002, Age: 52
...
```

## Next Steps

1. **Add JWT tokens** for session management
2. **Implement role-based access control** (RBAC)
3. **Add prediction storage** via PatientService
4. **Create backup strategy** for database
5. **Setup monitoring** and logging
6. **Add API rate limiting** for authentication endpoints

## References

- [SQLAlchemy Docs](https://docs.sqlalchemy.org/)
- [bcrypt Security](https://en.wikipedia.org/wiki/Bcrypt)
- [OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
