# model_with_fastAPI.py
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv
from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
from starlette.concurrency import run_in_threadpool

from db_models import Prompt, Response
from db_pg_models import create_tables, save_turn, fetch_recent_turns
from searchapi_utils import searchapi_search_simple

import json

load_dotenv()
app = FastAPI(title="Chatbot with DB Memory + SearchAPI Tool")

# Make sure DB tables exist
create_tables()

# Load your LLM once (change repo_id if you want another model)
llm = HuggingFaceEndpoint(
    repo_id="meta-llama/Llama-3.2-3B-Instruct",  # or Qwen/Qwen2.5-7B-Instruct
    task="text-generation"
)
model = ChatHuggingFace(llm=llm)


def build_context(turns):
    """Create a simple text history from DB rows."""
    return "\n".join(f"{t.role}: {t.content}" for t in turns)


# Prompt used to let the LLM decide: use search tool or answer directly
TOOL_ROUTER_PROMPT = """
You are a helpful assistant that can decide whether to use a web search tool.

You have ONE tool:
- "search_api": performs a web search on the internet and returns results.

You MUST reply with ONLY ONE JSON object and NOTHING else.

If you need to search the web, output:
{"action": "search", "query": "<short search query>"}

If you can answer directly without searching, output:
{"action": "final", "answer": "<your full answer in plain language>"}

Conversation so far:
{context}

User question:
{question}
"""


async def ask_router_llm(user_text: str, context: str) -> dict:
    """
    Ask the LLM if it wants to call the search tool or answer directly.
    Returns a dict like:
      {"action":"search","query":"..."}  OR  {"action":"final","answer":"..."}
    """
    prompt = TOOL_ROUTER_PROMPT.format(context=context, question=user_text)
    raw = await run_in_threadpool(model.invoke, prompt)
    text = getattr(raw, "content", None) or str(raw)

    # try to extract JSON
    try:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start == -1 or end == 0:
            raise ValueError("no JSON object found")
        json_text = text[start:end]
        data = json.loads(json_text)
        if "action" not in data:
            raise ValueError("missing action key")
        return data
    except Exception:
        # fallback: treat the model's reply as final answer
        return {"action": "final", "answer": text}


@app.post("/chat", response_model=Response)
async def chat(prompt: Prompt):
    # Basic validation
    if not prompt.prompt or not prompt.prompt.strip():
        raise HTTPException(status_code=400, detail="prompt must be non-empty")

    user_text = prompt.prompt.strip()
    user_id = prompt.user_id or 1
    history_size = prompt.history_size or 5

    # 1) Get recent context from DB
    recent_turns = await run_in_threadpool(fetch_recent_turns, user_id, history_size)
    context_text = build_context(recent_turns)

    # 2) Ask LLM: do you want to call SearchAPI or answer directly?
    router_cmd = await ask_router_llm(user_text, context_text)
    action = router_cmd.get("action")

    # If the LLM wants to call the search tool
    if action == "search":
        query = router_cmd.get("query") or user_text

        # 2a) Call SearchAPI in a threadpool (blocking HTTP)
        search_result = await run_in_threadpool(searchapi_search_simple, query, "google", 5)

        if not search_result.get("ok"):
            answer_text = f"Search failed: {search_result.get('error')}"
            # Save to DB
            await run_in_threadpool(save_turn, user_id, "user", user_text)
            await run_in_threadpool(save_turn, user_id, "assistant", answer_text)
            return Response(response=answer_text)

        results = search_result.get("results", [])
        # Build a short string for the LLM with top search results
        if not results:
            search_summary_for_llm = "No results found."
        else:
            lines = []
            for i, r in enumerate(results, start=1):
                title = r.get("title", "(no title)")
                link = r.get("link", "")
                snippet = (r.get("snippet") or "").strip()
                lines.append(f"{i}. {title}\n{snippet}\n{link}")
            search_summary_for_llm = "\n\n".join(lines)

        # 2b) Ask the LLM again to write the final answer using search results
        final_prompt = f"""
You are a helpful assistant.

The user asked:
{user_text}

You ran a web search with query:
{query}

Here are the top results:
{search_summary_for_llm}

Using ONLY the information above, write a clear, helpful answer for the user in plain text.
"""
        final_raw = await run_in_threadpool(model.invoke, final_prompt)
        answer_text = getattr(final_raw, "content", None) or str(final_raw)

        # 2c) Save everything to DB (so you know the tool was used)
        await run_in_threadpool(save_turn, user_id, "user", user_text)

        # Log tool usage as a special role
        tool_log = f"SEARCH TOOL CALLED\nquery: {query}\nresults_shown:\n{search_summary_for_llm}"
        await run_in_threadpool(save_turn, user_id, "tool:search", tool_log)

        await run_in_threadpool(save_turn, user_id, "assistant", answer_text)

        return Response(response=answer_text)

    # If LLM decided no search is needed, or parsing failed
    if action == "final":
        answer_text = router_cmd.get("answer")
        if not answer_text:
            # fallback: normal chat-style generation with context
            if context_text:
                full_prompt = f"{context_text}\nuser: {user_text}\nassistant:"
            else:
                full_prompt = f"user: {user_text}\nassistant:"

            raw = await run_in_threadpool(model.invoke, full_prompt)
            answer_text = getattr(raw, "content", None) or str(raw)

        # Save to DB
        await run_in_threadpool(save_turn, user_id, "user", user_text)
        await run_in_threadpool(save_turn, user_id, "assistant", answer_text)

        return Response(response=answer_text)

    # Unexpected action: fallback to very simple behavior
    # Treat router output as final answer
    fallback_answer = str(router_cmd)
    await run_in_threadpool(save_turn, user_id, "user", user_text)
    await run_in_threadpool(save_turn, user_id, "assistant", fallback_answer)
    return Response(response=fallback_answer)
