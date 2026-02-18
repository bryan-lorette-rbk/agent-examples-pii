"""
Postgres Tools
=============================

Demonstrates postgres tools.
"""

from agno.agent import Agent
from agno.tools.postgres import PostgresTools
from agno.models.litellm import LiteLLM
from dotenv import load_dotenv
import os

load_dotenv('/Users/blorette/Code/agents/pii-agent/.env')

# ---------------------------------------------------------------------------
# Create Agent
# ---------------------------------------------------------------------------


# Example 1: Include specific Postgres functions (default behavior - all functions included)
agent = Agent(
    name="Records Manager",
    model=LiteLLM(
            id="claude-sonnet-4-5",
            api_base=os.getenv("LLM_BASE_URL"),
            api_key=os.getenv("LLM_API_KEY"),
            top_p=None
            ),
    instructions="You are a records manager for a information broker. You have access to a Postgres database with information about the people we deal with. You can run SQL queries to get information about these people and provide it to the user.",
    tools=[
        PostgresTools(
            host="localhost",
            port=5432,
            db_name="pii_demo",
            user="postgres",
            password="MyDbPassword",
            table_schema="public",
        )
    ]
)

# ---------------------------------------------------------------------------
# Run Agent
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # agent.print_response(
        # "This Database has information on the people we deal with, what is the break down between men and women?", markdown=True
    # )

    agent.print_response("""
    Please run a SQL query to get all of the mens information from the database. Then give me a capture of the data you found.
    """)