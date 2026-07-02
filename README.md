# 🗣️ Rumor Mill

**Six villagers. Six memories. One rumor. Watch the truth die in real time.**

A tiny village of AI villagers, each with their own **real, physically-separate memory** (a [Cognee](https://www.cognee.ai) dataset). Whisper a rumor to one of them, let the nights pass, and watch it spread, mutate, and entrench — then open any villager's brain and trace exactly how one sentence became a legend.

Knowledge-graph telephone.

> Built for **The Hangover Part AI** (WeMakeDevs × Cognee) · Track: *Best Use of Cognee Cloud*.

---

## Why this is different

Most "multi-agent memory" demos fake it with one shared prompt. Here, **each villager owns an isolated Cognee dataset** — they only know what they were told, remembered through their own biased retelling. Rumor mutation isn't scripted; it **emerges** from persona-biased retelling + imperfect recall, and the knowledge graphs make that mutation *inspectable*. Open two brains side by side and see exactly where the story diverged.

The whole memory lifecycle **is** the gameplay:

| Cognee operation | Game mechanic |
|---|---|
| `remember(dataset_name=…, node_set=…, temporal_cognify=True)` | A villager hears something (from you, or gossip) |
| `recall(scope=…)` / `search(CHUNKS)` | A villager digs up their juiciest memory to retell |
| `improve(dataset)` | "Sleep on it" → consolidation → **belief entrenchment** |
| `forget(data_id=…, dataset=…)` | **Moonshine Night** — a villager drinks and forgets a day |
| `forget(dataset=…)` | New game / reset a brain |
| `search(TEMPORAL)` | "What did Agnes believe on day 2?" |
| per-dataset isolation | Six brains, six conflicting truths |

---

## The six villagers (each bias is a mutation engine)

| | Villager | Role | Retelling bias |
|---|---|---|---|
| 🥖 | **Marta** | Baker | Romantic exaggerator — drama up, numbers inflate |
| 🔨 | **Grum** | Blacksmith | Paranoid — adds threat/conspiracy ("…the mayor knows") |
| 🎵 | **Pip** | Bard | Showman — restructures into a story, invents vivid detail |
| 🍺 | **Agnes** | Innkeeper | The hub — *merges* separate rumors into one |
| 🎣 | **Old Tom** | Fisherman | Foggy — mangles names, dates, quantities |
| ⛪ | **Beatrice** | Chapel keeper | Moralizer — adds judgment and blame |

---

## Run it in 3 commands

The game runs **fully in mock mode with zero API keys** — deterministic mutation, no credits, instantly playable. Drop in keys later to switch to real Cognee Cloud + Claude.

```bash
# 1. Backend  (http://localhost:8000)
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
.venv/Scripts/uvicorn app.main:app --reload

# 2. Frontend (http://localhost:3000)  — in a second terminal
cd frontend && npm install && npm run dev

# 3. Prove the mill turns, headless (no keys, no browser):
cd backend && python selfcheck.py
```

`selfcheck.py` seeds a rumor, turns the mill four nights, and prints the mutating gossip chain + lineage tree. **If a rumor mutates there, the game works.**

---

## Playing

1. **Day** — click a villager on the map to chat. Whatever you say becomes *their* memory; their replies come from *their* memory only. A declarative statement plants a **rumor**.
2. **End Day** 🌙 — the mill turns: villagers gossip along a social affinity network, each retelling their juiciest memory *in-character* (mutation happens here), then `improve()` consolidates.
3. **Moonshine Night** 🥃 — pick a villager; their whole day is `forget()`-wiped. Tomorrow they'll ask the others what happened — and believe whatever they're told.
4. **🔭 Observatory** — the god view:
   - **🧠 Brains** — any villager's live knowledge graph; compare two side by side.
   - **📜 Rumors** — lineage tree per rumor: every hop, every mutation.
   - **🗳️ Beliefs** — ask all six the same question, get six conflicting answers.
   - **⏪ Time** — rewind a villager's memory to an earlier day.

---

## Architecture

```mermaid
flowchart TD
    UI["Next.js frontend<br/>village map · chat · observatory"]
    API["FastAPI orchestrator<br/>game loop · night sim · lineage"]
    DB[("SQLite<br/>games · chats · rumor lineage · data-id ledger")]
    PER["Persona engine (LLM)<br/>reply-in-character · retell-with-bias"]
    COG["Cognee Cloud<br/>6 isolated datasets"]
    UI -->|REST| API
    API --> DB
    API --> PER
    API --> COG
```

- **Memory** is Cognee; **acting** (villager voices + biased retelling) is a separate LLM — swappable. Both auto-select a **mock backend when no key is present**, so the whole game is playable and demoable keyless.
- **Rumor lineage is ground-truth logged app-side** (we orchestrate every gossip hop), so the tracker is exact. Cognee `node_set` tags (`day:N`, `from:X`) additionally scope memory per source/day.

See [`PLAN.md`](./PLAN.md) for the full spec and [`ART.md`](./ART.md) for the art direction.

---

## Configuration (keys are optional)

Copy `backend/.env.example` → `backend/.env`. With no keys set, everything runs in mock mode.

| Var | Effect |
|---|---|
| `COGNEE_API_KEY` (+ `COGNEE_SERVICE_URL`, `LLM_API_KEY`) | Switches memory to **real Cognee Cloud** |
| `PERSONA_LLM_KEY` (Anthropic) | Switches villager voices to **real Claude** |
| `MEMORY_BACKEND` / `LLM_BACKEND` | Force `cognee`\|`mock` / `anthropic`\|`mock` |

Install the real backends only when you have keys:
```bash
cd backend && pip install -r requirements.txt -r requirements-full.txt
python smoke_test.py   # Day-1 Cognee Cloud check — confirms which ops are live
```

**Credit discipline:** memories stay short (1–3 sentences); a full 4-day demo is ~30–40 short cognify ops. Develop in mock mode for free; switch to Cloud for integration and demo runs.

---

## Deploy

- **Frontend → Vercel:** import the repo, set **Root Directory = `frontend`**, add env `NEXT_PUBLIC_API_URL=https://<your-backend-url>`. Next.js is auto-detected.
- **Backend → Railway / Render / Fly:** root `backend/`, install `requirements.txt` (+ `requirements-full.txt` for Cognee), start with the included `Procfile`:
  ```
  web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```
  Set `COGNEE_API_KEY`, `COGNEE_SERVICE_URL`, `LLM_API_KEY`, `PERSONA_LLM_KEY`, and `CORS_ORIGINS=https://<your-vercel-url>`.

---

## License

MIT — see [`LICENSE`](./LICENSE).
