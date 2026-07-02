"""Day-1 milestone, runnable headless: seed a rumor, turn the mill a few nights,
and prove it mutated and spread. Forces MOCK backends so it needs no keys.

    python selfcheck.py

If a rumor visibly mutates here, the game works.
"""
import asyncio
import os
import sys
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
except Exception:
    pass

os.environ["MEMORY_BACKEND"] = "mock"
os.environ["LLM_BACKEND"] = "mock"
os.environ["DB_PATH"] = os.path.join(tempfile.gettempdir(), "rumor_mill_selfcheck.db")
if os.path.exists(os.environ["DB_PATH"]):
    os.remove(os.environ["DB_PATH"])

from app import db, game  # noqa: E402


async def main() -> None:
    state = await game.create_game(seed=42)
    gid = state["id"]
    print(f"# Game {gid} created, day {state['day']}, {len(state['villagers'])} villagers\n")

    seed_text = "The baker found a single gold coin behind the bakery last night."
    r = await game.chat(gid, "marta", seed_text)
    assert r["seeded_rumor"], "player statement should seed a rumor"
    print(f"You → Marta: {seed_text}")
    print(f"Marta replies: {r['reply']}\n")

    for _ in range(4):
        night = await game.run_night(gid)
        print(night["report"])
    print()

    gossip = db.query(
        "SELECT day,teller,listener,text FROM lineage_events WHERE game_id=? AND teller!='player' ORDER BY day,id",
        (gid,),
    )
    assert len(gossip) >= 1, "no gossip happened over 4 nights"
    print("## Gossip chain (mutation happens on every hop):")
    for e in gossip:
        print(f"  Day {e['day']}  {e['teller']} → {e['listener']}: {e['text']}")
    print()

    rumors = game.rumors(gid)
    assert rumors, "rumor not tracked"
    coin = rumors[0]
    print(f"## Rumor lineage — {coin['label']!r} ({len(coin['hops'])} hops):")
    for h in coin["hops"]:
        print(f"  Day {h['day']}  {h['teller']} → {h['listener']}: {h['text']}")
    # mutation check: at least one gossip retell differs from the original seed
    assert any(g["text"].strip() != seed_text.strip() for g in gossip), "no mutation detected"
    print()

    g = await game.brain(gid, "agnes")
    assert g["nodes"], "brain graph empty"
    print(f"## Agnes's brain graph: {len(g['nodes'])} nodes, {len(g['edges'])} edges")

    answers = await game.ask_village(gid, "What do you know about the baker?")
    assert len(answers) == 6, "ask-village should return six answers"
    print("\n## Village beliefs — 'What do you know about the baker?'")
    for a in answers:
        print(f"  {a['emoji']} {a['name']}: {a['answer']}")

    print("\n✅ selfcheck passed — the mill turns and the rumor mutates.")


if __name__ == "__main__":
    asyncio.run(main())
