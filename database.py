# database.py
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = "postgresql://postgres:strix@localhost/Langchain_Model_FastAPI"


# Use a regular (blocking) engine — easiest for beginners
engine = create_engine(DATABASE_URL, echo=False, future=True)

# session factory
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
