# db_pg_models.py
from sqlalchemy import Column, Integer, Text, DateTime
from sqlalchemy.orm import declarative_base
from datetime import datetime
from database import engine, SessionLocal

Base = declarative_base()

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True   # explicit auto-increment
    )

    user_id = Column(Integer, nullable=False, index=True)   # tie turns to a user
    role = Column(Text, nullable=False)                     # 'user' or 'assistant'
    content = Column(Text, nullable=False)                  # message text
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

def create_tables():
    """Safe to call on every startup."""
    Base.metadata.create_all(bind=engine)

def save_turn(user_id: int, role: str, content: str):
    """Save a single turn (user or assistant) and return the ORM object."""
    db = SessionLocal()
    try:
        turn = Conversation(user_id=user_id, role=role, content=content)
        db.add(turn)
        db.commit()
        db.refresh(turn)
        return turn
    finally:
        db.close()

def fetch_recent_turns(user_id: int, limit: int = 5):
    """Fetch recent turns for a user (returns oldest->newest)."""
    db = SessionLocal()
    try:
        rows = (
            db.query(Conversation)
              .filter(Conversation.user_id == user_id)
              .order_by(Conversation.created_at.desc())
              .limit(limit)
              .all()
        )
        # rows are newest->oldest; reverse to oldest->newest
        return list(reversed(rows))
    finally:
        db.close()
