"use client";
import { useState } from "react";
import { motion } from "framer-motion";
import type { Villager } from "@/lib/api";
import Portrait from "./Portrait";

export default function VillageMap({
  villagers,
  phase,
  onSelect,
}: {
  villagers: Villager[];
  phase: "day" | "night";
  onSelect: (id: string) => void;
}) {
  const [bgFailed, setBgFailed] = useState(false);

  return (
    <div className="relative w-full overflow-hidden rounded-3xl border-4 border-cocoa/30 shadow-cozy">
      <div className="relative aspect-[16/9] w-full bg-[#cfe0b8]">
        {!bgFailed ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src="/assets/village-day.png"
            alt="The village"
            className="absolute inset-0 h-full w-full object-cover"
            onError={() => setBgFailed(true)}
          />
        ) : (
          <FallbackScene />
        )}

        {/* night overlay */}
        <div className="night-tint" style={{ opacity: phase === "night" ? 1 : 0 }} />

        {/* clickable villagers */}
        {villagers.map((v, i) => (
          <motion.button
            key={v.id}
            onClick={() => onSelect(v.id)}
            className="group absolute -translate-x-1/2 -translate-y-1/2 focus:outline-none"
            style={{ left: `${v.map_x * 100}%`, top: `${v.map_y * 100}%` }}
            initial={{ scale: 0, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: 0.05 * i, type: "spring", stiffness: 260, damping: 18 }}
            whileHover={{ scale: 1.12, y: -4 }}
            whileTap={{ scale: 0.95 }}
            aria-label={`Talk to ${v.name}, the ${v.role}`}
          >
            <div className="animate-floaty" style={{ animationDelay: `${i * 0.4}s` }}>
              <Portrait v={v} size={62} />
            </div>
            <div className="mt-1 flex flex-col items-center">
              <span className="rounded-full bg-cream/90 px-2 py-0.5 text-xs font-extrabold text-ink shadow group-hover:bg-cream">
                {v.name}
              </span>
              {phase === "night" && (
                <span className="mt-0.5 text-[10px] font-semibold text-ochre/90">💤 asleep</span>
              )}
            </div>
          </motion.button>
        ))}
      </div>
    </div>
  );
}

function FallbackScene() {
  const spots = [
    { e: "🏠", l: "22%", t: "34%" },
    { e: "⚒️", l: "44%", t: "58%" },
    { e: "🎪", l: "66%", t: "26%" },
    { e: "🍺", l: "50%", t: "40%" },
    { e: "🛶", l: "30%", t: "70%" },
    { e: "⛪", l: "74%", t: "54%" },
  ];
  return (
    <div className="absolute inset-0 bg-gradient-to-b from-[#bfe0a8] via-[#d7e6b4] to-[#e8dca6]">
      <div className="absolute left-0 right-0 top-0 h-1/3 bg-gradient-to-b from-[#a9d0ef] to-transparent" />
      {spots.map((s, i) => (
        <div
          key={i}
          className="absolute -translate-x-1/2 -translate-y-1/2 text-4xl opacity-70"
          style={{ left: s.l, top: s.t }}
        >
          {s.e}
        </div>
      ))}
      <p className="absolute bottom-2 left-1/2 -translate-x-1/2 text-xs font-semibold text-cocoa/60">
        (drop village-day.png into public/assets for the illustrated map)
      </p>
    </div>
  );
}
