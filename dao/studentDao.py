from sqlalchemy.orm import Session
from models.student_data import StudentData

class StudentDao:
    def __init__(self, db:Session):
        self.db = db


    # Save Data
    def saveData(self,student:StudentData) -> StudentData:
        self.db.add(student)
        self.db.commit()
        self.db.refresh(student)
        return student
    # Get Data
    def find_by_id(self, student_id: str) -> StudentData | None:
        return self.db.get(StudentData,student_id)
    
    # Update
    def update(self,student:StudentData) -> StudentData:
        self.db.commit()
        self.db.refresh(student)
        return student
    
    # Delete
    def delete (self,student:StudentData) -> None:
        self.db.delete(student)
        self.db.commit()


