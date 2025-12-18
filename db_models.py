# db_models.py
from pydantic import BaseModel
from typing import Optional

class Prompt(BaseModel):
    user_id: Optional[int] = 1         # default 1 for quick testing
    prompt: str
    history_size: Optional[int] = 5    # how many recent turns to include

class Response(BaseModel):
    response: str
