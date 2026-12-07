# Student Data API

A small REST API for managing student records, built with **FastAPI**, **SQLAlchemy** and **MySQL**. It shows a layered design (controller → service → DAO → database) with full CRUD: create, read, update and delete.

## Contents

- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [How a request flows](#how-a-request-flows)
- [Getting started](#getting-started)
- [Database (MySQL)](#database-mysql)
- [Running the API](#running-the-api)
- [API endpoints](#api-endpoints)
- [Data model](#data-model)
- [Error responses](#error-responses)
- [Further reading](#further-reading)

---

## Tech stack

| Tool | Role |
|---|---|
| [FastAPI](https://fastapi.tiangolo.com/) | Web framework: routes, validation, Swagger docs |
| [Uvicorn](https://www.uvicorn.org/) | ASGI server that runs the app |
| [SQLAlchemy 2](https://www.sqlalchemy.org/) | ORM: maps Python classes to MySQL tables |
| [mysql-connector-python](https://dev.mysql.com/doc/connector-python/en/) | Driver SQLAlchemy uses to talk to MySQL |
| [Pydantic 2](https://docs.pydantic.dev/) | Validates request and response JSON |

---

## Project structure

```
pythonAPIandDB/
├── main.py                         # App entry point: creates tables, registers routes
├── controller/
│   └── student_controller.py       # HTTP routes for /student
├── service/
│   └── student_service.py          # Business rules + DTO ⇄ entity mapping
├── dao/
│   ├── database.py                 # Engine, session factory, Base, get_db()
│   └── studentDao.py               # Database operations (save, find, update, delete)
├── models/
│   ├── student.py                  # Pydantic model (DTO) for JSON in/out
│   └── student_data.py             # SQLAlchemy model (entity) for the table
├── requirements.txt
├── DBConfigs-ReadME.md             # Manual: how dao/database.py works
└── StudentController-ReadME.md     # Manual: how the controller works
```

---

## How a request flows

```
HTTP request
   ↓
Controller  (controller/student_controller.py)  ← reads URL + JSON, picks the status code
   ↓
Service     (service/student_service.py)        ← business rules ("already exists?", "not found?")
   ↓
DAO         (dao/studentDao.py)                 ← talks to the database
   ↓
MySQL
```

Each layer has one job:

- **Controller** defines the URLs, reads input, calls the service, and turns errors into HTTP status codes.
- **Service** applies the rules and converts between the Pydantic DTO (`student_dto`) and the SQLAlchemy entity (`StudentData`).
- **DAO** runs the actual database operations through a SQLAlchemy session.

FastAPI's `Depends` wires these together: for every request it opens a session with `get_db()`, builds `StudentDao(db)` and `StudentService(dao)`, and passes the service into the route.

---

## Getting started

### Prerequisites

- Python 3.10 or newer (the code uses the `X | None` type syntax)
- A running MySQL server

### Install

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
```

---

## Database (MySQL)

### 1. Create the database and a user for the app

Sign in to MySQL (on Ubuntu: `sudo mysql`) and run:

```sql
CREATE DATABASE agentic_1_class;

CREATE USER 'student_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON agentic_1_class.* TO 'student_user'@'localhost';
FLUSH PRIVILEGES;
```

Using a dedicated user avoids the common `Access denied for user 'root'@'localhost'` error, since on Ubuntu `root` usually has no password and signs in through `sudo`.

### 2. Point the app at it

Edit `DATABASE_URL` in [dao/database.py](dao/database.py):

```python
DATABASE_URL = "mysql+mysqlconnector://student_user:your_password@localhost:3306/agentic_1_class"
```

Format:

```
mysql+mysqlconnector://<user>:<password>@<host>:<port>/<database>
```

> **Special characters in the password** must be URL-encoded. For example, `@` becomes `%40`, so the password `pass@123` is written `pass%40123`.

### 3. Tables

You don't need to create tables by hand. When the app starts, [main.py](main.py) runs:

```python
Base.metadata.create_all(bind=engine)
```

which creates the `student_lw` table if it doesn't exist yet.

> **Tip:** don't commit real passwords. Keep them in a `.env` file, load them with `python-dotenv`, and add `.env` to `.gitignore`.

For a line-by-line explanation of the connection setup, see [DBConfigs-ReadME.md](DBConfigs-ReadME.md).

---

## Running the API

From the project folder, with the virtual environment active:

```bash
uvicorn main:app --reload
```

| URL | What you get |
|---|---|
| http://127.0.0.1:8000/ | Health check: `{"message": "Student API is working"}` |
| http://127.0.0.1:8000/docs | Swagger UI: try every endpoint in the browser |
| http://127.0.0.1:8000/redoc | ReDoc API reference |

`--reload` restarts the server whenever you save a file. Leave it out in production.

---

## API endpoints

All student routes are under `/student`.

| Method | URL | Body | Success | Errors |
|---|---|---|---|---|
| `GET` | `/` | — | `200` health check | — |
| `POST` | `/student` | Student JSON | `201` student saved | `409` ID already exists, `422` invalid JSON |
| `GET` | `/student/{student_id}` | — | `200` the student | `404` not found |
| `PATCH` | `/student/{student_id}` | Student JSON | `200` student updated | `404` not found, `422` invalid JSON |
| `DELETE` | `/student/{student_id}` | — | `200` deleted message | `404` not found |

### Examples (curl)

**Create**

```bash
curl -X POST http://127.0.0.1:8000/student \
  -H "Content-Type: application/json" \
  -d '{"student_id": 1, "full_name": "John Doe", "email": "john@example.com", "age": 21, "course": "Computer Science"}'
```

```json
{
  "message": "Student saved successfully",
  "student": {
    "student_id": 1,
    "full_name": "John Doe",
    "email": "john@example.com",
    "age": 21,
    "course": "Computer Science"
  }
}
```

**Read**

```bash
curl http://127.0.0.1:8000/student/1
```

**Update**

```bash
curl -X PATCH http://127.0.0.1:8000/student/1 \
  -H "Content-Type: application/json" \
  -d '{"student_id": 1, "full_name": "John Doe", "email": "john.doe@example.com", "age": 22, "course": "Software Engineering"}'
```

The ID in the URL decides which student is updated; the `student_id` in the body is ignored, so a student's ID can't be changed. All five fields are still required, because the route uses the full `student_dto` model.

**Delete**

```bash
curl -X DELETE http://127.0.0.1:8000/student/1
```

```json
{"message": "Student deleted successfully"}
```

---

## Data model

The same student exists in two forms:

| Field | Pydantic DTO ([models/student.py](models/student.py)) | MySQL column ([models/student_data.py](models/student_data.py)) |
|---|---|---|
| `student_id` | `int` | `INTEGER`, primary key |
| `full_name` | `str` | `VARCHAR(100)`, not null |
| `email` | `str` | `VARCHAR(100)`, unique |
| `age` | `int` | `INTEGER`, not null |
| `course` | `str` | `VARCHAR(255)`, not null |

- **`student_dto`** (Pydantic) checks the JSON coming in and shapes the JSON going out.
- **`StudentData`** (SQLAlchemy) maps to the `student_lw` table.
- [service/student_service.py](service/student_service.py) converts between them with `_to_entity()` and `_to_dto()`.

---

## Error responses

Errors come back as JSON with a `detail` field:

```json
{"detail": "Student not found"}
```

| Code | When |
|---|---|
| `404 Not Found` | No student with that ID (GET, PATCH, DELETE) |
| `409 Conflict` | POST with an ID that already exists |
| `422 Unprocessable Entity` | Body is missing a field or has the wrong type (sent automatically by FastAPI) |

The service raises a plain `ValueError`; the controller decides which HTTP code it means. This keeps the service free of web-specific code.

---

## Further reading

- [DBConfigs-ReadME.md](DBConfigs-ReadME.md): engine, sessions, `Base` and `get_db()` explained step by step
- [StudentController-ReadME.md](StudentController-ReadME.md): `APIRouter`, `Depends`, route decorators, path/body parameters and error handling explained
