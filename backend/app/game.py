"""Game orchestration: create/seed games, chat, run the night, moonshine,
observatory queries. This is the ground truth for rumor lineage — we orchestrate
every gossip hop, so we write the lineage ourselves."""
from __future__ import annotations

import random
import uuid
from datetime import datetime, timezone

from . import db, memory, persona, villagers
from .config import GOSSIP_PAIRS_PER_NIGHT
from .memory import _entities, _tokenize
from .villagers import AFFINITY, VILLAGERS

JUICY_PROMPT = "the most interesting, juicy, or scandalous recent news or secret you have heard"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _store():
    return memory.get_store()


def _engine():
    return persona.get_engine()


# ---------------------------------------------------------------------------
# game lifecycle
# ---------------------------------------------------------------------------
async def create_game(seed: int | None = None) -> dict:
    game_id = uuid.uuid4().hex[:16]
    seed = seed if seed is not None else random.randint(1, 10_000_000)
    db.execute(
        "INSERT INTO games(id,day,seed,status,created_at) VALUES(?,?,?,?,?)",
        (game_id, 1, seed, "active", _now()),
    )
    store = _store()
    for v in VILLAGERS:
        for line in v.seed_lore:
            await store.remember(game_id, v.id, line, day=0, source="lore")
    db.execute(
        "INSERT INTO events_log(game_id,day,kind,text,created_at) VALUES(?,?,?,?,?)",
        (game_id, 1, "seed", "The village wakes. Six villagers, six memories, and not a rumor yet.", _now()),
    )
    return await get_state(game_id)


async def get_state(game_id: str) -> dict:
    g = db.row_to_dict(db.query_one("SELECT * FROM games WHERE id=?", (game_id,)))
    if not g:
        raise KeyError("game not found")
    events = db.rows_to_dicts(db.query(
        "SELECT day,kind,text,created_at FROM events_log WHERE game_id=? ORDER BY id", (game_id,)
    ))
    return {
        "id": g["id"],
        "day": g["day"],
        "status": g["status"],
        "villagers": [
            {
                "id": v.id, "name": v.name, "role": v.role, "emoji": v.emoji,
                "portrait": v.portrait, "color": v.color, "map_x": v.map_x, "map_y": v.map_y,
            }
            for v in VILLAGERS
        ],
        "events": events,
    }


def list_games() -> list[dict]:
    return db.rows_to_dicts(db.query(
        "SELECT id,day,status,created_at FROM games ORDER BY created_at DESC", ()
    ))


def _game_day(game_id: str) -> int:
    g = db.query_one("SELECT day FROM games WHERE id=?", (game_id,))
    if not g:
        raise KeyError("game not found")
    return g["day"]


# ---------------------------------------------------------------------------
# chat
# ---------------------------------------------------------------------------
def _looks_like_news(message: str) -> bool:
    """A declarative statement the player is planting as a rumor, vs a question."""
    m = message.strip()
    return len(m) >= 12 and not m.endswith("?")


async def chat(game_id: str, villager_id: str, message: str) -> dict:
    v = villagers.get(villager_id)
    day = _game_day(game_id)
    store = _store()

    db.execute(
        "INSERT INTO chat_messages(game_id,villager,role,content,day,created_at) VALUES(?,?,?,?,?,?)",
        (game_id, villager_id, "player", message, day, _now()),
    )

    # everything the player says becomes this villager's memory
    data_id = await store.remember(game_id, villager_id, f"You told me: {message}", day=day, source="player")
    db.execute(
        "INSERT INTO data_ledger(game_id,villager,day,data_id) VALUES(?,?,?,?)",
        (game_id, villager_id, day, data_id),
    )

    seeded = None
    if _looks_like_news(message):
        seeded = _seed_rumor(game_id, day, villager_id, message)

    context = await store.recall_items(game_id, villager_id, message, top_k=5, mode="relevance")
    reply = await _engine().reply(villager_id, message, context)

    db.execute(
        "INSERT INTO chat_messages(game_id,villager,role,content,day,created_at) VALUES(?,?,?,?,?,?)",
        (game_id, villager_id, "villager", reply, day, _now()),
    )
    return {"reply": reply, "villager": villager_id, "day": day, "seeded_rumor": seeded}


