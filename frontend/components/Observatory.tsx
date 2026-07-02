"use client";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  api,
  type BrainGraph as BrainGraphData,
  type Belief,
  type Rumor,
  type TimeAnswer,
  type Villager,
} from "@/lib/api";
import BrainGraph from "./BrainGraph";
import Portrait from "./Portrait";

type Tab = "brain" | "rumors" | "beliefs" | "time";

export default function Observatory({
  gameId,
  villagers,
  day,
  onClose,
}: {
  gameId: string;
  villagers: Villager[];
  day: number;
  onClose: () => void;
}) {
  const [tab, setTab] = useState<Tab>("brain");
  const byId = (id: string) => villagers.find((v) => v.id === id)!;

  return (
    <motion.div
      className="fixed inset-0 z-50 flex flex-col bg-dusk/95 text-cream"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <header className="flex items-center justify-between border-b border-cream/15 px-5 py-3">
        <div>
          <h2 className="font-display text-xl font-bold">🔭 The Observatory</h2>
          <p className="text-xs text-cream/60">God view · Day {day}</p>
        </div>
        <nav className="flex gap-1 rounded-full bg-black/20 p-1 text-sm font-semibold">
          {(
            [
              ["brain", "🧠 Brains"],
              ["rumors", "📜 Rumors"],
              ["beliefs", "🗳️ Beliefs"],
              ["time", "⏪ Time"],
            ] as [Tab, string][]
          ).map(([t, label]) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-full px-3 py-1.5 transition ${
                tab === t ? "bg-ochre text-ink" : "text-cream/70 hover:text-cream"
              }`}
            >
              {label}
            </button>
          ))}
        </nav>
        <button
          onClick={onClose}
          className="rounded-full bg-cream/10 px-4 py-1.5 text-sm font-bold hover:bg-cream/20"
        >
          ✕ Close
        </button>
      </header>

      <div className="flex-1 overflow-y-auto p-5">
        {tab === "brain" && <BrainsTab gameId={gameId} villagers={villagers} />}
        {tab === "rumors" && <RumorsTab gameId={gameId} byId={byId} />}
        {tab === "beliefs" && <BeliefsTab gameId={gameId} />}
        {tab === "time" && <TimeTab gameId={gameId} villagers={villagers} day={day} />}
      </div>
    </motion.div>
  );
}

// --- Brains (with side-by-side compare) ------------------------------------
function BrainsTab({ gameId, villagers }: { gameId: string; villagers: Villager[] }) {
  const [compare, setCompare] = useState(false);
  const [a, setA] = useState(villagers[0].id);
  const [b, setB] = useState(villagers[3]?.id || villagers[1].id);
  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-cream/70">
          Each villager&apos;s knowledge graph, from their own isolated memory.
        </p>
        <label className="flex cursor-pointer items-center gap-2 text-sm font-semibold">
          <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
          Compare two
        </label>
      </div>
      <div className={`grid gap-4 ${compare ? "md:grid-cols-2" : "grid-cols-1"}`}>
        <BrainCard gameId={gameId} villagers={villagers} selected={a} onSelect={setA} />
        {compare && <BrainCard gameId={gameId} villagers={villagers} selected={b} onSelect={setB} />}
      </div>
    </div>
  );
}

function BrainCard({
  gameId,
  villagers,
  selected,
  onSelect,
}: {
  gameId: string;
  villagers: Villager[];
  selected: string;
  onSelect: (id: string) => void;
}) {
  const [data, setData] = useState<BrainGraphData | null>(null);
  useEffect(() => {
    setData(null);
    api.brain(gameId, selected).then(setData).catch(() => {});
  }, [gameId, selected]);
  return (
    <div className="rounded-2xl bg-black/20 p-3">
      <div className="mb-3 flex flex-wrap gap-1.5">
        {villagers.map((v) => (
          <button
            key={v.id}
            onClick={() => onSelect(v.id)}
            className={`rounded-full p-0.5 transition ${
              selected === v.id ? "ring-2 ring-ochre" : "opacity-60 hover:opacity-100"
            }`}
          >
            <Portrait v={v} size={34} ring={false} />
          </button>
        ))}
      </div>
      {data ? (
        <BrainGraph data={data} />
      ) : (
        <div className="flex h-[380px] items-center justify-center text-sm text-cream/40">loading…</div>
      )}
      <div className="mt-2 flex gap-3 text-xs text-cream/60">
        <Legend c="#c56b46" l="villager" />
        <Legend c="#d9a441" l="memory" />
        <Legend c="#6f8f5a" l="thing / person" />
      </div>
    </div>
  );
}

function Legend({ c, l }: { c: string; l: string }) {
  return (
    <span className="flex items-center gap-1">
      <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: c }} /> {l}
    </span>
  );
}

// --- Rumor tracker ---------------------------------------------------------
function RumorsTab({ gameId, byId }: { gameId: string; byId: (id: string) => Villager }) {
  const [rumors, setRumors] = useState<Rumor[] | null>(null);
  useEffect(() => {
    api.rumors(gameId).then(setRumors).catch(() => {});
  }, [gameId]);
  if (!rumors) return <p className="text-cream/50">loading…</p>;
  if (rumors.length === 0)
    return (
      <p className="text-cream/60">
        No rumors yet. Whisper something to a villager, then end the day to watch it travel.
      </p>
    );
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      {rumors.map((r) => (
        <div key={r.id} className="rounded-2xl bg-black/20 p-4">
          <p className="text-xs uppercase tracking-wide text-ochre">seeded day {r.day_seeded}</p>
          <h3 className="font-display text-lg font-bold">“{r.seed_text}”</h3>
          <ol className="mt-3 space-y-3 border-l-2 border-cream/15 pl-4">
            {r.hops.map((h, i) => {
              const teller = h.teller === "player" ? "You" : byId(h.teller)?.name || h.teller;
              const listener = byId(h.listener)?.name || h.listener;
              return (
                <li key={i} className="relative">
                  <span className="absolute -left-[21px] top-1 h-3 w-3 rounded-full bg-ochre ring-2 ring-dusk" />
                  <p className="text-xs font-semibold text-cream/60">
                    Day {h.day} · {teller} → {listener}
                  </p>
                  <p className="text-sm text-cream/95">{h.text}</p>
                </li>
              );
            })}
          </ol>
        </div>
      ))}
    </div>
  );
}

// --- Village beliefs -------------------------------------------------------
function BeliefsTab({ gameId }: { gameId: string }) {
  const [q, setQ] = useState("What do you know about the baker?");
  const [answers, setAnswers] = useState<Belief[] | null>(null);
  const [busy, setBusy] = useState(false);
  async function ask() {
    setBusy(true);
    try {
      setAnswers(await api.askVillage(gameId, q));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="mx-auto max-w-3xl">
      <div className="flex gap-2">
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask()}
          className="flex-1 rounded-full border-2 border-cream/20 bg-black/20 px-4 py-2 text-sm outline-none focus:border-ochre"
        />
        <button
          onClick={ask}
          disabled={busy}
          className="rounded-full bg-ochre px-5 py-2 text-sm font-bold text-ink hover:brightness-110 disabled:opacity-50"
        >
          Ask all six
        </button>
      </div>
      <p className="mt-2 text-xs text-cream/50">
        Same question, six isolated memories — watch how far apart they drift.
      </p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        {answers?.map((a) => (
          <div key={a.villager} className="rounded-2xl bg-black/20 p-3">
            <p className="mb-1 font-display font-bold">
              {a.emoji} {a.name}
            </p>
            <p className="text-sm text-cream/90">{a.answer}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

// --- Time queries ----------------------------------------------------------
function TimeTab({
  gameId,
  villagers,
  day,
}: {
  gameId: string;
  villagers: Villager[];
  day: number;
}) {
  const [v, setV] = useState(villagers[0].id);
  const [q, setQ] = useState("What do you know about the baker?");
  const [asof, setAsof] = useState(Math.max(1, day - 1));
  const [ans, setAns] = useState<TimeAnswer | null>(null);
  const [busy, setBusy] = useState(false);
  async function run() {
    setBusy(true);
    try {
      setAns(await api.timeQuery(gameId, v, q, asof));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="mx-auto max-w-2xl space-y-3">
      <p className="text-sm text-cream/70">Rewind a villager&apos;s memory to an earlier day.</p>
      <div className="flex flex-wrap gap-1.5">
        {villagers.map((vv) => (
          <button
            key={vv.id}
            onClick={() => setV(vv.id)}
            className={`rounded-full p-0.5 ${v === vv.id ? "ring-2 ring-ochre" : "opacity-60"}`}
          >
            <Portrait v={vv} size={34} ring={false} />
          </button>
        ))}
      </div>
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        className="w-full rounded-full border-2 border-cream/20 bg-black/20 px-4 py-2 text-sm outline-none focus:border-ochre"
      />
      <div className="flex items-center gap-3">
        <label className="text-sm text-cream/70">as of day</label>
        <input
          type="range"
          min={1}
          max={Math.max(1, day)}
          value={asof}
          onChange={(e) => setAsof(Number(e.target.value))}
          className="flex-1 accent-ochre"
        />
        <span className="w-8 text-center font-bold text-ochre">{asof}</span>
        <button
          onClick={run}
          disabled={busy}
          className="rounded-full bg-ochre px-4 py-2 text-sm font-bold text-ink disabled:opacity-50"
        >
          Recall
        </button>
      </div>
      {ans && (
        <div className="rounded-2xl bg-black/20 p-4">
          <p className="mb-1 text-xs font-semibold text-cream/60">
            {ans.name}, as of day {ans.asof_day}
          </p>
          <p className="text-sm text-cream/95">{ans.answer}</p>
        </div>
      )}
    </div>
  );
}
