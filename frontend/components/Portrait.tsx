"use client";
import { useState } from "react";
import type { Villager } from "@/lib/api";

export default function Portrait({
  v,
  size = 64,
  ring = true,
}: {
  v: Pick<Villager, "emoji" | "portrait" | "color" | "name">;
  size?: number;
  ring?: boolean;
}) {
  const [failed, setFailed] = useState(false);
  const src = `/assets/${v.portrait}`;
  return (
    <div
      className="relative shrink-0 overflow-hidden rounded-full"
      style={{
        width: size,
        height: size,
        background: v.color,
        boxShadow: ring ? `0 0 0 3px #f6ecd6, 0 0 0 5px ${v.color}` : undefined,
      }}
      aria-label={v.name}
      title={v.name}
    >
      {!failed ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={src}
          alt={v.name}
          width={size}
          height={size}
          className="h-full w-full object-cover"
          onError={() => setFailed(true)}
        />
      ) : (
        <span
          className="flex h-full w-full items-center justify-center"
          style={{ fontSize: size * 0.5 }}
        >
          {v.emoji}
        </span>
      )}
    </div>
  );
}
