from pydantic import BaseModel
from typing import List
 

class StudentProgramItem(BaseModel):
    userid: int
    shortname: str
    degree: str
    region: str
    nationalid: str
    gender: str
    dod: str
    nationality: str
    faculty: str
    intake: int
    studydesciption: str
    status_id: int
    degree_class: int
    studentmobile: int


class StudentProgramsResponse(BaseModel):
    programs: List[StudentProgramItem]

