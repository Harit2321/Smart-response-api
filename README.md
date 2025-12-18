# langchain_FastAPI

FastAPI-based chatbot with database memory and web search capabilities using LangChain and HuggingFace models.

## Files

### `model_With_FastAPI.py`
Main FastAPI application with intelligent tool routing.
- `/chat` endpoint for conversational AI
- Automatic decision-making: web search vs direct answer
- Conversation history management
- Uses Llama-3.2-3B-Instruct model

### `database.py`
PostgreSQL database configuration.
- SQLAlchemy engine setup
- Session management

### `db_models.py`
Pydantic models for API requests/responses.
- `Prompt`: Input model with user_id, prompt, history_size
- `Response`: Output model with response text

### `db_pg_models.py`
SQLAlchemy ORM models and database operations.
- `Conversation` table for storing chat history
- Functions: `create_tables()`, `save_turn()`, `fetch_recent_turns()`

### `searchapi_utils.py`
Web search integration using SearchAPI.io.
- `searchapi_search_simple()`: Performs web searches
- Returns formatted results with title, link, and snippet

## Requirements

```
fastapi
uvicorn
langchain-huggingface
sqlalchemy
psycopg2-binary
pydantic
python-dotenv
requests
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure PostgreSQL database URL in `database.py`

3. Set environment variables in `.env`:
   - `SEARCHAPI_API_KEY`: Your SearchAPI.io API key
   - `HUGGINGFACEHUB_API_TOKEN`: Your HuggingFace API token

4. Run the application:
```bash
uvicorn model_With_FastAPI:app --reload
```

## Features

- Persistent conversation history per user
- Intelligent tool routing (LLM decides when to search)
- Web search integration for real-time information
- PostgreSQL storage for chat history
