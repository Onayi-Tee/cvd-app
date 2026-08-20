"""
Clinical Database Integration Module
Simplified interface for common operations in your CDSS application
"""

from datetime import date, datetime
from typing import Optional, Dict, Any
from db_models import (
    AuthenticationService,
    PatientService,
    User,
    Patient,
    Prediction,
    SessionLocal,
    engine,
    Base
)
import logging

logger = logging.getLogger(__name__)


class ClinicalDatabaseManager:
    """
    High-level interface for clinical database operations
    Simplifies integration with FastAPI/Flask applications
    """

    def __init__(self):
        """Initialize the database manager"""
        self.auth_service = AuthenticationService
        self.patient_service = PatientService

    # ==================== Authentication ====================

    def register_clinician(
        self,
        username: str,
        password: str,
        role: str = 'doctor',
        email: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Register a new clinician
        
        Returns:
            {
                'success': bool,
                'message': str,
                'user_id': Optional[int],
                'username': Optional[str]
            }
        """
        success, message, user = self.auth_service.register_clinician(
            username=username,
            password=password,
            role=role,
            email=email,
            first_name=first_name,
            last_name=last_name
        )
        
        return {
            'success': success,
            'message': message,
            'user_id': user.id if user else None,
            'username': user.username if user else None
        }

    def login_clinician(self, username: str, password: str) -> Dict[str, Any]:
        """
        Authenticate a clinician
        
        Returns:
            {
                'success': bool,
                'message': str,
                'user_id': Optional[int],
                'role': Optional[str],
                'user': Optional[User object]
            }
        """
        success, message, user = self.auth_service.authenticate_clinician(
            username=username,
            password=password
        )
        
        return {
            'success': success,
            'message': message,
            'user_id': user.id if user else None,
            'role': user.role if user else None,
            'user': user
        }

    # ==================== Patient Management ====================

    def create_patient(
        self,
        name: str,
        date_of_birth: date,
        gender: str,
        clinician_id: int,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        zip_code: Optional[str] = None,
        medical_record_number: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create new patient with auto-generated code
        
        Returns:
            {
                'success': bool,
                'message': str,
                'patient_code': Optional[str],
                'patient_id': Optional[int],
                'patient': Optional[Patient object]
            }
        """
        success, message, patient = self.patient_service.add_patient(
            name=name,
            date_of_birth=date_of_birth,
            gender=gender,
            created_by_id=clinician_id,
            email=email,
            phone=phone,
            address=address,
            city=city,
            state=state,
            zip_code=zip_code,
            medical_record_number=medical_record_number
        )
        
        return {
            'success': success,
            'message': message,
            'patient_code': patient.patient_code if patient else None,
            'patient_id': patient.id if patient else None,
            'patient': patient
        }

    def get_patient_info(self, patient_code: str) -> Optional[Dict[str, Any]]:
        """Get patient information by code"""
        patient = self.patient_service.get_patient_by_code(patient_code)
        
        if not patient:
            return None
        
        return {
            'id': patient.id,
            'patient_code': patient.patient_code,
            'name': patient.name,
            'date_of_birth': patient.date_of_birth.isoformat(),
            'age': patient.get_age(),
            'gender': patient.gender,
            'email': patient.email,
            'phone': patient.phone,
            'address': patient.address,
            'city': patient.city,
            'state': patient.state,
            'zip_code': patient.zip_code,
            'date_created': patient.date_created.isoformat()
        }

    def list_clinician_patients(self, clinician_id: int, limit: int = 50) -> list:
        """Get all patients created by a clinician"""
        patients = self.patient_service.list_patients(
            created_by_id=clinician_id,
            limit=limit
        )
        
        return [
            {
                'id': p.id,
                'patient_code': p.patient_code,
                'name': p.name,
                'age': p.get_age(),
                'gender': p.gender,
                'date_created': p.date_created.isoformat()
            }
            for p in patients
        ]

    # ==================== Utility Methods ====================

    def init_database(self) -> bool:
        """Initialize database tables"""
        try:
            Base.metadata.create_all(bind=engine)
            logger.info('Database initialized successfully')
            return True
        except Exception as e:
            logger.error(f'Database initialization failed: {e}')
            return False

    def get_connection_status(self) -> bool:
        """Test database connection"""
        try:
            session = SessionLocal()
            session.execute("SELECT 1")
            session.close()
            return True
        except Exception as e:
            logger.error(f'Database connection failed: {e}')
            return False


# ==================== Singleton Instance ====================

_db_manager = None


def get_database_manager() -> ClinicalDatabaseManager:
    """Get or create database manager instance (singleton pattern)"""
    global _db_manager
    if _db_manager is None:
        _db_manager = ClinicalDatabaseManager()
    return _db_manager


# ==================== FastAPI Integration Example ====================

"""
# Usage in FastAPI application:

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import date
from db_integration import get_database_manager

app = FastAPI()
db_manager = get_database_manager()

# Initialize database on startup
@app.on_event("startup")
async def startup():
    db_manager.init_database()

class LoginRequest(BaseModel):
    username: str
    password: str

class PatientCreateRequest(BaseModel):
    name: str
    date_of_birth: str  # "YYYY-MM-DD"
    gender: str
    email: str = None

@app.post('/api/auth/login')
async def login(request: LoginRequest):
    result = db_manager.login_clinician(request.username, request.password)
    if not result['success']:
        raise HTTPException(status_code=401, detail=result['message'])
    return {
        'user_id': result['user_id'],
        'role': result['role']
    }

@app.post('/api/patients')
async def create_patient(patient: PatientCreateRequest, clinician_id: int):
    dob = datetime.strptime(patient.date_of_birth, '%Y-%m-%d').date()
    result = db_manager.create_patient(
        name=patient.name,
        date_of_birth=dob,
        gender=patient.gender,
        clinician_id=clinician_id,
        email=patient.email
    )
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['message'])
    return {
        'patient_code': result['patient_code'],
        'patient_id': result['patient_id']
    }

@app.get('/api/patients/{patient_code}')
async def get_patient(patient_code: str):
    patient = db_manager.get_patient_info(patient_code)
    if not patient:
        raise HTTPException(status_code=404, detail='Patient not found')
    return patient
"""


# ==================== Testing ====================

if __name__ == '__main__':
    import json
    
    # Create manager
    db = get_database_manager()
    
    print('\n' + '='*70)
    print('Clinical Database Integration - Quick Start Test')
    print('='*70 + '\n')
    
    # Test database connection
    print('Testing database connection...')
    if db.get_connection_status():
        print('✓ Database connection successful\n')
    else:
        print('✗ Database connection failed\n')
        exit(1)
    
    # Initialize database
    print('Initializing database tables...')
    if db.init_database():
        print('✓ Database tables initialized\n')
    else:
        print('✗ Database initialization failed\n')
    
    # Test 1: Register clinician
    print('Test 1: Register Clinician')
    print('-' * 70)
    result = db.register_clinician(
        username='dr_johnson',
        password='ClinicalPass123!',
        role='doctor',
        email='johnson@clinic.com',
        first_name='Mary',
        last_name='Johnson'
    )
    print(json.dumps(result, indent=2))
    clinician_id = result['user_id']
    
    # Test 2: Login clinician
    print('\nTest 2: Authenticate Clinician')
    print('-' * 70)
    result = db.login_clinician('dr_johnson', 'ClinicalPass123!')
    print(json.dumps({
        'success': result['success'],
        'message': result['message'],
        'user_id': result['user_id'],
        'role': result['role']
    }, indent=2))
    
    # Test 3: Create patient
    if clinician_id:
        print('\nTest 3: Create Patient (Auto-Generated Code)')
        print('-' * 70)
        result = db.create_patient(
            name='Michael Brown',
            date_of_birth=date(1970, 6, 20),
            gender='Male',
            clinician_id=clinician_id,
            email='michael.brown@email.com',
            phone='555-1234',
            city='Seattle',
            state='WA'
        )
        print(json.dumps({
            'success': result['success'],
            'message': result['message'],
            'patient_code': result['patient_code'],
            'patient_id': result['patient_id']
        }, indent=2))
        
        # Test 4: Get patient info
        if result['patient_code']:
            print('\nTest 4: Retrieve Patient Information')
            print('-' * 70)
            patient_info = db.get_patient_info(result['patient_code'])
            if patient_info:
                print(json.dumps(patient_info, indent=2))
        
        # Test 5: List clinician's patients
        print('\nTest 5: List Clinician Patients')
        print('-' * 70)
        patients = db.list_clinician_patients(clinician_id)
        print(f'Found {len(patients)} patient(s):')
        for p in patients:
            print(f"  {p['patient_code']} | {p['name']:20} | Age: {p['age']} | {p['gender']}")
    
    print('\n' + '='*70)
    print('All tests completed!')
    print('='*70 + '\n')
