"use client";
import { motion } from "framer-motion";
import type { NightResult, Villager } from "@/lib/api";
import Portrait from "./Portrait";

export default function MorningReport({
  result,
  villagers,
  onClose,
}: {
  result: NightResult;
  villagers: Villager[];
  onClose: () => void;
}) {
  const byId = (id: string) => villagers.find((v) => v.id === id);
  return (
    <motion.div
      className="fixed inset-0 z-40 flex items-center justify-center bg-night/80 p-4"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      onClick={onClose}
    >
      <motion.div
        className="w-full max-w-md rounded-3xl bg-cream p-6 shadow-cozy"
        initial={{ scale: 0.9, y: 20 }}
        animate={{ scale: 1, y: 0 }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-2 text-center text-5xl">🌙</div>
        <h2 className="text-center font-display text-2xl font-bold text-ink">
          Night {result.night_of_day} has passed
        </h2>
        <p className="mb-4 text-center text-sm text-cocoa/70">The mill turned while you slept…</p>

        {result.events.length === 0 ? (
          <p className="rounded-2xl bg-parchment p-4 text-center text-sm text-cocoa">
            A quiet night. Not a whisper stirred. (Seed a rumor and try again.)
          </p>
        ) : (
          <ul className="space-y-2">
            {result.events.map((e, i) => (
              <motion.li
                key={i}
                className="flex items-center gap-2 rounded-2xl bg-parchment px-3 py-2 text-sm"
                initial={{ opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.12 * i }}
              >
                {byId(e.teller) && <Portrait v={byId(e.teller)!} size={28} ring={false} />}
                <span className="text-cocoa">
                  <b>{byId(e.teller)?.name || e.teller}</b> whispered to{" "}
                  <b>{byId(e.listener)?.name || e.listener}</b> about{" "}
                  <span className="text-terracotta">{e.topic}</span>…
                </span>
              </motion.li>
            ))}
          </ul>
        )}

        <button
          onClick={onClose}
          className="mt-5 w-full rounded-full bg-ochre py-2.5 font-bold text-ink shadow hover:brightness-110"
        >
          ☀️ Begin Day {result.new_day}
        </button>
      </motion.div>
    </motion.div>
  );
}
