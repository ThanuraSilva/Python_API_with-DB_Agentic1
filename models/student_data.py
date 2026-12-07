from sqlalchemy import Column, Integer, String
from dao.database import Base


class StudentData(Base):
    __tablename__ = 'student_lw'

    student_id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True)
    age = Column(Integer, nullable=False)
    course = Column(String(255), nullable=False)
