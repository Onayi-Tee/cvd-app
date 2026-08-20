# Clinical Database - Quick Reference

## 🚀 Installation

```bash
# 1. Install dependencies
pip install -r db_requirements.txt

# 2. Create .env file
DATABASE_URL=mysql+mysqlconnector://root:password@localhost:3306/cdss_clinic

# 3. Initialize database
python -c "from db_models import init_db; init_db()"
```

---

## 👤 Clinician Authentication

### Register New Clinician
```python
from db_models import AuthenticationService

success, message, user = AuthenticationService.register_clinician(
    username='dr_smith',
    password='SecurePass123!',      # Min 8 chars
    role='doctor',                  # doctor|nurse|admin
    email='smith@clinic.com',
    first_name='John',
    last_name='Smith'
)

if success:
    clinician_id = user.id
```

### Login Clinician
```python
from db_models import AuthenticationService

success, message, user = AuthenticationService.authenticate_clinician(
    username='dr_smith',
    password='SecurePass123!'
)

if success:
    clinician_id = user.id
    role = user.role
```

### Using High-Level Manager
```python
from db_integration import get_database_manager

db = get_database_manager()

# Register
result = db.register_clinician(
    username='dr_smith',
    password='SecurePass123!',
    role='doctor'
)

# Login
result = db.login_clinician('dr_smith', 'SecurePass123!')
if result['success']:
    user_id = result['user_id']
```

---

## 👥 Patient Management

### Create Patient (Auto-Generates Code)
```python
from db_models import PatientService
from datetime import date

success, message, patient = PatientService.add_patient(
    name='John Doe',
    date_of_birth=date(1965, 3, 15),
    gender='Male',                   # Male|Female|Other
    created_by_id=clinician_id,
    email='john@email.com',
    phone='555-1234',
    city='New York',
    state='NY'
)

if success:
    patient_code = patient.patient_code  # e.g., "PAT-0001"
    patient_id = patient.id
    age = patient.get_age()
```

### Using High-Level Manager
```python
from db_integration import get_database_manager
from datetime import date

db = get_database_manager()

result = db.create_patient(
    name='John Doe',
    date_of_birth=date(1965, 3, 15),
    gender='Male',
    clinician_id=user_id,
    email='john@email.com'
)

if result['success']:
    patient_code = result['patient_code']
```

### Get Patient Info
```python
from db_models import PatientService

patient = PatientService.get_patient_by_code('PAT-0001')
if patient:
    print(f"{patient.patient_code}: {patient.name}")
    print(f"Age: {patient.get_age()}")
    print(f"Gender: {patient.gender}")
```

### List Clinician's Patients
```python
from db_models import PatientService

patients = PatientService.list_patients(
    created_by_id=clinician_id,
    limit=50
)

for patient in patients:
    print(f"{patient.patient_code} | {patient.name} | Age: {patient.get_age()}")
```

---

## 🔐 Security Notes

### Password Handling
```python
# ✓ CORRECT - Use set_password() method
user = User(username='dr_smith')
user.set_password('MyPassword123')  # Bcrypt hashed internally
user.verify_password('MyPassword123')  # Returns True

# ✗ WRONG - Never store plain text
user.password_hash = 'MyPassword123'  # Insecure!
```

### Password Requirements
- Minimum 8 characters
- Use strong passwords (mix of letters, numbers, special chars)
- Examples: `ClinicalPass123!`, `SecureDoc@2024`

---

## 🔗 FastAPI Integration

### Basic Setup
```python
from fastapi import FastAPI, HTTPException
from db_integration import get_database_manager
from datetime import datetime

app = FastAPI()
db = get_database_manager()

@app.on_event("startup")
async def startup():
    db.init_database()

@app.post('/api/auth/login')
async def login(username: str, password: str):
    result = db.login_clinician(username, password)
    if not result['success']:
        raise HTTPException(status_code=401, detail=result['message'])
    return {'user_id': result['user_id'], 'role': result['role']}

@app.post('/api/patients')
async def create_patient(name: str, dob: str, gender: str, user_id: int):
    date_of_birth = datetime.strptime(dob, '%Y-%m-%d').date()
    result = db.create_patient(
        name=name,
        date_of_birth=date_of_birth,
        gender=gender,
        clinician_id=user_id
    )
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['message'])
    return result

@app.get('/api/patients/{patient_code}')
async def get_patient(patient_code: str):
    patient = db.get_patient_info(patient_code)
    if not patient:
        raise HTTPException(status_code=404, detail='Patient not found')
    return patient
```

---

## 📊 Database Queries

