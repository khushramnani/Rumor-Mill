"""Day-1 Cognee Cloud smoke test (PLAN §7). Confirms which operations work on
your tenant so we know what to rely on vs. fall back. Needs cognee installed and
keys set:

    pip install -r requirements.txt -r requirements-full.txt
    # set COGNEE_API_KEY (+ COGNEE_SERVICE_URL, LLM_API_KEY) in .env
    python smoke_test.py

Prints a ✅/❌ table. Runs on a throwaway dataset and cleans up after itself.
"""
import asyncio
import uuid

from app import config

RESULTS: list[tuple[str, bool, str]] = []


def rec(name: str, ok: bool, note: str = "") -> None:
    RESULTS.append((name, ok, note))
    print(f"{'✅' if ok else '❌'} {name}" + (f" — {note}" if note else ""))


async def main() -> None:
    if not config.COGNEE_API_KEY:
        print("COGNEE_API_KEY not set — nothing to test. Fill .env first.")
        return

    import cognee
    from cognee import SearchType

    ds = f"smoke_{uuid.uuid4().hex[:8]}"

    try:
        await cognee.serve(url=config.COGNEE_SERVICE_URL or None, api_key=config.COGNEE_API_KEY)
        rec("serve (cloud connect)", True)
    except Exception as e:
        rec("serve (cloud connect)", False, str(e)[:120])
        return

    data_id = None
    try:
        res = await cognee.remember(
            "The baker found a single gold coin behind the bakery.",
            dataset_name=ds, temporal_cognify=True, node_set=["day:1", "from:player"],
        )
        from app.memory import CogneeMemory
        data_id = CogneeMemory._data_id(res)
        rec("remember (+node_set +temporal)", True, f"data_id={data_id}")
    except Exception as e:
        rec("remember", False, str(e)[:120])

    try:
        out = await cognee.search(query_text="gold coin", query_type=SearchType.CHUNKS, datasets=[ds], top_k=5)
        rec("search CHUNKS (recall)", bool(out), f"{len(out or [])} results")
    except Exception as e:
        rec("search CHUNKS", False, str(e)[:120])

    try:
        out = await cognee.recall("what did the baker find?", scope=ds, top_k=5)
        rec("recall (scope=)", True, f"{len(out or [])} results")
    except Exception as e:
        rec("recall (scope=)", False, str(e)[:120])

    try:
        await cognee.improve(ds)
        rec("improve (consolidation)", True)
    except Exception as e:
        rec("improve", False, str(e)[:120])

    try:
        out = await cognee.search(query_text="MATCH (n)-[r]->(m) RETURN n,r,m LIMIT 25",
                                  query_type=SearchType.CYPHER, datasets=[ds])
        rec("search CYPHER (graph)", True, f"{len(out or [])} rows — real graph view available")
    except Exception as e:
        rec("search CYPHER", False, str(e)[:120] + " (fallback: derive graph from chunks)")

    try:
        out = await cognee.search(query_text="what happened on day 1?",
                                  query_type=SearchType.TEMPORAL, datasets=[ds])
        rec("search TEMPORAL (time query)", True, f"{len(out or [])} results")
    except Exception as e:
        rec("search TEMPORAL", False, str(e)[:120])

    # session cache (fast chat path)
    try:
        sid = f"sess_{uuid.uuid4().hex[:6]}"
        await cognee.remember("Quick note for the session.", dataset_name=ds, session_id=sid)
        await cognee.recall("quick note", session_id=sid)
        rec("sessions (fast chat cache)", True)
    except Exception as e:
        rec("sessions", False, str(e)[:120])

    if data_id:
        try:
            await cognee.forget(data_id=uuid.UUID(data_id), dataset=ds)
            rec("forget(data_id=) (moonshine)", True)
        except Exception as e:
            rec("forget(data_id=)", False, str(e)[:120] + " (moonshine may need dataset-level wipe)")

    try:
        await cognee.forget(dataset=ds)
        rec("forget(dataset=) (reset/cleanup)", True)
    except Exception as e:
        rec("forget(dataset=)", False, str(e)[:120])

    try:
        await cognee.disconnect()
    except Exception:
        pass

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\n{passed}/{len(RESULTS)} operations working. "
          f"Anything ❌ above has a documented fallback in memory.py.")


if __name__ == "__main__":
    asyncio.run(main())
