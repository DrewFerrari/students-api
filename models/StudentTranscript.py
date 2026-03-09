from pydantic import BaseModel


class StudentTranscriptRequest(BaseModel):
    studentcode: str

class StudentTranscriptResponse(BaseModel):
    status: str
    message: str


class StudentTranscriptResponseItem(BaseModel):
    transcripts: list
    overall_decision: str
    degree_classification: str