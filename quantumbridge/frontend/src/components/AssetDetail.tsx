import type { AssetAssessment, GraphNode } from "../api/types";
import { algorithmLabel, humanize, score } from "../lib/format";
import { ClassBadge, RiskBadge } from "./common";

interface Props {
  node: GraphNode;
  assessment?: AssetAssessment;
  nameOf: (id: number) => string;
  onSelect: (id: number) => void;
}

export function AssetDetail({ node, assessment, nameOf, onSelect }: Props) {
  return (
    <div className="asset-detail">
      <h3>{node.name}</h3>
      <div className="kv">
        <span>Type</span>
        <span>{humanize(node.asset_type)}</span>
        <span>Data sensitivity</span>
        <span>{humanize(node.data_sensitivity)}</span>
        <span>Business criticality</span>
        <span>{humanize(node.business_criticality)}</span>
        <span>Risk</span>
        <span>
          <RiskBadge level={node.risk_level} /> {score(node.risk_score)}
        </span>
        <span>Readiness</span>
        <span>{score(node.readiness)}</span>
        <span>Transitive dependents</span>
        <span>{node.transitive_dependents}</span>
      </div>

      <h4>Cryptographic usages</h4>
      {node.usages.length === 0 && <p className="muted">None recorded.</p>}
      {node.usages.map((u) => (
        <div key={u.usage_id} className="usage-card">
          <div>
            <strong>{algorithmLabel(u.algorithm, u.key_size)}</strong> · {humanize(u.purpose)}
          </div>
          <div className="usage-meta">
            <ClassBadge value={u.classification} /> <span className="muted">status: {humanize(u.migration_status)}</span>
          </div>
          <div className="muted small">{u.rationale}</div>
        </div>
      ))}

      <h4>Depends on</h4>
      <LinkList ids={node.direct_dependencies} nameOf={nameOf} onSelect={onSelect} />
      <h4>Depended on by</h4>
      <LinkList ids={node.direct_dependents} nameOf={nameOf} onSelect={onSelect} />

      {assessment && assessment.findings.length > 0 && (
        <>
          <h4>Findings</h4>
          <ul className="findings">
            {assessment.findings.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function LinkList({ ids, nameOf, onSelect }: { ids: number[]; nameOf: (id: number) => string; onSelect: (id: number) => void }) {
  if (ids.length === 0) return <p className="muted">None</p>;
  return (
    <div className="chips">
      {ids.map((id) => (
        <button key={id} className="chip" onClick={() => onSelect(id)}>
          {nameOf(id)}
        </button>
      ))}
    </div>
  );
}
