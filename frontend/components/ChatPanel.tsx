"use client";
import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { api, type ChatMessage, type Villager } from "@/lib/api";
import Portrait from "./Portrait";

export default function ChatPanel({
  gameId,
  villager,
  onClose,
  onSeeded,
}: {
  gameId: string;
  villager: Villager;
  onClose: () => void;
  onSeeded: (label: string) => void;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scroller = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.getChat(gameId, villager.id).then(setMessages).catch(() => {});
  }, [gameId, villager.id]);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [messages, busy]);

  async function send() {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setMessages((m) => [...m, { role: "player", content: text, day: 0 }]);
    setBusy(true);
    try {
      const res = await api.chat(gameId, villager.id, text);
      setMessages((m) => [...m, { role: "villager", content: res.reply, day: res.day }]);
      if (res.seeded_rumor) onSeeded(res.seeded_rumor.label);
    } catch {
      setMessages((m) => [
        ...m,
        { role: "villager", content: "…(the villager didn't respond — is the backend running?)", day: 0 },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <motion.div
      className="fixed inset-0 z-40 flex items-end justify-center bg-ink/40 p-0 sm:items-center sm:p-6"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onClose}
    >
      <motion.div
        className="flex h-[85vh] w-full max-w-lg flex-col overflow-hidden rounded-t-3xl bg-cream shadow-cozy sm:h-[70vh] sm:rounded-3xl"
        initial={{ y: 40, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        exit={{ y: 40, opacity: 0 }}
        onClick={(e) => e.stopPropagation()}
      >
        <header
          className="flex items-center gap-3 border-b-2 border-cocoa/15 px-4 py-3"
          style={{ background: `${villager.color}22` }}
        >
          <Portrait v={villager} size={48} />
          <div className="flex-1">
            <h2 className="font-display text-lg font-bold leading-tight text-ink">{villager.name}</h2>
            <p className="text-xs font-semibold text-cocoa/70">{villager.role}</p>
          </div>
          <button
            onClick={onClose}
            className="rounded-full bg-cocoa/10 px-3 py-1 text-sm font-bold text-cocoa hover:bg-cocoa/20"
          >
            ✕
          </button>
        </header>

        <div ref={scroller} className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
          {messages.length === 0 && (
            <p className="mx-auto max-w-xs text-center text-sm text-cocoa/60">
              Whisper a rumor, or ask what {villager.name} has heard. Everything you say
              becomes their memory.
            </p>
          )}
          {messages.map((m, i) => (
            <Bubble key={i} role={m.role} color={villager.color}>
              {m.content}
            </Bubble>
          ))}
          {busy && (
            <Bubble role="villager" color={villager.color}>
              <span className="inline-flex gap-1">
                <Dot /> <Dot d={0.15} /> <Dot d={0.3} />
              </span>
            </Bubble>
          )}
        </div>

        <div className="flex gap-2 border-t-2 border-cocoa/15 p-3">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder={`Say something to ${villager.name}…`}
            className="flex-1 rounded-full border-2 border-cocoa/20 bg-white/70 px-4 py-2 text-sm outline-none focus:border-ochre"
          />
          <button
            onClick={send}
            disabled={busy}
            className="rounded-full bg-terracotta px-4 py-2 text-sm font-bold text-cream shadow hover:brightness-110 disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </motion.div>
    </motion.div>
  );
}

function Bubble({
  role,
  color,
  children,
}: {
  role: "player" | "villager";
  color: string;
  children: React.ReactNode;
}) {
  const mine = role === "player";
  return (
    <div className={`flex ${mine ? "justify-end" : "justify-start"}`}>
      <div
        className="max-w-[80%] rounded-2xl px-3.5 py-2 text-sm leading-snug shadow-sm"
        style={
          mine
            ? { background: "#3a2c1e", color: "#f6ecd6" }
            : { background: `${color}26`, color: "#3a2c1e" }
        }
      >
        {children}
      </div>
    </div>
  );
}

function Dot({ d = 0 }: { d?: number }) {
  return (
    <motion.span
      className="inline-block h-1.5 w-1.5 rounded-full bg-cocoa/60"
      animate={{ y: [0, -4, 0] }}
      transition={{ repeat: Infinity, duration: 0.9, delay: d }}
    />
  );
}
