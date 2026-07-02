"""Per-villager memory. Two interchangeable backends, chosen by config:

  - MockMemory  : keyless, deterministic, backed by the sqlite `memory_items`
                  table. Lets the whole game be played and demoed with zero
                  credits. Recall = keyword+recency+entrenchment scoring; the
                  "graph" is derived from memory text so the brain view works.
  - CogneeMemory: the real thing — each villager is an isolated Cognee dataset.

Both expose the same async surface, keyed by (game_id, villager_id). The game
layer tracks returned data_ids in `data_ledger` so Moonshine Night can forget a
single day's memories regardless of backend.
"""
from __future__ import annotations

import asyncio
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Protocol

from . import config, db, villagers

# ---------------------------------------------------------------------------
# text helpers (shared)
# ---------------------------------------------------------------------------
_STOP = {
    "the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "at", "for",
    "with", "is", "was", "are", "were", "be", "been", "it", "its", "that",
    "this", "they", "them", "he", "she", "her", "his", "i", "me", "my", "you",
    "your", "we", "our", "as", "so", "no", "not", "do", "did", "has", "had",
    "have", "about", "told", "said", "from", "who", "what", "when", "know",
}
_NAMES = {v.name.lower(): v.name for v in villagers.VILLAGERS}
# a few salient nouns worth surfacing as graph entities even when lowercase
_KEYWORDS = {
    "mayor", "gold", "coin", "coins", "pouch", "chapel", "inn", "bakery",
    "forge", "dock", "bread", "iron", "secret", "money", "treasure", "bell",
    "moonshine", "well", "pond", "boot", "ghost", "fire", "curse",
}


def _tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z']+", text.lower()) if len(w) > 2 and w not in _STOP]


def _entities(text: str) -> list[str]:
    """Naive entity extraction for the mock knowledge graph: proper nouns,
    known villager names, and salient keywords."""
    ents: dict[str, None] = {}
    for m in re.findall(r"\b[A-Z][a-z]{2,}\b", text):
        ents[m] = None
    for w in re.findall(r"[a-zA-Z]+", text.lower()):
        if w in _NAMES:
            ents[_NAMES[w]] = None
        elif w in _KEYWORDS:
            ents[w] = None
    return list(ents)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _build_graph(villager_id: str, items: list[dict]) -> dict:
    """Derive a {nodes, edges} knowledge graph from a villager's memory items.
    Shared by the mock backend and by the cognee fallback path."""
    v = villagers.get(villager_id)
    nodes: list[dict] = [{"id": f"self:{villager_id}", "label": v.name, "type": "self", "weight": 3.0}]
    edges: list[dict] = []
    ent_seen: dict[str, float] = {}
    for i, it in enumerate(items):
        text = (it.get("text") or "").strip()
        if not text:
            continue
        raw_id = str(it.get("id") or i)
        mid = f"mem:{raw_id[:8]}"
        w = float(it.get("weight") or 1.0)
        nodes.append({
            "id": mid, "label": text[:60] + ("…" if len(text) > 60 else ""),
            "type": "memory", "day": it.get("day", 0), "source": it.get("source", "?"),
            "weight": w, "full": text,
        })
        edges.append({"source": f"self:{villager_id}", "target": mid, "type": "remembers"})
        for ent in _entities(text):
            eid = f"ent:{ent.lower()}"
            ent_seen[eid] = ent_seen.get(eid, 0) + w
            edges.append({"source": mid, "target": eid, "type": "about"})
    for eid, w in ent_seen.items():
        nodes.append({"id": eid, "label": eid.split(":", 1)[1], "type": "entity", "weight": 1 + w * 0.3})
    return {"nodes": nodes, "edges": edges}


# ---------------------------------------------------------------------------
# interface
# ---------------------------------------------------------------------------
class MemoryStore(Protocol):
    async def remember(self, game_id: str, villager: str, text: str, *, day: int, source: str) -> str: ...
    async def recall_items(self, game_id: str, villager: str, query: str, *, top_k: int = 5, mode: str = "relevance", asof_day: int | None = None) -> list[dict]: ...
    async def improve(self, game_id: str, villager: str) -> None: ...
    async def forget(self, game_id: str, villager: str, *, data_ids: list[str]) -> int: ...
    async def graph(self, game_id: str, villager: str) -> dict: ...
    async def wipe(self, game_id: str, villager: str) -> None: ...


