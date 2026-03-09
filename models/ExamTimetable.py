from pydantic import BaseModel
from typing import List

class ExamTimetableRequest(BaseModel):
    studentcode: str

class ExamTimetableItem(BaseModel):
    studentcode: str
    subject_code: str
    examdate: str
    session: str
    subject_description: str

class ExamTimetableResponse(BaseModel):
    timetable: List[ExamTimetableItem]
