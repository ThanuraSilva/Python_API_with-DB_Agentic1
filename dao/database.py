from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = (
    "mysql+pymysql://root:thanu@2026@localhost:3306/agentic_1_class"

)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping= True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()

def get_db():
    db = SessionLocal
    try:
        yield db
    finally:
        print("DB Opts Finalized")  
