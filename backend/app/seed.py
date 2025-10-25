"""
Database seeding script for initial data.
"""
import os
import sys
from sqlalchemy.orm import Session
from backend.app.db import SessionLocal, engine, Base
from backend.app.models import User, UserRole
from backend.app.api.auth import get_password_hash

def create_initial_data():
    """Create initial users and data."""
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if superadmin already exists
        existing_superadmin = db.query(User).filter(User.email == "admin@yomatoons.com").first()
        if existing_superadmin:
            print("Superadmin user already exists")
            return
        
        # Create superadmin user
        superadmin = User(
            email="admin@yomatoons.com",
            password_hash=get_password_hash("admin123"),
            role=UserRole.SUPERADMIN
        )
        db.add(superadmin)
        
        # Create admin user
        admin = User(
            email="admin@example.com",
            password_hash=get_password_hash("admin123"),
            role=UserRole.ADMIN
        )
        db.add(admin)
        
        # Create regular user
        user = User(
            email="user@example.com",
            password_hash=get_password_hash("user123"),
            role=UserRole.USER
        )
        db.add(user)
        
        db.commit()
        
        print("Initial users created:")
        print("- Superadmin: admin@yomatoons.com / admin123")
        print("- Admin: admin@example.com / admin123")
        print("- User: user@example.com / user123")
        
    except Exception as e:
        print(f"Error creating initial data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_initial_data()
