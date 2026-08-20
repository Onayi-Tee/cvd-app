from datetime import date
import logging
from .database import SessionLocal, engine
from .db_models import AuthenticationService, PatientService
from .db_models import User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def seed():
    session = SessionLocal()
    try:
        # Check for existing clinician
        existing = session.query(User).filter(User.username == 'dr_smith').first()
        if existing:
            logger.info(f"Clinician already exists: {existing.username} (id={existing.id})")
            clinician_id = existing.id
        else:
            success, msg, user = AuthenticationService.register_clinician(
                username='dr_smith',
                password='SecurePass123!',
                role='doctor',
                email='smith@clinic.com',
                first_name='John',
                last_name='Smith'
            )
            if not success:
                logger.error(f"Could not create clinician: {msg}")
                return
            # Query for created user id to avoid DetachedInstanceError
            created = session.query(User).filter(User.username == 'dr_smith').first()
            if not created:
                logger.error('Could not retrieve created clinician from DB')
                return
            clinician_id = created.id
            logger.info(f"Created clinician dr_smith with id={clinician_id}")

        # Ensure at least one patient exists
        patients = PatientService.list_patients(clinician_id)
        if patients:
            logger.info(f"Found {len(patients)} patients for clinician id={clinician_id}")
        else:
            success, msg, patient = PatientService.add_patient(
                name='John Doe',
                date_of_birth=date(1965, 3, 15),
                gender='Male',
                created_by_id=clinician_id,
                email='john.doe@email.com'
            )
            if success:
                logger.info(f"Created patient with code={patient.patient_code}")
            else:
                logger.error(f"Could not create patient: {msg}")

    finally:
        session.close()

if __name__ == '__main__':
    seed()
