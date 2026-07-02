# 🗣️ Rumor Mill — Build Plan (implementation-ready spec)

> A tiny village of AI villagers, each with their own real memory (a cognee brain). Whisper a rumor to one of them, let the nights pass, and watch it spread, mutate, and entrench — then open any villager's brain and trace exactly how one sentence became a legend. Knowledge-graph telephone.

- **Hackathon:** The Hangover Part AI (WeMakeDevs × Cognee) · deadline **Jul 5, 2026**
- **Track:** Best Use of Cognee Cloud ($35 credits, code `COGNEE-35`) · Solo (Dev)
- **Pitch line:** *"Six villagers. Six memories. One rumor. Watch the truth die in real time."*
- **Vibe reference:** [messenger.abeto.co](https://messenger.abeto.co) — cozy miniature world of characters you visit and talk to. We build the 2D version: illustrated village map, clickable villagers, warm and playful. NOT a 3D clone.
- Note: previous plan (Memory Hospital, `EXP/memory-hospital/`) is parked as backup.

---

## 1. Core concept — why this is special

Every AI demo fakes multi-agent "memory" with a shared prompt. Here, **each villager has a physically separate cognee dataset** (cognee supports per-dataset isolation natively). They only know what they were told, remembered through their own biased retelling. Rumor mutation isn't scripted — it **emerges** from persona-biased retelling + imperfect recall, and the knowledge graphs make the mutation *inspectable*. That's the magic: you can open two brains side by side and see where the story diverged.

The Hangover theme lands twice: rumors about "what happened last night," and a **Moonshine Night** event where a villager's day gets `forget()`-wiped and the village has to fill the gap (badly).

## 2. Game design

### 2.1 The villagers (6 brains, 6 mutation engines)

Each villager = persona system prompt + retelling bias + own cognee dataset. The bias IS the mutation mechanic:

| Villager | Role | Retelling bias (drives mutation) |
|---|---|---|
| **Marta** | Baker | Romantic exaggerator — everything becomes dramatic, numbers inflate |
| **Grum** | Blacksmith | Paranoid — adds threat/conspiracy ("...and I bet the mayor knows") |
| **Pip** | Bard | Showman — restructures into a story, invents vivid details |
| **Agnes** | Innkeeper | The hub — hears everything, *merges* separate rumors into one |
| **Old Tom** | Fisherman | Foggy — mangles names, dates, and quantities |
| **Beatrice** | Chapel keeper | Moralizer — adds judgment and blame ("as I always warned") |

Social affinity matrix (who gossips with whom, weighted): Agnes connects to everyone; Tom↔Pip drink together; Beatrice↔Marta; Grum trusts few. Stored as a constant in code.

### 2.2 Game loop

**DAY (player's turn):** Village map. Click a villager → chat. You can share news/rumors, ask questions, or probe what they've heard. Everything you say becomes *their* memory; their replies come from *their* memory only.

**NIGHT (the mill turns):** Player clicks "End Day" →
1. **Gossip round:** 4–6 teller→listener pairs picked from the affinity matrix. Teller recalls their juiciest recent memory, *retells it in-persona* (LLM call with bias prompt — mutation happens here), listener remembers the retold version with attribution ("Grum told me: ...").
2. **Sleep on it:** `improve()` runs per brain — consolidation; repeated rumors get frequency-weighted → **belief entrenchment** (the more a villager hears something, the more strongly recall favors it).
3. Morning report: "🌙 Night 2: Agnes told Beatrice something about the baker... Grum has been asking about the mayor."

**Events:**
- **Moonshine Night** (player-triggered or random, once): a villager's entire day of memories is `forget()`-wiped. Next day they ask *others* what happened — and remember whatever they're told. The wiped brain visibly loses nodes.
- **Confrontation** (stretch): ask a villager "who told you that?" — provenance from their memory.

### 2.3 The observatory (the demo money-shot)

A "God view" panel, always available:
- **🧠 Brain view:** any villager's knowledge graph, live (nodes/edges from their dataset). Side-by-side compare mode for two villagers.
- **📜 Rumor tracker:** per seeded rumor, a lineage tree: Day 1 — you → Marta: *"the baker found a gold coin"* → Day 2 — Marta → Agnes: *"the baker found a POUCH of gold"* → Day 3 — Agnes → Grum: *"the baker's been hiding gold, and the mayor knows."* Each hop diffed/highlighted.
- **🗳️ Village beliefs:** ask ALL villagers the same question at once ("What do you know about the baker?") — a table of six conflicting answers, each from their own graph. Devastatingly funny and shows per-dataset isolation instantly.
- **⏪ Time queries:** "What did Agnes believe on day 2?" via temporal search.

## 3. Cognee mapping (all on Cognee Cloud — verified APIs, SDK v1.2.2)

| Game mechanic | Cognee call |
|---|---|
| Connect | `await cognee.serve(url=COGNEE_SERVICE_URL, api_key=COGNEE_API_KEY)` (env-configurable) |
| One brain per villager | `dataset_name=f"villager_{name}_{game_id}"` on every call |
| Villager hears something (chat or gossip) | `await cognee.remember(text, dataset_name=brain, temporal_cognify=True, node_set=[f"day:{n}", f"from:{teller}"])` |
| Live chat replies (fast, cheap) | `await cognee.remember(msg, session_id=chat_session, dataset_name=brain)` → session cache, bridges to graph async; `await cognee.recall(q, scope=brain, session_id=chat_session)` |
| Villager recalls gossip to retell | `await cognee.recall("the most interesting recent news or secrets", scope=brain)` |
| Nightly sleep/entrenchment | `await cognee.improve(brain)` (+ frequency weights via `cognee.session.add_frequency_weights` if it works remote — verify Day 1, else skip silently) |
| Moonshine wipe | `await cognee.forget(data_id=uuid, dataset=brain)` for each of that day's data items (track data ids app-side at remember-time) |
| Brain view graph | `SearchType.CYPHER` query via `cognee.search(..., datasets=[brain])` returning nodes+edges JSON (fallback if Cloud graph backend rejects Cypher: `GRAPH_COMPLETION` with `only_context=True` + parse triplets) |
| Time queries | `cognee.search(q, query_type=SearchType.TEMPORAL, datasets=[brain])` |
| Village beliefs panel | fan-out `recall(q, scope=brain_i)` across all six |
| New game / reset | `await cognee.forget(dataset=brain)` per brain |

**Known Cloud constraints (already verified from source):** `memify`, `visualize_graph`, `export`, `migration`, `delete`, `prune` are local-SDK-only → we never use them; everything above routes remote. ⚠️ Day-1 smoke test must confirm on Cloud: CYPHER search, `improve()`, session feedback/frequency endpoints, and `forget(data_id=...)`.

**Separate LLM key (not cognee):** persona chat replies + biased retelling are direct LLM calls (Claude/OpenAI). cognee handles memory; the "acting" is ours. Keep personas on a cheap fast model.

## 4. Architecture & stack

```
Next.js frontend (village map · chat · observatory)
        │ REST + polling (no websockets needed at this scope)
FastAPI backend (game orchestrator)
  ├─ game state (SQLite): games, villagers, days, chat logs,
  │   rumor lineage events, data_id ledger (for moonshine wipe)
  ├─ persona engine (LLM): reply-in-character, retell-with-bias
  └─ cognee SDK → COGNEE CLOUD (6 datasets per game)
```

- **Frontend:** Next.js + Tailwind + framer-motion; graph view with react-force-graph-2d; village map = one illustrated/SVG scene with 6 clickable characters (day/night tint states). Art: flat cozy illustration or emoji-and-shapes placeholder first (see §8 asks).
- **Backend:** FastAPI, Python 3.11+, `cognee>=1.2.2`, SQLAlchemy+SQLite for game state, `anthropic` or `openai` client for personas.
- **Rumor lineage is logged app-side** (we orchestrate every gossip hop, so we write the lineage table ourselves — ground truth for the tracker UI). Cognee node_sets (`day:N`, `from:X`) additionally scope searches per source/day.

## 5. Backend API (for the coding agent)

```
POST /games                     → create game: 6 datasets seeded with core lore
                                  (identity, relationships, 2-3 mundane village facts each)
GET  /games/{id}                → state: day number, villagers, events log
POST /games/{id}/chat/{v}       → {message} → remember into v's brain + persona reply
GET  /games/{id}/chat/{v}       → chat history (from SQLite)
POST /games/{id}/end-day        → run night: gossip rounds → improve per brain →
                                  return morning report + lineage events
POST /games/{id}/moonshine/{v}  → wipe villager v's current-day data items
GET  /games/{id}/brain/{v}      → {nodes, edges} for graph view
GET  /games/{id}/rumors         → seeded rumors + lineage trees
POST /games/{id}/ask-village    → {question} → six answers (fan-out recall)
GET  /games/{id}/time-query     → {villager, question} → TEMPORAL search
```

### Night simulation (pseudocode)

```python
async def run_night(game):
    pairs = pick_gossip_pairs(AFFINITY, k=5, rng=game.seed)
    events = []
    for teller, listener in pairs:
        juicy = await cognee.recall(JUICY_PROMPT, scope=brain(teller))
        retold = await persona_llm.retell(teller.bias, juicy)      # mutation!
        result = await cognee.remember(
            f"{teller.name} told me: {retold}",
            dataset_name=brain(listener),
            temporal_cognify=True,
            node_set=[f"day:{game.day}", f"from:{teller.id}"])
        ledger.save(listener, game.day, result.data_ids)            # for moonshine
        ev = lineage.log(game.day, teller, listener, retold)
        ev.rumor_id = await classify_rumor(retold, game.rumors)     # cheap LLM match
        events.append(ev)
    for v in game.villagers:
        await cognee.improve(brain(v))
    game.day += 1
    return morning_report(events)   # vague teaser text, not full reveal
```

## 6. Credit & cost discipline ($35 Cloud budget)

- Live chat через session cache (`session_id`) — cheap; graph bridging happens async/nightly, not per message.
- Gossip = ~5 remembers + 6 improves per night; a full demo game (4 days) ≈ 30-40 cognify ops on short texts. Fine.
- Develop against **1–2 villagers locally** (`COGNEE_MODE=local` env switch — SDK identical, zero credits), switch to Cloud + 6 villagers for integration and demo runs only.
- Keep every memory short (1–3 sentences). Never ingest chat logs wholesale.

## 7. 3-day schedule

**Day 1 (Jul 2 evening–Jul 3): the mill turns, headless.**
- Redeem `COGNEE-35`, API key, **smoke test on Cloud**: remember/recall/improve/forget(data_id)/CYPHER/TEMPORAL/sessions — 1-hour script, decides fallbacks ← FIRST
- Backend scaffold, personas, seed lore, chat endpoint working for 2 villagers
- Night simulation end-to-end in terminal: seed rumor → 3 nights → visibly mutated retellings + lineage log
- Milestone: a rumor mutates in the terminal. If this works, the game works.

**Day 2 (Jul 4): the village comes alive.**
- All 6 villagers · village map UI · chat UI · end-day flow with night animation
- Observatory: brain graph view, rumor tracker tree, village beliefs panel
- Moonshine Night event
- Milestone: full playable loop in browser.

**Day 3 (Jul 5): juice + ship.**
- Art/polish pass (day/night transitions, villager portraits, morning report styling)
- Pre-baked demo game (seeded, 4 nights simulated) so judges see a rich state instantly + fresh-game mode
- README (concept, architecture diagram, cognee usage table from §3, run-in-3-commands), 2–3 min demo video, deploy (Vercel + Railway/Fly), submit
- Blog + social posts (side-track prizes — the rumor-mutation screenshots are made for this)

**Cut order if behind:** time queries → Moonshine → beliefs panel → side-by-side brain compare. NEVER cut: chat, night gossip, rumor tracker, single brain view.

## 8. What I need from Dev (answer before/while starting)

1. **Cognee Cloud API key** — sign in at platform.cognee.ai, redeem `COGNEE-35`, create an API key. Put in `.env` as `COGNEE_SERVICE_URL` + `COGNEE_API_KEY`.
2. **LLM API key** for personas — Anthropic or OpenAI? (recommend Claude Haiku-tier for speed/cost). `.env`: `PERSONA_LLM_KEY`.
3. ~~Art direction call~~ **RESOLVED: illustrated.** All assets generated — see `ART.md` (style spec + download URLs for village scene and 6 portraits).
4. **Repo:** create empty GitHub repo (public — judges) and share the name.
5. **Deploy targets:** Vercel account for frontend; Railway/Fly/Render for the FastAPI backend — which do you have?
6. Confirm **language of the game text** (English, I assume) and villager names are fine (rename freely).

## 9. Judging criteria mapping

| Criterion | Answer |
|---|---|
| Impact | Playful surface, serious core: demonstrates memory isolation, provenance, and belief drift in multi-agent systems — the exact failure mode of agent swarms sharing information |
| Creativity | Emergent rumor mutation via biased retelling between six real memory stores; nobody else will submit this |
| Technical excellence | Per-agent datasets, session-cache chat, temporal graphs, app-side lineage + graph-derived provenance, forget-as-gameplay |
| **Best use of Cognee** | remember/recall/improve/forget ALL as game mechanics, on Cloud; sessions, node sets, temporal, CYPHER — the lifecycle IS the game |
| UX | Cozy village, one-click nights, observatory for the curious; judges can play in 60 seconds |
| Presentation | Demo video = seed rumor → 3 nights → trace the mutation → moonshine twist. Self-explanatory screenshots |

## 10. Risks

1. **Cloud endpoint surprises** → Day-1 smoke test + local-mode env switch as fallback (worst case: submit as open-source-track build, still a prize track)
2. **Mutation too subtle or too absurd** → bias prompts are tunable dials; test with 3-night terminal runs on Day 1
3. **Recall returns boring memories for gossip** → the JUICY_PROMPT recall query + a "recent day bias" (filter by `day:N` node_set) fixes selection
4. **Latency of remember() during chat** → session cache path is fast; graph ops deferred to night
5. **Scope creep on art** → placeholder-first rule: the game must be fully playable with emoji villagers before any real art lands
