from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from dao.database import get_db
from dao.studentDao import StudentDao
from models.student import student_dto as Student
from service.student_service import StudentService

router = APIRouter(prefix="/student", tags=["Student"])

# The value comes from dao.database | Session-> type hint: this is a SQLAlchemy session | db -> Parameter name
def get_student_service(db: Session = Depends(get_db)) -> StudentService:
    return StudentService(StudentDao(db))


# Depends says, Before calling this function, run get_student_service()
@router.post("", status_code=status.HTTP_201_CREATED)
def save_student(student: Student, service: StudentService = Depends(get_student_service)):
    try:
        saved = service.save_student(student)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return {"message": "Student saved successfully", "student": saved}


@router.get("/{student_id}")
def get_student(student_id: str, service: StudentService = Depends(get_student_service)):
    try:
        return service.get_student(student_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/{student_id}")
def update_student(student_id: str, student: Student, service: StudentService = Depends(get_student_service)):
    try:
        updated = service.update_student(student_id, student)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return {"message": "Student updated successfully", "student": updated}


@router.delete("/{student_id}")
def delete_student(student_id: str, service: StudentService = Depends(get_student_service)):
    try:
        return service.delete_student(student_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
