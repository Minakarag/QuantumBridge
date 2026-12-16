import type { Assessment, GraphView } from "../api/types";
import { AssetDetail } from "./AssetDetail";
import { DependencyGraph } from "./DependencyGraph";
import { Card } from "./common";

interface Props {
  graph: GraphView;
  assessment: Assessment;
  selectedId: number | null;
  onSelect: (id: number | null) => void;
}

export function GraphPage({ graph, assessment, selectedId, onSelect }: Props) {
  const node = graph.nodes.find((n) => n.id === selectedId);
  const nameOf = (id: number) => graph.nodes.find((n) => n.id === id)?.name ?? `#${id}`;
  const s = graph.summary;
  return (
    <div className="graph-page">
      <Card title="Dependency graph" className="graph-card">
        <DependencyGraph graph={graph} selectedId={selectedId} onSelect={onSelect} />
        <div className="graph-summary muted small">
          {s.node_count} assets · {s.edge_count} dependencies · {s.is_acyclic ? "acyclic" : `${s.cycles.length} cycle(s)`}
          {s.most_depended_on.length > 0 && (
            <> · most depended on: {s.most_depended_on.slice(0, 3).map((m) => `${nameOf(m.asset_id)} (${m.dependents})`).join(", ")}</>
          )}
          {s.isolated.length > 0 && <> · isolated: {s.isolated.map(nameOf).join(", ")}</>}
        </div>
      </Card>
      <Card title="Asset details" className="detail-card">
        {node ? (
          <AssetDetail
            node={node}
            assessment={assessment.assets.find((a) => a.asset_id === node.id)}
            nameOf={nameOf}
            onSelect={onSelect}
          />
        ) : (
          <p className="muted">Select an asset in the graph to inspect its cryptographic properties, connections and risk classification.</p>
        )}
      </Card>
    </div>
  );
}
