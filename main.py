from fastapi import FastAPI
from controller.student_controller import router as student_router
from dao.database import Base, engine
import models.student_data

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="student-data-api",
    version= "1.0.0"
)

app.include_router(student_router)

@app.get("/")
def heart_beat():
    return {"message":"Student API is working"}

