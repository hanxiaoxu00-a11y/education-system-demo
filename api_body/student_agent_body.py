from pydantic import BaseModel


class StudentAgentOut(BaseModel):
    pass

class StudentAgentResp(BaseModel):
    message : str
    data : StudentAgentOut