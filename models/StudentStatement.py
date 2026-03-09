from pydantic import BaseModel


class StudentStatementRequest(BaseModel):
    studentcode: str
    currency: str


class TransactionItem(BaseModel):
    Account: str
    TxDate: str
    fDebit: float
    fCredit: float
    Description: str
    Reference: str
    cReference2: str
    DTStamp: str
    fOutstanding: float


class StudentStatementResponse(BaseModel):
    account_statement: list[TransactionItem]
