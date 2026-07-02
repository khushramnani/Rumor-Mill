"use client";
import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { api, type GameState, type NightResult, type Villager } from "@/lib/api";
import VillageMap from "@/components/VillageMap";
import ChatPanel from "@/components/ChatPanel";
import Observatory from "@/components/Observatory";
import MorningReport from "@/components/MorningReport";
import Portrait from "@/components/Portrait";

const STORAGE_KEY = "rumor-mill-game";

export default function Home() {
  const [game, setGame] = useState<GameState | null>(null);
  const [phase, setPhase] = useState<"day" | "night">("day");
  const [selected, setSelected] = useState<Villager | null>(null);
  const [showObs, setShowObs] = useState(false);
  const [night, setNight] = useState<NightResult | null>(null);
  const [moonPick, setMoonPick] = useState(false);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [backend, setBackend] = useState<{ memory: string; llm: string } | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const flash = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  }, []);

  const load = useCallback(async () => {
    try {
      const h = await api.health();
      setBackend({ memory: h.memory_backend, llm: h.llm_backend });
    } catch {
      setErr(`Can't reach the backend at ${api.base}. Start it: uvicorn app.main:app --reload`);
      return;
    }
    const saved = typeof window !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null;
    try {
      const g = saved ? await api.getGame(saved) : await api.createGame();
      localStorage.setItem(STORAGE_KEY, g.id);
      setGame(g);
    } catch {
      const g = await api.createGame();
      localStorage.setItem(STORAGE_KEY, g.id);
      setGame(g);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function newGame() {
    setBusy(true);
    try {
      const g = await api.createGame();
      localStorage.setItem(STORAGE_KEY, g.id);
      setGame(g);
      setPhase("day");
      flash("A fresh village awakens.");
    } finally {
      setBusy(false);
    }
  }

  async function endDay() {
    if (!game || busy) return;
    setBusy(true);
    setPhase("night");
    try {
      const res = await api.endDay(game.id);
      setNight(res);
      setGame(await api.getGame(game.id));
    } catch {
      setPhase("day");
      flash("The night failed — is the backend up?");
    } finally {
      setBusy(false);
    }
  }

  async function doMoonshine(v: Villager) {
    if (!game) return;
    setMoonPick(false);
    try {
      const res = await api.moonshine(game.id, v.id);
      flash(res.text);
      setGame(await api.getGame(game.id));
    } catch {
      flash("Moonshine fizzled.");
    }
  }

  if (err)
    return (
      <main className="mx-auto flex min-h-screen max-w-lg flex-col items-center justify-center gap-3 p-6 text-center">
        <div className="text-5xl">🍺</div>
        <h1 className="font-display text-2xl font-bold">Rumor Mill</h1>
        <p className="rounded-2xl bg-terracotta/15 p-4 text-sm text-cocoa">{err}</p>
      </main>
    );

  if (!game)
    return (
      <main className="flex min-h-screen items-center justify-center">
        <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 2, ease: "linear" }} className="text-4xl">
          🌾
        </motion.div>
      </main>
    );

  return (
    <main className="mx-auto max-w-5xl px-4 py-5">
      {/* header */}
      <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl font-bold text-ink">🗣️ Rumor Mill</h1>
          <p className="text-sm text-cocoa/70">
            Six villagers. Six memories. One rumor. Watch the truth die in real time.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {backend && (
            <span
              className="hidden rounded-full bg-cocoa/10 px-3 py-1 text-xs font-semibold text-cocoa sm:inline"
              title="active backends"
            >
              🧠 {backend.memory} · 🎭 {backend.llm}
              {backend.memory === "mock" && " · demo mode"}
            </span>
          )}
          <button
            onClick={() => setShowObs(true)}
            className="rounded-full bg-dusk px-4 py-2 text-sm font-bold text-cream shadow hover:brightness-125"
          >
            🔭 Observatory
          </button>
          <button
            onClick={newGame}
            disabled={busy}
            className="rounded-full bg-cocoa/10 px-4 py-2 text-sm font-bold text-cocoa hover:bg-cocoa/20 disabled:opacity-50"
          >
            ↻ New game
          </button>
        </div>
      </header>

      {/* day counter + phase */}
      <div className="mb-3 flex items-center justify-between">
        <span className="rounded-full bg-ochre/20 px-4 py-1 font-display text-lg font-bold text-cocoa">
          {phase === "night" ? "🌙" : "☀️"} Day {game.day}
        </span>
        <p className="text-xs text-cocoa/60">Click a villager to talk. Whatever you say becomes their memory.</p>
      </div>

      <VillageMap villagers={game.villagers} phase={phase} onSelect={(id) => setSelected(game.villagers.find((v) => v.id === id) || null)} />

      {/* controls */}
      <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
        <button
          onClick={endDay}
          disabled={busy}
          className="rounded-full bg-dusk px-6 py-3 font-display text-lg font-bold text-cream shadow-cozy hover:brightness-125 disabled:opacity-50"
        >
          🌙 End Day — turn the mill
        </button>
        <button
          onClick={() => setMoonPick((s) => !s)}
          className="rounded-full border-2 border-cocoa/25 px-5 py-3 font-bold text-cocoa hover:bg-cocoa/10"
        >
          🥃 Moonshine Night
        </button>
      </div>

      {/* moonshine picker */}
      <AnimatePresence>
        {moonPick && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="mt-3 overflow-hidden"
          >
            <div className="rounded-2xl bg-cocoa/5 p-3 text-center">
              <p className="mb-2 text-sm font-semibold text-cocoa">
                Who drinks tonight? They&apos;ll forget everything from day {game.day}.
              </p>
              <div className="flex flex-wrap justify-center gap-2">
                {game.villagers.map((v) => (
                  <button key={v.id} onClick={() => doMoonshine(v)} className="transition hover:scale-110">
                    <Portrait v={v} size={44} />
                  </button>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* latest event ticker */}
      {game.events.length > 0 && (
        <div className="mt-4 whitespace-pre-line rounded-2xl bg-parchment/70 p-4 text-sm text-cocoa">
          {game.events[game.events.length - 1].text}
        </div>
      )}

      {/* overlays */}
      <AnimatePresence>
        {selected && (
          <ChatPanel
            key="chat"
            gameId={game.id}
            villager={selected}
            onClose={() => setSelected(null)}
            onSeeded={(label) => flash(`🌱 Rumor seeded: “${label}” — end the day to watch it spread.`)}
          />
        )}
      </AnimatePresence>

      <AnimatePresence>
        {night && (
          <MorningReport
            result={night}
            villagers={game.villagers}
            onClose={() => {
              setNight(null);
              setPhase("day");
            }}
          />
        )}
      </AnimatePresence>

      <AnimatePresence>
        {showObs && (
          <Observatory gameId={game.id} villagers={game.villagers} day={game.day} onClose={() => setShowObs(false)} />
        )}
      </AnimatePresence>

      {/* toast */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 30 }}
            className="fixed bottom-5 left-1/2 z-50 -translate-x-1/2 rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-cream shadow-cozy"
          >
            {toast}
          </motion.div>
        )}
      </AnimatePresence>
    </main>
  );
}