# ---------------------------------------------------------------------------
# mock backend
# ---------------------------------------------------------------------------
class MockMemory:
    backend = "mock"

    async def remember(self, game_id, villager, text, *, day, source) -> str:
        data_id = uuid.uuid4().hex
        db.execute(
            "INSERT INTO memory_items(id,game_id,villager,text,day,source,weight,created_at)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (data_id, game_id, villager, text.strip(), day, source, 1.0, _now()),
        )
        return data_id

    async def recall_items(self, game_id, villager, query, *, top_k=5, mode="relevance", asof_day=None) -> list[dict]:
        if asof_day is None:
            rows = db.rows_to_dicts(db.query(
                "SELECT * FROM memory_items WHERE game_id=? AND villager=?",
                (game_id, villager),
            ))
        else:
            rows = db.rows_to_dicts(db.query(
                "SELECT * FROM memory_items WHERE game_id=? AND villager=? AND day<=?",
                (game_id, villager, asof_day),
            ))
        if mode == "juicy":
            # Villagers gossip NEWS, never their own identity lore. Excluding lore
            # here keeps the mill clean: only player-seeded rumors (and their
            # mutated retellings, source=<villager>) ever spread. No rumor yet →
            # nothing juicy → a quiet night.
            rows = [r for r in rows if r["source"] != "lore"]
        if not rows:
            return []
        qwords = set(_tokenize(query))
        max_day = max((r["day"] for r in rows), default=1) or 1

        def score(r: dict) -> float:
            words = set(_tokenize(r["text"]))
            kw = len(qwords & words)
            recency = r["day"] / max_day
            if mode == "juicy":
                # prefer recent, entrenched, meaty rumors
                return r["weight"] * 2 + recency * 3 + min(len(r["text"]), 200) / 80 + kw * 0.3
            # relevance: keyword match dominates, memory strength breaks ties
            return kw * 3 + r["weight"] * 0.6 + recency * 0.4

        rows.sort(key=score, reverse=True)
        return rows[:top_k]

    async def improve(self, game_id, villager) -> None:
        """Consolidation → belief entrenchment: memories sharing a gist get their
        weight bumped to how many times that gist appears (frequency weighting)."""
        rows = db.rows_to_dicts(db.query(
            "SELECT * FROM memory_items WHERE game_id=? AND villager=?",
            (game_id, villager),
        ))
        gists: dict[str, list[str]] = {}
        for r in rows:
            gist = " ".join(sorted(_tokenize(r["text"]))[:8])
            gists.setdefault(gist, []).append(r["id"])
        for ids in gists.values():
            if len(ids) > 1:
                w = float(len(ids))
                for _id in ids:
                    db.execute("UPDATE memory_items SET weight=? WHERE id=?", (w, _id))

    async def forget(self, game_id, villager, *, data_ids) -> int:
        n = 0
        for did in data_ids:
            c = db.execute("DELETE FROM memory_items WHERE id=? AND game_id=?", (did, game_id))
            n += c.rowcount
        return n

    async def graph(self, game_id, villager) -> dict:
        rows = db.rows_to_dicts(db.query(
            "SELECT * FROM memory_items WHERE game_id=? AND villager=? ORDER BY day,created_at",
            (game_id, villager),
        ))
        return _build_graph(villager, rows)

    async def wipe(self, game_id, villager) -> None:
        db.execute("DELETE FROM memory_items WHERE game_id=? AND villager=?", (game_id, villager))


