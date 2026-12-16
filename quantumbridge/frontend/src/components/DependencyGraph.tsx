import { useMemo, useState } from "react";
import type { GraphView } from "../api/types";
import { RISK_COLORS, humanize, score } from "../lib/format";
import { DEFAULT_LAYOUT, edgePath, placeNodes } from "../lib/graphLayout";

interface Props {
  graph: GraphView;
  selectedId: number | null;
  onSelect: (id: number | null) => void;
  compact?: boolean;
}

const TYPE_ICON: Record<string, string> = {
  database: "DB",
  authentication_server: "AUTH",
  api: "API",
  communication_service: "MSG",
  backup_system: "BAK",
  network_gateway: "GW",
  web_application: "WEB",
  key_management: "KMS",
  iot_device: "IOT",
};

export function DependencyGraph({ graph, selectedId, onSelect, compact }: Props) {
  const [zoom, setZoom] = useState(compact ? 0.7 : 1);
  const { placed, width, height } = useMemo(() => placeNodes(graph.nodes), [graph.nodes]);
  const selected = graph.nodes.find((n) => n.id === selectedId) ?? null;
  const related = useMemo(() => {
    if (!selected) return null;
    return new Set([selected.id, ...selected.direct_dependencies, ...selected.direct_dependents]);
  }, [selected]);
  const { nodeWidth: w, nodeHeight: h } = DEFAULT_LAYOUT;

  if (graph.nodes.length === 0) return <div className="empty">No assets yet.</div>;

  return (
    <div className="graph-wrap">
      {!compact && (
        <div className="graph-toolbar">
          <button className="btn small" onClick={() => setZoom((z) => Math.max(0.4, z - 0.1))} aria-label="Zoom out">−</button>
          <span>{Math.round(zoom * 100)}%</span>
          <button className="btn small" onClick={() => setZoom((z) => Math.min(2, z + 0.1))} aria-label="Zoom in">+</button>
          <span className="muted">Arrow = “depends on”. Click a node to inspect it.</span>
        </div>
      )}
      <div className="graph-scroll" style={compact ? { maxHeight: 340 } : undefined}>
        <svg
          width={width * zoom}
          height={height * zoom}
          viewBox={`0 0 ${width} ${height}`}
          onClick={() => onSelect(null)}
          role="img"
          aria-label="Infrastructure dependency graph"
        >
          <defs>
            <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#94a3b8" />
            </marker>
            <marker id="arrow-hl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0,0 L10,5 L0,10 z" fill="#2563eb" />
            </marker>
          </defs>
          {graph.edges.map((e) => {
            const from = placed.get(e.source);
            const to = placed.get(e.target);
            if (!from || !to) return null;
            const hl = selected && (e.source === selected.id || e.target === selected.id);
            return (
              <path
                key={e.id}
                d={edgePath(from, to)}
                fill="none"
                stroke={hl ? "#2563eb" : "#cbd5e1"}
                strokeWidth={hl ? 2.2 : 1.4}
                markerEnd={hl ? "url(#arrow-hl)" : "url(#arrow)"}
                opacity={related && !hl ? 0.35 : 1}
              >
                <title>{e.description}</title>
              </path>
            );
          })}
          {graph.nodes.map((n) => {
            const p = placed.get(n.id)!;
            const isSel = n.id === selectedId;
            const dim = related && !related.has(n.id);
            return (
              <g
                key={n.id}
                transform={`translate(${p.x},${p.y})`}
                className="graph-node"
                opacity={dim ? 0.35 : 1}
                onClick={(ev) => {
                  ev.stopPropagation();
                  onSelect(n.id);
                }}
              >
                <title>{`${n.name}\nRisk: ${humanize(n.risk_level)} (${score(n.risk_score)})\nReadiness: ${score(n.readiness)}`}</title>
                <rect width={w} height={h} rx={8} fill="#fff" stroke={isSel ? "#2563eb" : "#cbd5e1"} strokeWidth={isSel ? 2.5 : 1} />
                <rect width={6} height={h} rx={3} fill={RISK_COLORS[n.risk_level]} />
                <text x={14} y={20} fontSize={12} fontWeight={600} fill="#0f172a">
                  {n.name.length > 22 ? n.name.slice(0, 21) + "…" : n.name}
                </text>
                <text x={14} y={38} fontSize={10.5} fill="#64748b">
                  {TYPE_ICON[n.asset_type] ?? n.asset_type} · risk {score(n.risk_score, 0)} · {n.usages.length} crypto
                </text>
                {n.requires_migration && <circle cx={w - 12} cy={12} r={5} fill="#dc2626"><title>Requires migration</title></circle>}
              </g>
            );
          })}
        </svg>
      </div>
      <div className="legend">
        {(["critical", "high", "medium", "low", "none"] as const).map((l) => (
          <span key={l}>
            <i style={{ background: RISK_COLORS[l] }} /> {humanize(l)}
          </span>
        ))}
        <span>
          <i style={{ background: "#dc2626", borderRadius: "50%" }} /> Requires migration
        </span>
      </div>
    </div>
  );
}
