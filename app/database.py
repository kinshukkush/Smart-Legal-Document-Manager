"""
database.py
-----------
Handles MongoDB connection using Motor (async driver).
Configuration is loaded from environment variables.

LOCAL DEV  : create a .env file (see .env.example) — it is git-ignored.
RENDER     : set MONGO_URI and DATABASE_NAME in the Render dashboard.

IMPORTANT  : Never hard-code credentials here. All secrets live in .env only.
"""

import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

# MONGO_URI must be provided via .env (local) or Render env vars (production).
# The app will raise a clear error at startup if this is missing.
MONGO_URI: str = os.getenv("MONGO_URI", "")
DATABASE_NAME: str = os.getenv("DATABASE_NAME", "smart_legal_db")

if not MONGO_URI:
    raise RuntimeError(
        "MONGO_URI environment variable is not set. "
        "Create a .env file (see .env.example) for local development, "
        "or set the variable in the Render dashboard for production."
    )

# Single shared client — Motor handles the connection pool automatically.
# serverSelectionTimeoutMS is set to 10 s to fail fast on misconfiguration.
client: AsyncIOMotorClient = AsyncIOMotorClient(
    MONGO_URI,
    serverSelectionTimeoutMS=10_000,
    tls=True,
    tlsAllowInvalidCertificates=False,
)
db = client[DATABASE_NAME]

# --- Collections ---
documents_collection = db["documents"]
versions_collection = db["versions"]
notifications_collection = db["notifications"]


async def ping_database() -> bool:
    """Ping MongoDB Atlas to verify connection on startup."""
    try:
        await client.admin.command("ping")
        return True
    except Exception as exc:
        print(f"[ERROR] Could not connect to MongoDB Atlas: {exc}")
        return False
