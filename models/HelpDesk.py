from pydantic import BaseModel


class HelpDeskRequest(BaseModel):
    topic: str
    subject: str
    message: str


class HelpDeskResponse(BaseModel):
    status: str
    message: str
