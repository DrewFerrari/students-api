from pydantic import BaseModel
 
class StudentBalanceRequest(BaseModel):
    studentcode: str
    

class StudentBalanceItem(BaseModel):
    balance: float
    fbalance: float
    

class StudentBalanceResponse(BaseModel):
    account: StudentBalanceItem

