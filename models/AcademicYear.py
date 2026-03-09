from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from database import Base


class AcademicYear(Base):
    """AcademicYear model for storing academic year information"""
    __tablename__ = "academic_years"
    
    id = Column(Integer, primary_key=True, index=True)
    year = Column(String, unique=True, index=True)
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime)
    is_active = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<AcademicYear(id={self.id}, year={self.year}, is_active={self.is_active})>"