def get_chat(game_id: str, villager_id: str) -> list[dict]:
    return db.rows_to_dicts(db.query(
        "SELECT role,content,day,created_at FROM chat_messages WHERE game_id=? AND villager=? ORDER BY id",
        (game_id, villager_id),
    ))


def _seed_rumor(game_id: str, day: int, villager_id: str, text: str) -> dict:
    rid = "r_" + uuid.uuid4().hex[:8]
    words = text.strip().split()
    label = " ".join(words[:6]) + ("…" if len(words) > 6 else "")
    db.execute(
        "INSERT INTO rumors(id,game_id,label,seed_text,origin,target,day_seeded,created_at)"
        " VALUES(?,?,?,?,?,?,?,?)",
        (rid, game_id, label, text.strip(), "player", villager_id, day, _now()),
    )
    db.execute(
        "INSERT INTO lineage_events(game_id,day,teller,listener,text,rumor_id,created_at)"
        " VALUES(?,?,?,?,?,?,?)",
        (game_id, day, "player", villager_id, text.strip(), rid, _now()),
    )
    return {"id": rid, "label": label}


# ---------------------------------------------------------------------------
# night simulation — the mill turns
# ---------------------------------------------------------------------------
def pick_gossip_pairs(seed: int, k: int) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    pool = list(AFFINITY.items())  # [((teller, listener), weight), ...]
    chosen: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    while pool and len(chosen) < k:
        weights = [w for (_, w) in pool]
        idx = rng.choices(range(len(pool)), weights=weights, k=1)[0]
        (pair, _w) = pool.pop(idx)
        if pair in seen:
            continue
        seen.add(pair)
        chosen.append(pair)
    return chosen


def _topic(text: str) -> str:
    ents = _entities(text)
    if ents:
        return ", ".join(e.lower() for e in ents[:2])
    toks = _tokenize(text)
    return toks[0] if toks else "something"


def classify_rumor(game_id: str, retold: str) -> str | None:
    rumors = db.rows_to_dicts(db.query(
        "SELECT id,seed_text FROM rumors WHERE game_id=?", (game_id,)
    ))
    if not rumors:
        return None
    rwords = set(_tokenize(retold))
    best, best_score = None, 0
    for r in rumors:
        score = len(rwords & set(_tokenize(r["seed_text"])))
        if score > best_score:
            best, best_score = r["id"], score
    return best if best_score >= 2 else None


async def run_night(game_id: str) -> dict:
    g = db.row_to_dict(db.query_one("SELECT * FROM games WHERE id=?", (game_id,)))
    if not g:
        raise KeyError("game not found")
    day = g["day"]
    store = _store()
    eng = _engine()

    # Weighted-random order over ALL affinity pairs; take the first N that yield
    # actual gossip (teller has news). This front-loads spread — no dead nights
    # while a rumor sits with one villager who never gets picked.
    candidates = pick_gossip_pairs(seed=g["seed"] + day, k=len(AFFINITY))
    events: list[dict] = []
    for teller, listener in candidates:
        if len(events) >= GOSSIP_PAIRS_PER_NIGHT:
            break
        juicy = await store.recall_items(game_id, teller, JUICY_PROMPT, top_k=1, mode="juicy")
        if not juicy:
            continue
        retold = await eng.retell(teller, juicy[0]["text"])
        text = f"{villagers.get(teller).name} told me: {retold}"
        data_id = await store.remember(game_id, listener, text, day=day, source=teller)
        db.execute(
            "INSERT INTO data_ledger(game_id,villager,day,data_id) VALUES(?,?,?,?)",
            (game_id, listener, day, data_id),
        )
        rumor_id = classify_rumor(game_id, retold)
        db.execute(
            "INSERT INTO lineage_events(game_id,day,teller,listener,text,rumor_id,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (game_id, day, teller, listener, retold, rumor_id, _now()),
        )
        events.append({"teller": teller, "listener": listener, "retold": retold,
                       "rumor_id": rumor_id, "topic": _topic(retold)})

    # sleep on it — consolidation / belief entrenchment
    for v in VILLAGERS:
        await store.improve(game_id, v.id)

    new_day = day + 1
    db.execute("UPDATE games SET day=? WHERE id=?", (new_day, game_id))
    report = _morning_report(day, events)
    db.execute(
        "INSERT INTO events_log(game_id,day,kind,text,created_at) VALUES(?,?,?,?,?)",
        (game_id, new_day, "night", report, _now()),
    )
    return {"night_of_day": day, "new_day": new_day, "report": report, "events": events}


