"""
Clinical Decision Support System - Database Models and Authentication
Uses SQLAlchemy ORM for database operations with secure password hashing
"""

import os
from datetime import datetime, date
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum, ForeignKey, JSON, DECIMAL, Float, Date, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from .models import Base
import bcrypt
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Use shared engine, session and Base from database/models modules


# ==================== Database Models ====================

class User(Base):
    """Clinician/staff user model with password hashing"""
    __tablename__ = 'users'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum('doctor', 'nurse', 'admin'), default='doctor', nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=True)
    first_name = Column(String(100))
    last_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # Relationships
    patients = relationship('Patient', back_populates='creator', foreign_keys='Patient.created_by')

    def set_password(self, password: str) -> None:
        """Hash and store password using bcrypt"""
        if len(password) < 8:
            raise ValueError('Password must be at least 8 characters long')
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def verify_password(self, password: str) -> bool:
        """Verify password against stored hash"""
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                self.password_hash.encode('utf-8')
            )
        except Exception as e:
            logger.error(f'Password verification error: {e}')
            return False

    def update_last_login(self) -> None:
        """Update last login timestamp"""
        self.last_login = datetime.utcnow()

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class Patient(Base):
    """Patient model with auto-generated sequential patient code"""
    __tablename__ = 'patients'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, index=True)
    patient_code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    date_of_birth = Column(Date, nullable=False)
    gender = Column(Enum('Male', 'Female', 'Other'), nullable=False)
    email = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(50), nullable=True)
    state = Column(String(50), nullable=True)
    zip_code = Column(String(10), nullable=True)
    medical_record_number = Column(String(50), unique=True, nullable=True)
    created_by = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    date_created = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # Relationships
    creator = relationship('User', back_populates='patients', foreign_keys=[created_by])
    predictions = relationship('Prediction', back_populates='patient', cascade='all, delete-orphan')

    def get_age(self) -> int:
        """Calculate patient age from DOB"""
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    def __repr__(self):
        return f'<Patient {self.patient_code} - {self.name}>'


class Prediction(Base):
    """Model prediction results"""
    __tablename__ = 'predictions'
    __table_args__ = {'extend_existing': True}

    id = Column(String(50), primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey('patients.id'), nullable=False, index=True)
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False, index=True)
    heart_failure_probability = Column(Float, nullable=True)
    ihd_probability = Column(Float, nullable=True)
    probability = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    model_name = Column(String(100), nullable=True)
    timestamp = Column(DateTime, nullable=True)
    shap_values = Column(JSON, nullable=True)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    patient = relationship('Patient', back_populates='predictions', foreign_keys=[patient_id])

    def __repr__(self):
        return f'<Prediction Patient:{self.patient_id} Risk:{self.risk_level}>'


# ==================== Service Layer ====================

class AuthenticationService:
    """Handle user registration and authentication"""

    @staticmethod
    def register_clinician(
        username: str,
        password: str,
        role: str = 'doctor',
        email: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> tuple[bool, str, Optional[User]]:
        """
        Register a new clinician with secure password hashing
        
        Args:
            username: Unique username
            password: Plain text password (will be hashed)
            role: User role (doctor, nurse, admin)
            email: Optional email address
            first_name: Optional first name
            last_name: Optional last name
            
        Returns:
            Tuple of (success: bool, message: str, user: Optional[User])
        """
        from .database import SessionLocal
        session = SessionLocal()
        try:
            # Input validation
            if not username or len(username) < 3:
                return False, 'Username must be at least 3 characters', None
            
            if not password or len(password) < 8:
                return False, 'Password must be at least 8 characters', None
            
            if role not in ['doctor', 'nurse', 'admin']:
                return False, 'Invalid role. Must be doctor, nurse, or admin', None
            
            # Check if username already exists
            existing_user = session.query(User).filter(User.username == username).first()
            if existing_user:
                return False, f'Username "{username}" already exists', None
            
            # Check if email already exists (if provided)
            if email:
                existing_email = session.query(User).filter(User.email == email).first()
                if existing_email:
                    return False, f'Email "{email}" already registered', None
            
            # Create new user
            new_user = User(
                username=username,
                role=role,
                email=email,
                first_name=first_name,
                last_name=last_name
            )
            
            # Set password (will be hashed)
            new_user.set_password(password)
            
            # Add to database
            session.add(new_user)
            session.commit()
            
            logger.info(f'Successfully registered clinician: {username} ({role})')
            return True, f'Clinician "{username}" registered successfully', new_user
            
        except IntegrityError as e:
            session.rollback()
            logger.error(f'Integrity error during registration: {e}')
            return False, 'Registration failed due to duplicate data', None
        except ValueError as e:
            session.rollback()
            return False, str(e), None
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f'Database error during registration: {e}')
            return False, 'Database error occurred during registration', None
        finally:
            session.close()

    @staticmethod
    def authenticate_clinician(username: str, password: str) -> tuple[bool, str, Optional[User]]:
        """
        Authenticate clinician with username and password
        
        Args:
            username: Clinician username
            password: Plain text password
            
        Returns:
            Tuple of (success: bool, message: str, user: Optional[User])
        """
        from .database import SessionLocal
        session = SessionLocal()
        try:
            # Find user by username
            user = session.query(User).filter(User.username == username).first()
            
            if not user:
                logger.warning(f'Login attempt with non-existent username: {username}')
                return False, 'Invalid username or password', None
            
            # Check if user is active
            if user.is_active is False:
                logger.warning(f'Login attempt with inactive user: {username}')
                return False, 'User account is inactive', None
            
            # Verify password
            if not user.verify_password(password):
                logger.warning(f'Failed password attempt for user: {username}')
                return False, 'Invalid username or password', None
            
            # Update last login
            user.update_last_login()
            session.commit()
            
            logger.info(f'Successfully authenticated: {username}')
            return True, f'Welcome, {user.first_name or username}!', user
            
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f'Database error during authentication: {e}')
            return False, 'Authentication service error', None
        finally:
            session.close()