### Direct SQLAlchemy Queries
```python
from db_models import SessionLocal, User, Patient

session = SessionLocal()

# Find user by username
user = session.query(User).filter(User.username == 'dr_smith').first()

# Find all active patients
patients = session.query(Patient).filter(Patient.is_active == True).all()

# Find patients by clinician
patients = session.query(Patient).filter(
    Patient.created_by == clinician_id
).order_by(Patient.date_created.desc()).all()

# Count patients
count = session.query(Patient).count()

session.close()
```

---

## 🐛 Common Issues

### "Connection refused"
```bash
# Check MySQL is running
sudo systemctl status mysql

# Start MySQL (if needed)
sudo systemctl start mysql

# Verify credentials in DATABASE_URL
```

### "Duplicate entry for patient_code"
```python
# This should NOT happen - codes are auto-generated
# If it does, check for database corruption:
# DELETE FROM patients WHERE patient_code = 'PAT-0001';
# The auto-generation will use the next available number
```

### "Invalid username or password"
```python
# Password verification failed
# Check:
# 1. Password is correct
# 2. User was registered with set_password() method
# 3. User account is active (is_active = True)
```

### "IntegrityError: Duplicate entry"
```python
# Email or username already exists
# Check with:
session.query(User).filter(User.username == 'dr_smith').first()

# Or check database directly:
# SELECT * FROM users WHERE username = 'dr_smith';
```

---

## 📈 Performance Tips

### Indexes Used
- `users.username` - Fast login lookup
- `patients.patient_code` - Fast patient retrieval
- `patients.created_by` - Fast clinician patient list
- `patients.is_active` - Fast active patient filtering

### Best Practices
```python
# ✓ Good - Reuse session
session = SessionLocal()
for patient_data in many_patients:
    patient = Patient(**patient_data)
    session.add(patient)
session.commit()
session.close()

# ✗ Bad - Create new session per operation
for patient_data in many_patients:
    session = SessionLocal()  # Expensive!
    patient = Patient(**patient_data)
    session.add(patient)
    session.commit()
    session.close()
```

---

## 🧪 Quick Test

```bash
# Run all tests
python db_models.py          # Test ORM models
python db_integration.py     # Test high-level manager

# Manual test
python -c "
from db_models import init_db, AuthenticationService
from db_integration import get_database_manager

# Initialize
init_db()

# Test via manager
db = get_database_manager()

# Register
r = db.register_clinician('test_user', 'Pass123456')
print('Register:', r['success'])

# Login
r = db.login_clinician('test_user', 'Pass123456')
print('Login:', r['success'])
"
```

---

## 📝 Roles & Permissions

| Role | Create Patient | View Patient | Edit Patient | View Reports |
|------|----------------|--------------|--------------|--------------|
| doctor | ✓ | ✓ | ✓ | ✓ |
| nurse | ✓ | ✓ | ✗ | ✓ |
| admin | ✓ | ✓ | ✓ | ✓ |

*Note: Implement role checks in FastAPI routes*

```python
from fastapi import Depends, HTTPException

async def verify_doctor(current_user: User):
    if current_user.role != 'doctor':
        raise HTTPException(status_code=403, detail='Doctor role required')
    return current_user

@app.post('/api/patients')
async def create_patient(patient: PatientCreate, current_user: User = Depends(verify_doctor)):
    # Only doctors can create patients
    ...
```

---

## 🔄 Data Models Relationship

```
User (clinician)
  ├── 1-to-many → Patients (created_by)
  ├── 1-to-many → Predictions (created_by)
  └── fields: username, password_hash, role, email, is_active

Patient
  ├── many-to-1 ← User (creator)
  ├── 1-to-many → Predictions
  └── fields: patient_code (auto), name, dob, gender, is_active

Prediction
  ├── many-to-1 ← Patient
  ├── many-to-1 ← User (created_by)
  └── fields: risk_score, risk_level, shap_values, confidence
```

---

## 🚀 Next: Store BEHRT Predictions

```python
from db_models import Prediction, SessionLocal
import json

session = SessionLocal()

prediction = Prediction(
    patient_id=patient_id,
    risk_score=0.78,
    risk_level='High',
    heart_failure_probability=0.65,
    ihd_probability=0.82,
    confidence=0.91,
    shap_values=json.dumps([
        {'feature': 'age', 'impact': 0.25},
        {'feature': 'hypertension', 'impact': 0.18}
    ]),
    explanation='High risk due to age and hypertension',
    created_by=clinician_id
)

session.add(prediction)
session.commit()

print(f"Prediction stored for {patient_code}")
session.close()
```

---

**Last Updated**: 2026-06-07  
**For questions**: See DATABASE_SETUP.md or IMPLEMENTATION_GUIDE.md
