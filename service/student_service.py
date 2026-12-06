from dao.studentDao import StudentDao
from models.student import student_dto as Student
from models.student_data import StudentData


class StudentService:
    def __init__(self, student_dao: StudentDao):
        self.student_dao = student_dao

    # ---- mapping helpers (DTO <-> Entity) ----
    @staticmethod
    def _to_entity(student: Student) -> StudentData:
        return StudentData(**student.model_dump())

    @staticmethod
    def _to_dto(entity: StudentData) -> Student:
        return Student.model_validate(entity, from_attributes=True)

    # ---- business methods ----
    def save_student(self, student: Student) -> Student:
        if self.student_dao.find_by_id(student.student_id) is not None:
            raise ValueError("Student already exists")

        saved = self.student_dao.save(self._to_entity(student))
        return self._to_dto(saved)

    def get_student(self, student_id: str) -> Student:
        entity = self.student_dao.find_by_id(student_id)
        if entity is None:
            raise ValueError("Student not found")
        return self._to_dto(entity)

    def update_student(self, student_id: str, student: Student) -> Student:
        entity = self.student_dao.find_by_id(student_id)
        if entity is None:
            raise ValueError("Student not found")

        # Primary key comes from the URL; don't let the body change it
        entity.full_name = student.full_name
        entity.email = student.email
        entity.age = student.age
        entity.course = student.course

        return self._to_dto(self.student_dao.update(entity))

    def delete_student(self, student_id: str) -> dict:
        entity = self.student_dao.find_by_id(student_id)
        if entity is None:
            raise ValueError("Student not found")

        self.student_dao.delete(entity)
        return {"message": "Student deleted successfully"}