class PatientService:
    """Handle patient management including auto-generated codes"""

    @staticmethod
    def generate_patient_code(session) -> str:
        """
        Generate sequential patient code (PAT-0001, PAT-0002, etc.)
        
        Args:
            session: SQLAlchemy session
            
        Returns:
            Generated patient code string
        """
        patient_count = session.query(Patient).count()
        next_num = patient_count + 1
        return f'PAT-{str(next_num).zfill(4)}'

    @staticmethod
    def add_patient(
        name: str,
        date_of_birth: date,
        gender: str,
        created_by_id: int,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        zip_code: Optional[str] = None,
        medical_record_number: Optional[str] = None
    ) -> tuple[bool, str, Optional[Patient]]:
        """
        Add new patient with auto-generated sequential code
        
        Args:
            name: Patient full name
            date_of_birth: Patient date of birth
            gender: Patient gender (Male, Female, Other)
            created_by_id: ID of clinician creating the record
            email, phone, address, etc: Optional contact/location info
            medical_record_number: Optional MRN
            
        Returns:
            Tuple of (success: bool, message: str, patient: Optional[Patient])
        """
        from .database import SessionLocal
        session = SessionLocal()
        try:
            # Input validation
            if not name or len(name) < 2:
                return False, 'Patient name must be at least 2 characters', None
            
            if not isinstance(date_of_birth, date):
                return False, 'Invalid date of birth format', None
            
            if date_of_birth >= date.today():
                return False, 'Date of birth must be in the past', None
            
            if gender not in ['Male', 'Female', 'Other']:
                return False, 'Invalid gender. Must be Male, Female, or Other', None
            
            # Verify clinician exists and is active
            creator = session.query(User).filter(User.id == created_by_id).first()
            if creator is None or creator.is_active is False:
                return False, 'Invalid or inactive clinician', None
            
            # Generate patient code
            patient_code = PatientService.generate_patient_code(session)
            
            # Check if medical record number is unique (if provided)
            if medical_record_number:
                existing_mrn = session.query(Patient).filter(
                    Patient.medical_record_number == medical_record_number
                ).first()
                if existing_mrn:
                    return False, f'Medical record number "{medical_record_number}" already exists', None
            
            # Create new patient
            new_patient = Patient(
                patient_code=patient_code,
                name=name,
                date_of_birth=date_of_birth,
                gender=gender,
                email=email,
                phone=phone,
                address=address,
                city=city,
                state=state,
                zip_code=zip_code,
                medical_record_number=medical_record_number,
                created_by=created_by_id
            )
            
            # Add to database
            session.add(new_patient)
            session.commit()
            
            # Refresh to get all fields
            session.refresh(new_patient)
            
            logger.info(f'New patient created: {patient_code} - {name} by {creator.username}')
            return True, f'Patient "{name}" added successfully with code {patient_code}', new_patient
            
        except IntegrityError as e:
            session.rollback()
            logger.error(f'Integrity error during patient creation: {e}')
            return False, 'Patient creation failed due to duplicate data', None
        except SQLAlchemyError as e:
            session.rollback()
            logger.error(f'Database error during patient creation: {e}')
            return False, 'Database error occurred during patient creation', None
        finally:
            session.close()

    @staticmethod
    def get_patient(patient_id: int) -> Optional[Patient]:
        """Retrieve patient by ID"""
        from .database import SessionLocal
        session = SessionLocal()
        try:
            patient = session.query(Patient).filter(Patient.id == patient_id).first()
            session.expunge_all()  # Detach from session before returning
            return patient
        finally:
            session.close()

    @staticmethod
    def get_patient_by_code(patient_code: str) -> Optional[Patient]:
        """Retrieve patient by patient code"""
        from .database import SessionLocal
        session = SessionLocal()
        try:
            patient = session.query(Patient).filter(
                Patient.patient_code == patient_code,
                Patient.is_active == True
            ).first()
            session.expunge_all()
            return patient
        finally:
            session.close()

    @staticmethod
    def list_patients(created_by_id: int, limit: int = 50) -> list:
        """Get patients created by a specific clinician"""
        from .database import SessionLocal
        session = SessionLocal()
        try:
            patients = session.query(Patient).filter(
                Patient.created_by == created_by_id,
                Patient.is_active == True
            ).order_by(Patient.date_created.desc()).limit(limit).all()
            session.expunge_all()
            return patients
        finally:
            session.close()


# ==================== Database Initialization ====================

def init_db():
    """Initialize database tables"""
    try:
        from .database import engine
        Base.metadata.create_all(bind=engine)
        logger.info('Database tables created successfully')
    except SQLAlchemyError as e:
        logger.error(f'Error creating database tables: {e}')
        raise
