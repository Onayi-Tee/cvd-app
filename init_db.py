#!/usr/bin/env python
"""
Initialize the CVD App database with all required tables.
This script uses SQLAlchemy ORM to create tables.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from backend.database import engine, SessionLocal
from backend.models import Base, PatientModel, PredictionModel, PredictionRecordModel

def init_db():
    """Create all tables in the database."""
    print("Creating database tables...")
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        print("✓ All tables created successfully!")
        
        # List tables
        with engine.connect() as conn:
            inspector = __import__('sqlalchemy').inspect(engine)
            tables = inspector.get_table_names()
            print(f"\n✓ Database tables: {tables}")
            
            for table_name in tables:
                columns = inspector.get_columns(table_name)
                print(f"\n✓ Table '{table_name}' columns:")
                for col in columns:
                    col_type = col['type']
                    nullable = "NULL" if col['nullable'] else "NOT NULL"
                    print(f"  - {col['name']}: {col_type} {nullable}")
        
        print("\n✓ Database initialization complete!")
        return True
        
    except Exception as e:
        print(f"✗ Error creating tables: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = init_db()
    sys.exit(0 if success else 1)
