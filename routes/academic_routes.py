from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models.AcademicYear import AcademicYear

router = APIRouter(prefix="/academic-years", tags=["academic-years"])


@router.get("")
async def get_academic_years(db: Session = Depends(get_db)):
    """Get all academic years ordered by most recent first"""
    query = select(AcademicYear).order_by(AcademicYear.id.desc())
    academic_years = db.execute(query).scalars().all()
    
    return {
        "data": academic_years,
        "count": len(academic_years)
    }
