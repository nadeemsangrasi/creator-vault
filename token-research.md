I have a backend using Python with an AI agent SDK. Currently, I use Qwen API with a refresh token and access token. The access token expires every 6 hours. I want to integrate automatic token management into my existing backend and agent logic.

Here’s what I need:

1. Token Storage:

   - Tokens (access_token, refresh_token, expiry_date) are stored in a SQLite database or memory.
   - Scheduler refreshes the access token before it expires.

2. Agent Usage:

   - My agents are built using AsyncOpenAI + OpenAIChatCompletionsModel + Agent + Runner.
   - Every time an agent is invoked, it must use the **latest valid access token**.
   - The agent should automatically handle token expiry and refresh if needed.

3. Requirements:

   - Scheduler must refresh the token every 30 minutes or if expiring within 1 hour.
   - The system must be **restart-safe**: after server restart, the scheduler and agent must use the latest token from DB or secret.
   - Tokens should never be exposed to users or committed to public repos.
   - Agents must not fail due to expired tokens.

4. Implementation:
   - Integrate this logic into my existing backend structure.
   - Provide a reusable class or wrapper for creating agents that automatically handles token fetching and refreshing.
   - Demonstrate usage with an example agent invocation (e.g., MathAgent).

Please write complete Python code, including:

- Token refresh scheduler
- DB integration (SQLite)
- Token-aware agent wrapper
- Example agent query

Focus on **production safety, restart-resilience, and automatic token management**.

example snipits below

import sqlite3
import time
import requests
import os
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime

# ---------------- Config ----------------

DB_FILE = "qwen_tokens.db"
CLIENT_ID = "f0304373b74a44d2b584a3fb70ca9e56"
TOKEN_URL = "https://chat.qwen.ai/api/v1/oauth2/token"

CHECK_INTERVAL_MIN = 30 # Scheduler interval
REFRESH_THRESHOLD_MS = 60*60*1000 # Refresh if <= 1 hour left

# ---------------- DB Setup ----------------

def init_db():
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS tokens (
id INTEGER PRIMARY KEY,
access_token TEXT,
refresh_token TEXT,
token_type TEXT,
expires_in INTEGER,
scope TEXT,
resource_url TEXT,
expiry_date INTEGER
)
""")
conn.commit()
conn.close()

def save_token(token_data):
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor() # Clear old tokens
cursor.execute("DELETE FROM tokens") # Insert new token
cursor.execute("""
INSERT INTO tokens (
access_token, refresh_token, token_type, expires_in, scope, resource_url, expiry_date
) VALUES (?, ?, ?, ?, ?, ?, ?)
""", (
token_data["access_token"],
token_data["refresh_token"],
token_data.get("token_type", "Bearer"),
token_data.get("expires_in", 21600),
token_data.get("scope", ""),
token_data.get("resource_url", ""),
token_data["expiry_date"]
))
conn.commit()
conn.close()

def load_token():
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()
cursor.execute("SELECT access_token, refresh_token, token_type, expires_in, scope, resource_url, expiry_date FROM tokens ORDER BY id DESC LIMIT 1")
row = cursor.fetchone()
conn.close()
if row:
return {
"access_token": row[0],
"refresh_token": row[1],
"token_type": row[2],
"expires_in": row[3],
"scope": row[4],
"resource_url": row[5],
"expiry_date": row[6]
}
return None

# ---------------- Helper ----------------

def human_readable(ms):
return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")

def is_expiring_soon(token_data):
now_ms = int(time.time() \* 1000)
return (token_data["expiry_date"] - now_ms) <= REFRESH_THRESHOLD_MS

# ---------------- Refresh Logic ----------------

def refresh_token(refresh_token):
if refresh_token is None:
print(f"[{datetime.now()}] No refresh token provided. Set REFRESH_TOKEN env variable.")
return None

    payload = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": CLIENT_ID,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    try:
        resp = requests.post(TOKEN_URL, data=payload, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"[{datetime.now()}] Token refresh failed: {e}")
        return None

    data = resp.json()
    # Absolute expiry date
    data["expiry_date"] = int(time.time() * 1000) + data.get("expires_in", 21600) * 1000
    save_token(data)
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Token refreshed. Expires at {human_readable(data['expiry_date'])}")
    return data

def ensure_valid_token():
tokens = load_token()
refresh_token_env = os.environ.get("REFRESH_TOKEN")

    if tokens is None:
        print(f"[{datetime.now()}] No token found. Refreshing...")
        refresh_token(refresh_token_env)
    elif is_expiring_soon(tokens):
        print(f"[{datetime.now()}] Token expiring soon. Refreshing...")
        refresh_token(refresh_token_env)
    else:
        print(f"[{datetime.now()}] Token still valid. Expires at {human_readable(tokens['expiry_date'])}")

# ---------------- Scheduler ----------------

def main():
init_db() # Ensure token exists on startup
ensure_valid_token()

    scheduler = BackgroundScheduler()
    scheduler.add_job(ensure_valid_token, trigger="interval", minutes=CHECK_INTERVAL_MIN)
    scheduler.start()
    print("Qwen DB token scheduler started. Ctrl+C to exit.")

    try:
        # Keep main thread alive
        while True:
            time.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")

if **name** == "**main**":
main()

import asyncio
from my_db_module import load_token # Load from DB
from openai_agent_sdk import AsyncOpenAI, OpenAIChatCompletionsModel, Agent, Runner

async def run_math_agent_query(): # 1️⃣ Load latest token
token_data = load_token()
access_token = token_data["access_token"]

    # 2️⃣ Create fresh OpenAI client
    external_client = AsyncOpenAI(
        api_key=access_token,
        base_url="https://portal.qwen.ai/v1"
    )

    # 3️⃣ Create fresh LLM model
    llm_model = OpenAIChatCompletionsModel(
        model="qwen3-coder-plus",
        openai_client=external_client
    )

    # 4️⃣ Create fresh Agent
    math_agent = Agent(
        name="MathAgent",
        instructions="You are a helpful math assistant.",
        model=llm_model
    )

    # 5️⃣ Run the agent
    result = await Runner.run(math_agent, "why learn math for AI Agents?")
    print("\nCALLING AGENT\n")
    print(result.final_output)

# Run

asyncio.run(run_math_agent_query())

class TokenAwareOpenAIClient:
def **init**(self):
self.client = None

    async def get_client(self):
        token_data = load_token()
        if self.client is None or token_data["expiry_date"] - time.time()*1000 <= 60*60*1000:
            self.client = AsyncOpenAI(
                api_key=token_data["access_token"],
                base_url="https://portal.qwen.ai/v1"
            )
        return self.client
