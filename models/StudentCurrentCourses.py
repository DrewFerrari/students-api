from pydantic import BaseModel
from typing import List

class StudentCurrentCourseItem(BaseModel):
    id: str
    shortname: str
    fullname: str
    startdate: str

class StudentCurrentCoursesResponse(BaseModel):
    courses: List[StudentCurrentCourseItem]
