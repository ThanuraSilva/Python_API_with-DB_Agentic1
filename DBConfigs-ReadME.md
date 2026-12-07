# DB Configuration Manual

Explanations of how each part of this project works.

## Contents

- [dao/database.py](#daodatabasepy) — database connection setup

---

## dao/database.py

[dao/database.py](dao/database.py) sets up the connection to MySQL once. The rest of the app imports from it whenever it needs the database.

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = (
   "mysql+pymysql://root:mysql@localhost:3306/student_db"
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### How it fits together

```
DATABASE_URL → engine (connection pool) → SessionLocal (session factory) → get_db() (one session per request)
                                                    Base → your table models (StudentData)
```

### 1. Imports

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
```

These bring in the three SQLAlchemy tools the file uses: the engine, the session factory and the model base class.

### 2. `DATABASE_URL`

```python
"mysql+pymysql://root:mysql@localhost:3306/student_db"
```

This is the address of your database. Read it piece by piece:

| Part               | Meaning                                                 |
| ------------------ | ------------------------------------------------------- |
| `mysql`          | the kind of database                                    |
| `+pymysql`       | the driver that talks to it (the `PyMySQL` package)   |
| `root:mysql`     | username `root`, password `mysql`                   |
| `localhost:3306` | the server is on this computer, on MySQL's default port |
| `student_db`     | the database to use                                     |

General format:

```
mysql+pymysql://<user>:<password>@<host>:<port>/<database>
```

### 3. `engine`

```python
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
```

The **engine** is the main connection to MySQL. It keeps a **pool** of open connections and reuses them, because opening a new connection for every request is slow.

`pool_pre_ping=True` makes it check that a connection still works before using it. MySQL closes connections that sit idle too long (8 hours by default). Without this setting, your API could fail with "MySQL server has gone away" after a quiet period.

### 4. `SessionLocal`

```python
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
```

This is a **factory**: every call to `SessionLocal()` gives you a new **session**. A session is your workspace for one job, such as one API request. You add, query, update and delete through it.

| Setting              | What it does                                                                                                                                              |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `bind=engine`      | Sessions get their connections from your engine.                                                                                                          |
| `autocommit=False` | Nothing is saved permanently until you call `db.commit()`. If something goes wrong, `db.rollback()` leaves the database unchanged.                    |
| `autoflush=False`  | SQLAlchemy won't send pending changes to MySQL in the background before each query. Changes go when you commit, which is easier to follow while learning. |

### 5. `Base`

```python
Base = declarative_base()
```

`Base` is the parent class for your table models. Every class that inherits from `Base` is registered as a table:

```python
from dao.database import Base

class StudentData(Base):
    __tablename__ = "student"
    ...
```

`Base.metadata.create_all(bind=engine)` then creates all of those tables in MySQL in one step.

### 6. `get_db()`

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

This gives each request its own session and **always closes it afterwards**, even if the request fails. FastAPI uses it as a **dependency**:

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from dao.database import get_db

@router.post("")
def save_student(student: Student, db: Session = Depends(get_db)):
    ...  # use db here
```

When a request arrives, FastAPI runs `get_db()` up to `yield` and passes `db` into your route. When the route finishes, it runs the `finally` part, which closes the session and returns the connection to the pool.