# ---------------------------------------------------------------------------
# cognee backend  (real Cognee Cloud — filled in per verified SDK surface)
# ---------------------------------------------------------------------------
class CogneeMemory:
    """Each villager is an isolated Cognee dataset. Wired to the verified cognee
    >=1.2.2 V2 API (serve / remember / recall / improve / forget). Retrieval uses
    SearchType.CHUNKS to pull the villager's own memory text, which our persona
    engine then voices — cognee is memory, the acting stays ours.

    Uncertain-on-Cloud paths (per-data-id forget, CYPHER graph, TEMPORAL) degrade
    gracefully; the Day-1 smoke_test.py confirms which are live.
    """
    backend = "cognee"

    def __init__(self) -> None:
        self._served = False
        self._lock = asyncio.Lock()

    async def _ensure(self):
        import cognee  # lazy: only imported when this backend is active
        if not self._served:
            async with self._lock:
                if not self._served:
                    await cognee.serve(
                        url=config.COGNEE_SERVICE_URL or None,
                        api_key=config.COGNEE_API_KEY or None,
                    )
                    self._served = True
        return cognee

    @staticmethod
    def _data_id(res: Any) -> str:
        for attr in ("entry_id",):
            v = getattr(res, attr, None)
            if v:
                return str(v)
        items = getattr(res, "items", None)
        if items:
            first = items[0]
            for a in ("id", "data_id"):
                v = (first.get(a) if isinstance(first, dict) else getattr(first, a, None))
                if v:
                    return str(v)
        v = getattr(res, "content_hash", None)
        return str(v) if v else uuid.uuid4().hex

    @staticmethod
    def _as_text(r: Any) -> str:
        if isinstance(r, str):
            return r.strip()
        if isinstance(r, dict):
            for k in ("text", "content", "chunk", "answer", "payload"):
                if r.get(k):
                    return str(r[k]).strip()
            return ""
        for a in ("text", "content", "answer", "payload"):
            v = getattr(r, a, None)
            if v:
                return str(v).strip()
        return str(r).strip()

    async def remember(self, game_id, villager, text, *, day, source) -> str:
        cognee = await self._ensure()
        brain = villagers.brain(game_id, villager)
        res = await cognee.remember(
            text, dataset_name=brain,
            temporal_cognify=True, node_set=[f"day:{day}", f"from:{source}"],
        )
        return self._data_id(res)

    async def recall_items(self, game_id, villager, query, *, top_k=5, mode="relevance", asof_day=None) -> list[dict]:
        cognee = await self._ensure()
        from cognee import SearchType
        brain = villagers.brain(game_id, villager)
        qtype = SearchType.TEMPORAL if asof_day is not None else SearchType.CHUNKS
        try:
            results = await cognee.search(query_text=query, query_type=qtype, datasets=[brain], top_k=top_k)
        except Exception:
            results = await cognee.search(query_text=query, query_type=SearchType.CHUNKS, datasets=[brain], top_k=top_k)
        out = []
        for r in results or []:
            t = self._as_text(r)
            if t:
                out.append({"text": t, "day": asof_day or 0, "source": "cognee", "weight": 1.0})
        return out

    async def improve(self, game_id, villager) -> None:
        cognee = await self._ensure()
        try:
            await cognee.improve(villagers.brain(game_id, villager))
        except Exception as e:  # best-effort consolidation; smoke test confirms Cloud support
            print(f"[cognee] improve skipped for {villager}: {e}")

    async def forget(self, game_id, villager, *, data_ids) -> int:
        cognee = await self._ensure()
        brain = villagers.brain(game_id, villager)
        n = 0
        for did in data_ids:
            try:
                await cognee.forget(data_id=uuid.UUID(did), dataset=brain)
                n += 1
            except Exception as e:
                print(f"[cognee] forget failed for {did}: {e}")
        return n

    async def graph(self, game_id, villager) -> dict:
        # ponytail: derive the brain graph from the dataset's own chunks — always
        # renders and stays per-villager isolated. Upgrade to SearchType.CYPHER for
        # the true stored graph once the smoke test confirms Cloud supports it.
        items = await self.recall_items(game_id, villager, "everything you remember", top_k=60)
        return _build_graph(villager, items)

    async def wipe(self, game_id, villager) -> None:
        cognee = await self._ensure()
        try:
            await cognee.forget(dataset=villagers.brain(game_id, villager))
        except Exception as e:
            print(f"[cognee] wipe failed for {villager}: {e}")


_store: MemoryStore | None = None


def get_store() -> MemoryStore:
    global _store
    if _store is None:
        _store = CogneeMemory() if config.MEMORY_BACKEND == "cognee" else MockMemory()
    return _store
