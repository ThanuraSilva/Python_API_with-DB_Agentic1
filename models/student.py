from pydantic import BaseModel

class student_dto(BaseModel):
    student_id:int
    full_name:str
    email:str
    age:int
    course:str

    