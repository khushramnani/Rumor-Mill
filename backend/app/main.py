"""FastAPI game orchestrator. Endpoints mirror PLAN §5."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import config, game

app = FastAPI(title="Rumor Mill", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateBody(BaseModel):
    seed: int | None = None


class ChatBody(BaseModel):
    message: str


class AskBody(BaseModel):
    question: str


@app.get("/health")
async def health():
    return {"ok": True, **config.summary()}


@app.get("/games")
async def list_games():
    return game.list_games()


@app.post("/games")
async def create_game(body: CreateBody | None = None):
    seed = body.seed if body else None
    return await game.create_game(seed=seed)


@app.get("/games/{game_id}")
async def get_game(game_id: str):
    try:
        return await game.get_state(game_id)
    except KeyError:
        raise HTTPException(404, "game not found")


@app.post("/games/{game_id}/chat/{villager}")
async def chat(game_id: str, villager: str, body: ChatBody):
    try:
        if not body.message.strip():
            raise HTTPException(400, "empty message")
        return await game.chat(game_id, villager, body.message.strip())
    except KeyError:
        raise HTTPException(404, "game or villager not found")


@app.get("/games/{game_id}/chat/{villager}")
async def get_chat(game_id: str, villager: str):
    return game.get_chat(game_id, villager)


@app.post("/games/{game_id}/end-day")
async def end_day(game_id: str):
    try:
        return await game.run_night(game_id)
    except KeyError:
        raise HTTPException(404, "game not found")


@app.post("/games/{game_id}/moonshine/{villager}")
async def moonshine(game_id: str, villager: str):
    try:
        return await game.moonshine(game_id, villager)
    except KeyError:
        raise HTTPException(404, "game or villager not found")


@app.get("/games/{game_id}/brain/{villager}")
async def brain(game_id: str, villager: str):
    try:
        return await game.brain(game_id, villager)
    except KeyError:
        raise HTTPException(404, "villager not found")


@app.get("/games/{game_id}/rumors")
async def rumors(game_id: str):
    return game.rumors(game_id)


@app.post("/games/{game_id}/ask-village")
async def ask_village(game_id: str, body: AskBody):
    if not body.question.strip():
        raise HTTPException(400, "empty question")
    return await game.ask_village(game_id, body.question.strip())


@app.get("/games/{game_id}/time-query")
async def time_query(game_id: str, villager: str, question: str, asof_day: int):
    try:
        return await game.time_query(game_id, villager, question, asof_day)
    except KeyError:
        raise HTTPException(404, "villager not found")


@app.post("/games/{game_id}/reset")
async def reset(game_id: str):
    return await game.reset_game(game_id)
