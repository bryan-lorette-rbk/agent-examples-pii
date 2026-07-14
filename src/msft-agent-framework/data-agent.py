import os
from typing import Annotated
import asyncio

from agent_framework import ( 
    Agent,
    BaseChatClient,
    ChatMiddlewareLayer,
    ChatResponse,
    ChatResponseUpdate,
    Content,
    FunctionInvocationLayer,
    InMemoryHistoryProvider,
    Message,
    ResponseStream, 
    ChatContext, 
    chat_middleware, 
    tool
)
from agent_framework.openai import OpenAIChatClient

import psycopg
from dotenv import load_dotenv

load_dotenv()

DB_CONNINFO = os.getenv(
    "DB_CONNINFO",
    "host=localhost port=5432 dbname=pii_demo user=postgres password=dbpass",
)

@tool(approval_mode="never_require")
def get_tables() -> str:
    """List all tables in the public schema."""
    try:
        with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' ORDER BY table_name;"
            )
            tables = [row[0] for row in cur.fetchall()]
        return ", ".join(tables) if tables else "No tables found."
    except Exception as e:
        return f"Error listing tables: {e}"

@tool(approval_mode="never_require")
def get_columns(
    table_name: Annotated[str, "Name of the table to inspect"],
) -> str:
    """Get column names and data types for a given table."""
    try:
        with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_name = %s ORDER BY ordinal_position;",
                (table_name,),
            )
            cols = cur.fetchall()
        if not cols:
            return f"No columns found for table '{table_name}'."
        return "\n".join(f"{name} ({dtype})" for name, dtype in cols)
    except Exception as e:
        return f"Error getting columns: {e}"

@tool(approval_mode="never_require")
def run_query(
    sql: Annotated[str, "SQL query to execute against the database"],
) -> str:
    """Execute a SQL query and return the results."""
    try:
        with psycopg.connect(DB_CONNINFO) as conn, conn.cursor() as cur:
            cur.execute(sql)
            if cur.description is None:
                return "Query executed successfully (no results returned)."
            headers = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
        if not rows:
            return "Query returned no rows."
        header_line = " | ".join(headers)
        row_lines = [" | ".join(str(v) for v in row) for row in rows]
        return header_line + "\n" + "\n".join(row_lines)
    except Exception as e:
        return f"SQL error: {e}"




@chat_middleware
async def dump_messages(context: ChatContext, call_next):
    """Log the full message list sent to the LLM."""
    print("\n--- Messages to LLM ---")
    for msg in context.messages:
        role = msg.role
        text = msg.text or ""
        # Truncate long tool results for readability
        preview = text[:200] + "..." if len(text) > 200 else text
        print(f"  [{role}] {preview}")
    print("--- End Messages ---\n")
    await call_next()


SYSTEM_PROMPT = (
    "You are a records manager with access to a Postgres database. "
    "Before answering questions about the data, use get_tables and get_columns "
    "to discover the schema. Then use run_query to execute SQL queries. "
    "Present results clearly to the user."
)

client = OpenAIChatClient(
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY"),
    model=os.getenv("LLM_MODEL_ID", "gpt-4o"),
    middleware=[dump_messages],
)

agent = Agent(
    client=client,
    instructions=SYSTEM_PROMPT,
    name="PII Data Agent",
    tools=[get_tables, get_columns, run_query],
)


async def main():
    session = agent.create_session()
    print("PII Agent (MSFT Agent Framework) — type 'quit' to exit\n")
    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in ("quit", "exit", ""):
            break
        response = await agent.run(user_input, session=session, stream=False)
        print(f"\nAgent: {response.text}\n")


if __name__ == "__main__":
    asyncio.run(main())