def _morning_report(day: int, events: list[dict]) -> str:
    if not events:
        return f"🌙 Night {day}: the village slept soundly. Not a whisper stirred."
    lines = [f"🌙 Night {day} — the mill turned:"]
    for e in events:
        t, l = villagers.get(e["teller"]).name, villagers.get(e["listener"]).name
        lines.append(f"• {t} whispered to {l} about {e['topic']}…")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# moonshine night — forget a villager's current day
# ---------------------------------------------------------------------------
async def moonshine(game_id: str, villager_id: str) -> dict:
    v = villagers.get(villager_id)
    day = _game_day(game_id)
    rows = db.rows_to_dicts(db.query(
        "SELECT data_id FROM data_ledger WHERE game_id=? AND villager=? AND day=?",
        (game_id, villager_id, day),
    ))
    data_ids = [r["data_id"] for r in rows]
    forgotten = await _store().forget(game_id, villager_id, data_ids=data_ids)
    db.execute(
        "DELETE FROM data_ledger WHERE game_id=? AND villager=? AND day=?",
        (game_id, villager_id, day),
    )
    text = (f"🥃 Moonshine Night! {v.name} drank the night away and remembers nothing "
            f"of day {day}. {forgotten} memories gone. Tomorrow they'll ask the others…")
    db.execute(
        "INSERT INTO events_log(game_id,day,kind,text,created_at) VALUES(?,?,?,?,?)",
        (game_id, day, "moonshine", text, _now()),
    )
    return {"villager": villager_id, "day": day, "forgotten": forgotten, "text": text}


# ---------------------------------------------------------------------------
# observatory
# ---------------------------------------------------------------------------
async def brain(game_id: str, villager_id: str) -> dict:
    villagers.get(villager_id)  # validate
    graph = await _store().graph(game_id, villager_id)
    return {"villager": villager_id, **graph}


def rumors(game_id: str) -> list[dict]:
    rs = db.rows_to_dicts(db.query(
        "SELECT * FROM rumors WHERE game_id=? ORDER BY day_seeded", (game_id,)
    ))
    out = []
    for r in rs:
        hops = db.rows_to_dicts(db.query(
            "SELECT day,teller,listener,text FROM lineage_events WHERE game_id=? AND rumor_id=? ORDER BY day,id",
            (game_id, r["id"]),
        ))
        out.append({
            "id": r["id"], "label": r["label"], "seed_text": r["seed_text"],
            "target": r["target"], "day_seeded": r["day_seeded"], "hops": hops,
        })
    return out


async def ask_village(game_id: str, question: str) -> list[dict]:
    store, eng = _store(), _engine()
    answers = []
    for v in VILLAGERS:
        context = await store.recall_items(game_id, v.id, question, top_k=4, mode="relevance")
        ans = await eng.reply(v.id, question, context)
        answers.append({"villager": v.id, "name": v.name, "emoji": v.emoji, "answer": ans})
    return answers


async def time_query(game_id: str, villager_id: str, question: str, asof_day: int) -> dict:
    v = villagers.get(villager_id)
    context = await _store().recall_items(
        game_id, villager_id, question, top_k=5, mode="relevance", asof_day=asof_day
    )
    ans = await _engine().reply(villager_id, question, context)
    return {"villager": villager_id, "name": v.name, "asof_day": asof_day, "answer": ans}


async def reset_game(game_id: str) -> dict:
    for v in VILLAGERS:
        await _store().wipe(game_id, v.id)
    for tbl in ("chat_messages", "lineage_events", "rumors", "data_ledger", "events_log"):
        db.execute(f"DELETE FROM {tbl} WHERE game_id=?", (game_id,))
    db.execute("DELETE FROM games WHERE id=?", (game_id,))
    return {"reset": game_id}
