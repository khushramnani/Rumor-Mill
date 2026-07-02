"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import dynamic from "next/dynamic";
import type { BrainGraph as BrainGraphData } from "@/lib/api";

const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), { ssr: false });

const TYPE_COLOR: Record<string, string> = {
  self: "#c56b46",
  memory: "#d9a441",
  entity: "#6f8f5a",
};

export default function BrainGraph({ data, height = 380 }: { data: BrainGraphData; height?: number }) {
  const wrap = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(600);

  useEffect(() => {
    if (!wrap.current) return;
    const ro = new ResizeObserver((e) => setWidth(e[0].contentRect.width));
    ro.observe(wrap.current);
    return () => ro.disconnect();
  }, []);

  const graph = useMemo(
    () => ({
      nodes: data.nodes.map((n) => ({ ...n })),
      links: data.edges.map((e) => ({ source: e.source, target: e.target })),
    }),
    [data]
  );

  return (
    <div ref={wrap} className="overflow-hidden rounded-2xl border-2 border-cocoa/15 bg-[#fbf5e4]">
      {data.nodes.length <= 1 ? (
        <div style={{ height }} className="flex items-center justify-center text-sm text-cocoa/50">
          No memories yet — this brain is empty.
        </div>
      ) : (
        <ForceGraph2D
          width={width}
          height={height}
          graphData={graph}
          backgroundColor="#fbf5e4"
          nodeRelSize={4}
          linkColor={() => "rgba(92,70,50,0.25)"}
          linkWidth={1}
          nodeLabel={(n: any) => (n.type === "memory" && n.full ? n.full : n.label)}
          cooldownTicks={80}
          nodeCanvasObject={(node: any, ctx, scale) => {
            const r = 3 + (node.weight || 1) * 1.6;
            ctx.beginPath();
            ctx.arc(node.x, node.y, r, 0, 2 * Math.PI);
            ctx.fillStyle = TYPE_COLOR[node.type] || "#999";
            ctx.fill();
            if (node.type !== "memory" || scale > 1.4) {
              const label = String(node.label);
              const fontSize = Math.max(3, 11 / scale);
              ctx.font = `${node.type === "self" ? "bold " : ""}${fontSize}px Nunito, sans-serif`;
              ctx.fillStyle = "#3a2c1e";
              ctx.textAlign = "center";
              ctx.textBaseline = "top";
              ctx.fillText(label.length > 26 ? label.slice(0, 26) + "…" : label, node.x, node.y + r + 1);
            }
          }}
        />
      )}
    </div>
  );
}
