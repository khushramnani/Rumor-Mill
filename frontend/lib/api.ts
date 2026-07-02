// Typed client for the FastAPI backend.
const BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export type Villager = {
  id: string;
  name: string;
  role: string;
  emoji: string;
  portrait: string;
  color: string;
  map_x: number;
  map_y: number;
};

export type GameEvent = { day: number; kind: string; text: string; created_at: string };
export type GameState = {
  id: string;
  day: number;
  status: string;
  villagers: Villager[];
  events: GameEvent[];
};

export type ChatMessage = { role: "player" | "villager"; content: string; day: number };
export type ChatResult = {
  reply: string;
  villager: string;
  day: number;
  seeded_rumor: { id: string; label: string } | null;
};

export type NightEvent = {
  teller: string;
  listener: string;
  retold: string;
  rumor_id: string | null;
  topic: string;
};
export type NightResult = {
  night_of_day: number;
  new_day: number;
  report: string;
  events: NightEvent[];
};

export type GraphNode = {
  id: string;
  label: string;
  type: "self" | "memory" | "entity";
  weight: number;
  day?: number;
  source?: string;
  full?: string;
};
export type GraphEdge = { source: string; target: string; type: string };
export type BrainGraph = { villager: string; nodes: GraphNode[]; edges: GraphEdge[] };

export type Hop = { day: number; teller: string; listener: string; text: string };
export type Rumor = {
  id: string;
  label: string;
  seed_text: string;
  target: string;
  day_seeded: number;
  hops: Hop[];
};

export type Belief = { villager: string; name: string; emoji: string; answer: string };
export type Moonshine = { villager: string; day: number; forgotten: number; text: string };
export type TimeAnswer = { villager: string; name: string; asof_day: number; answer: string };

async function req<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: { "Content-Type": "application/json", ...(opts?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText} on ${path}`);
  return res.json();
}

export const api = {
  base: BASE,
  health: () => req<{ ok: boolean; memory_backend: string; llm_backend: string }>("/health"),
  createGame: (seed?: number) =>
    req<GameState>("/games", { method: "POST", body: JSON.stringify({ seed: seed ?? null }) }),
  getGame: (id: string) => req<GameState>(`/games/${id}`),
  getChat: (id: string, v: string) => req<ChatMessage[]>(`/games/${id}/chat/${v}`),
  chat: (id: string, v: string, message: string) =>
    req<ChatResult>(`/games/${id}/chat/${v}`, { method: "POST", body: JSON.stringify({ message }) }),
  endDay: (id: string) => req<NightResult>(`/games/${id}/end-day`, { method: "POST" }),
  moonshine: (id: string, v: string) =>
    req<Moonshine>(`/games/${id}/moonshine/${v}`, { method: "POST" }),
  brain: (id: string, v: string) => req<BrainGraph>(`/games/${id}/brain/${v}`),
  rumors: (id: string) => req<Rumor[]>(`/games/${id}/rumors`),
  askVillage: (id: string, question: string) =>
    req<Belief[]>(`/games/${id}/ask-village`, { method: "POST", body: JSON.stringify({ question }) }),
  timeQuery: (id: string, v: string, question: string, asof_day: number) =>
    req<TimeAnswer>(
      `/games/${id}/time-query?villager=${v}&question=${encodeURIComponent(question)}&asof_day=${asof_day}`
    ),
};
