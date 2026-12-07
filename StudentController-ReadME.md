# Student Controller Manual

How [controller/student_controller.py](controller/student_controller.py) works, and the FastAPI syntax it uses.

## Contents

1. [What the controller does](#1-what-the-controller-does)
2. [Imports](#2-imports)
3. [`APIRouter`: grouping routes](#3-apirouter-grouping-routes)
4. [`Depends`: dependency injection](#4-depends-dependency-injection)
5. [Route decorators](#5-route-decorators)
6. [Function parameters: path, body and dependencies](#6-function-parameters-path-body-and-dependencies)
7. [`status` codes](#7-status-codes)
8. [Errors: `try` / `except` / `raise HTTPException`](#8-errors-try--except--raise-httpexception)
9. [Return values become JSON](#9-return-values-become-json)
10. [The four routes, one by one](#10-the-four-routes-one-by-one)
11. [Syntax cheat sheet](#11-syntax-cheat-sheet)

---

## 1. What the controller does

The controller is the **front door** of the API. It receives HTTP requests, passes the work to the service, and turns the result into an HTTP response.

```
HTTP request
   ↓
Controller  (student_controller.py)   ← reads URL + JSON, picks the status code
   ↓
Service     (student_service.py)      ← business rules ("already exists?", "not found?")
   ↓
DAO         (StudentDao.py)           ← talks to the database
   ↓
MySQL
```

The controller does **not** talk to the database or decide business rules. It only:

- defines the URLs (routes),
- reads input from the request,
- calls the service,
- turns errors into HTTP status codes (404, 409).

---

## 2. Imports

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from dao.database import get_db
from dao.StudentDao import StudentDao
from model.student import student_dto as Student
from service.student_service import StudentService
```

| Import | Used for |
|---|---|
| `APIRouter` | A group of routes that `main.py` adds to the app |
| `Depends` | Tells FastAPI to build a value for you (dependency injection) |
| `HTTPException` | Stops the request and sends an error response |
| `status` | Named HTTP status codes, such as `status.HTTP_404_NOT_FOUND` |
| `Session` | Type of the database session, used in a type hint |
| `get_db` | Gives one database session per request |
| `StudentDao`, `StudentService` | The layers below the controller |
| `student_dto as Student` | The Pydantic model for the JSON body |

### Syntax: `import ... as ...` (alias)

```python
from model.student import student_dto as Student
```

The class is really called `student_dto`, but inside this file you can write `Student` instead. Only the name changes; it is the same class.

---

## 3. `APIRouter`: grouping routes

```python
router = APIRouter(prefix="/student", tags=["Student"])
```

| Argument | Meaning |
|---|---|
| `prefix="/student"` | Added to the start of every route in this file. `"/{student_id}"` becomes `/student/{student_id}`. |
| `tags=["Student"]` | Groups these routes under a **Student** heading in Swagger (`/docs`). |

The router does nothing on its own. [main.py](main.py) connects it to the app:

```python
from controller.student_controller import router as student_router
app.include_router(student_router)
```

---

## 4. `Depends`: dependency injection

This is the most important syntax in the file.

```python
def get_student_service(db: Session = Depends(get_db)) -> StudentService:
    return StudentService(StudentDao(db))
```

### What `Depends(...)` means

Writing `x = Depends(some_function)` as a parameter tells FastAPI:

> "Before calling this function, run `some_function()` and pass its result in as `x`."

You never call `get_db()` or `get_student_service()` yourself. FastAPI calls them for every request.

### The chain in this file

```
get_db()                     → opens a database session (db)
   ↓ Depends(get_db)
get_student_service(db)      → builds StudentDao(db), then StudentService(dao)
   ↓ Depends(get_student_service)
save_student(..., service)   → your route receives a ready-to-use service
```

So for each request:

1. FastAPI runs `get_db()` and gets a session.
2. It passes that session into `get_student_service()`, which builds the DAO and the service.
3. It passes the service into the route function.
4. After the response is sent, `get_db()` closes the session (its `finally` block).

### Why not create the service inside each route?

Without `Depends`, every route would repeat the same setup:

```python
# Repeated in every route — avoid this
def save_student(student: Student):
    db = SessionLocal()
    try:
        service = StudentService(StudentDao(db))
        ...
    finally:
        db.close()
```

With `Depends`, the setup lives in one place (`get_student_service`), and every route just asks for `service`.

### Syntax: `-> StudentService` (return type hint)

```python
def get_student_service(...) -> StudentService:
```

`->` says what type the function returns. Python doesn't enforce it, but it helps your editor and readers.

### Syntax: `db: Session = Depends(get_db)`

Read it in three parts:

| Part | Meaning |
|---|---|
| `db` | parameter name |
| `: Session` | type hint: this is a SQLAlchemy session |
| `= Depends(get_db)` | where the value comes from |

---

## 5. Route decorators

A **decorator** is the `@...` line above a function. Here, it registers the function as a route for one HTTP method and URL.

```python
@router.post("", status_code=status.HTTP_201_CREATED)
@router.get("/{student_id}")
@router.patch("/{student_id}")
@router.delete("/{student_id}")
```

| Decorator | HTTP method | Full URL (with prefix) | Purpose |
|---|---|---|---|
| `@router.post("")` | POST | `/student` | Create |
| `@router.get("/{student_id}")` | GET | `/student/{student_id}` | Read |
| `@router.patch("/{student_id}")` | PATCH | `/student/{student_id}` | Update |
| `@router.delete("/{student_id}")` | DELETE | `/student/{student_id}` | Delete |

### Syntax: `""` as the path

```python
@router.post("")
```

The empty string means "just the prefix", so the URL is exactly `/student`. If you wrote `"/"`, the URL would be `/student/`, with a trailing slash.

### Syntax: `status_code=...` in the decorator

```python
@router.post("", status_code=status.HTTP_201_CREATED)
```

Sets the status code for a **successful** response. Without it, FastAPI uses `200 OK`. `201 Created` is the standard code after creating something.

### Syntax: `{student_id}` (path parameter)

```python
@router.get("/{student_id}")
```

The curly braces mark a part of the URL that changes. For `GET /student/S001`, FastAPI takes `S001` and passes it in as `student_id`.

---

## 6. Function parameters: path, body and dependencies

FastAPI looks at each parameter **name and type** to decide where its value comes from.

```python
def update_student(student_id: str, student: Student, service: StudentService = Depends(get_student_service)):
```

| Parameter | How FastAPI recognises it | Comes from |
|---|---|---|
| `student_id: str` | Its name matches `{student_id}` in the URL | **Path** (the URL) |
| `student: Student` | Its type is a Pydantic `BaseModel` | **Body** (the JSON sent with the request) |
| `service: ... = Depends(...)` | Its default is `Depends(...)` | **Dependency** (built by FastAPI) |

### What FastAPI does with the body

For `student: Student`, FastAPI:

1. reads the JSON body,
2. checks every field against `student_dto` (`full_name: str`, `age: int`, ...),
3. creates a `Student` object if it's valid,
4. sends back **422 Unprocessable Entity** automatically if it isn't (for example, `"age": "abc"` or a missing field).

So the route code never has to check the JSON itself.

> **Note:** the update route is `PATCH`, but its body is the full `Student` model, so all five fields are still required. A real partial update would need a second model whose fields are optional.

---

## 7. `status` codes

```python
status.HTTP_201_CREATED      # 201
status.HTTP_404_NOT_FOUND    # 404
status.HTTP_409_CONFLICT     # 409
```

These are named constants for HTTP status numbers. `status.HTTP_404_NOT_FOUND` is just `404`, but the name says what it means, and your editor can autocomplete it.

| Code | Name | Used in this file when |
|---|---|---|
| 200 | OK | GET, PATCH or DELETE succeeds (the default) |
| 201 | Created | POST succeeds |
| 404 | Not Found | The student ID doesn't exist |
| 409 | Conflict | POST with a student ID that already exists |
| 422 | Unprocessable Entity | The JSON body is invalid (sent automatically by FastAPI) |

---

## 8. Errors: `try` / `except` / `raise HTTPException`

Every route uses the same pattern:

```python
try:
    saved = service.save_student(student)
except ValueError as e:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
```

### Step by step

1. **`try:`** runs the service call.
2. If the service finds a problem, it does `raise ValueError("Student already exists")`.
3. **`except ValueError as e:`** catches that error and stores it in `e`.
4. **`raise HTTPException(...)`** stops the route and makes FastAPI send an error response.

### Syntax: `except ValueError as e`

`as e` gives the caught error a name, so you can use its message. `str(e)` turns it into the text you passed in, such as `"Student already exists"`.

### Syntax: `HTTPException(status_code=..., detail=...)`

| Argument | Becomes |
|---|---|
| `status_code` | The HTTP status of the response |
| `detail` | The JSON body: `{"detail": "..."}` |

Example response for a duplicate student:

```http
HTTP/1.1 409 Conflict

{"detail": "Student already exists"}
```

### Why the service doesn't raise `HTTPException` itself

The service only knows about **business rules**, not HTTP. It raises a plain `ValueError`. The controller decides which HTTP code that means:

- In `save_student`, a `ValueError` means "already exists" → **409**.
- In the other routes, a `ValueError` means "not found" → **404**.

This keeps the service reusable outside a web API, for example in a script or a test.

---

## 9. Return values become JSON

```python
return {"message": "Student saved successfully", "student": saved}
```

Whatever a route returns, FastAPI converts it to JSON. Here `saved` is a Pydantic `Student` object, and FastAPI converts it too:

```json
{
  "message": "Student saved successfully",
  "student": {
    "full_name": "John Doe",
    "student_id": "S001",
    "email": "john@example.com",
    "age": 21,
    "course": "Computer Science"
  }
}
```

Routes can return:

- a **dict** (`save_student`, `update_student`): a custom message plus the data,
- the **service result directly** (`get_student`, `delete_student`).

---

## 10. The four routes, one by one

### `POST /student` — create

```python
@router.post("", status_code=status.HTTP_201_CREATED)
def save_student(student: Student, service: StudentService = Depends(get_student_service)):
    try:
        saved = service.save_student(student)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return {"message": "Student saved successfully", "student": saved}
```

- Input: JSON body → `student`.
- Success: **201** with the saved student.
- Error: **409** if the student ID already exists.
- `return` is **after** the `try`/`except`, so it only runs when there was no error.

### `GET /student/{student_id}` — read

```python
@router.get("/{student_id}")
def get_student(student_id: str, service: StudentService = Depends(get_student_service)):
    try:
        return service.get_student(student_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
```

- Input: `student_id` from the URL.
- Success: **200** with the student.
- Error: **404** if not found.
- `return` is **inside** the `try`. Both styles work; this one is shorter when you return the result unchanged.

### `PATCH /student/{student_id}` — update

```python
@router.patch("/{student_id}")
def update_student(student_id: str, student: Student, service: StudentService = Depends(get_student_service)):
    try:
        updated = service.update_student(student_id, student)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return {"message": "Student updated successfully", "student": updated}
```

- Input: `student_id` from the URL **and** the JSON body.
- Success: **200** with the updated student.
- Error: **404** if not found.
- The ID in the URL decides which student is updated. The service ignores `student_id` in the body, so the ID can't be changed.

### `DELETE /student/{student_id}` — delete

```python
@router.delete("/{student_id}")
def delete_student(student_id: str, service: StudentService = Depends(get_student_service)):
    try:
        return service.delete_student(student_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
```

- Input: `student_id` from the URL.
- Success: **200** with `{"message": "Student deleted successfully"}`.
- Error: **404** if not found.

---

## 11. Syntax cheat sheet

| Syntax | Meaning |
|---|---|
| `from x import y as z` | Import `y`, but call it `z` in this file |
| `APIRouter(prefix=..., tags=[...])` | A group of routes with a shared URL start and Swagger heading |
| `@router.post("")` | Register the function for `POST` on the prefix URL |
| `@router.get("/{id}")` | Register for `GET`; `{id}` is a path parameter |
| `status_code=status.HTTP_201_CREATED` | Status code for a successful response |
| `name: str` (matches `{name}`) | Path parameter, read from the URL |
| `name: SomeBaseModel` | Request body, read and validated from JSON |
| `name: T = Depends(func)` | FastAPI runs `func` and passes the result in |
| `def f(...) -> T:` | Type hint: the function returns a `T` |
| `except ValueError as e:` | Catch a `ValueError` and name it `e` |
| `raise HTTPException(status_code=..., detail=...)` | Stop and send an error response |
| `str(e)` | The error's message as text |
| `return {...}` | FastAPI sends it as JSON |
