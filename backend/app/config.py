"""Runtime config. Backends auto-select from which keys are present, so the game
runs fully in mock mode with zero keys and upgrades to Cognee Cloud + a real LLM
the moment you drop keys into the environment."""
from __future__ import annotations

import os
from pathlib import Path

# Load .env if python-dotenv is available (dev convenience). No hard dependency.
try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except Exception:
    pass


# --- Cognee ---------------------------------------------------------------
COGNEE_API_KEY = os.getenv("COGNEE_API_KEY", "").strip()
COGNEE_SERVICE_URL = os.getenv("COGNEE_SERVICE_URL", "").strip()
# cognee even in local mode needs an LLM key for extraction/embeddings.
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()  # for cognee's own pipeline

# "cognee" -> real Cognee Cloud/SDK ; "mock" -> in-DB fake store, no credits.
MEMORY_BACKEND = os.getenv(
    "MEMORY_BACKEND",
    "cognee" if COGNEE_API_KEY else "mock",
).strip().lower()

# --- Persona LLM (separate from cognee) -----------------------------------
PERSONA_LLM_KEY = os.getenv("PERSONA_LLM_KEY", "").strip() or os.getenv(
    "ANTHROPIC_API_KEY", ""
).strip()
PERSONA_MODEL = os.getenv("PERSONA_MODEL", "claude-haiku-4-5-20251001").strip()

# "anthropic" -> real Claude ; "mock" -> deterministic rule-based mutation.
LLM_BACKEND = os.getenv(
    "LLM_BACKEND",
    "anthropic" if PERSONA_LLM_KEY else "mock",
).strip().lower()

# --- Game state DB --------------------------------------------------------
DB_PATH = os.getenv(
    "DB_PATH",
    str(Path(__file__).resolve().parent.parent / "rumor_mill.db"),
)

# --- Night simulation knobs (tunable) -------------------------------------
GOSSIP_PAIRS_PER_NIGHT = int(os.getenv("GOSSIP_PAIRS_PER_NIGHT", "5"))

# CORS origins for the frontend
CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000",
).split(",")


def summary() -> dict:
    return {
        "memory_backend": MEMORY_BACKEND,
        "llm_backend": LLM_BACKEND,
        "persona_model": PERSONA_MODEL if LLM_BACKEND != "mock" else None,
        "cognee_configured": bool(COGNEE_API_KEY),
        "persona_llm_configured": bool(PERSONA_LLM_KEY),
    }
