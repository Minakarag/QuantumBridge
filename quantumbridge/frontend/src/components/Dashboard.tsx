import type { Assessment, Comparison, GraphView, Purpose, SavedAssessment } from "../api/types";
import { CLASSIFICATION_COLORS, CLASSIFICATION_ORDER, RISK_COLORS, humanize, score } from "../lib/format";
import { ComparisonPanel } from "./ComparisonPanel";
import { DependencyGraph } from "./DependencyGraph";
import { Card, ClassBadge, Empty, ProgressBar, ReadinessGauge, RiskBadge, Stat } from "./common";

interface Props {
  assessment: Assessment;
  graph: GraphView;
  comparison: Comparison | null;
  saved: SavedAssessment[];
  onOpenAsset: (id: number) => void;
  onGoto: (tab: "migration" | "inventory" | "graph") => void;
}

export function Dashboard({ assessment: a, graph, comparison, saved, onOpenAsset, onGoto }: Props) {
  const p = a.migration_progress;
  const needing = [...a.assets].filter((x) => x.requires_migration).sort((x, y) => y.migration_priority - x.migration_priority);
  const purposes = Object.keys(a.inventory_matrix) as Purpose[];
  const maxRisk = Math.max(1, ...Object.values(a.risk_level_counts));
  const baseline = saved.length ? saved[saved.length - 1] : null;

  return (
    <div className="dashboard">
      <div className="grid-top">
        <Card title="Overall quantum readiness">
          <div className="readiness-row">
            <ReadinessGauge value={a.overall_readiness} band={a.readiness_band} />
            <div className="stats">
              <Stat label="Assets" value={a.asset_count} />
              <Stat label="Crypto usages" value={a.usage_count} />
              <Stat label="Assets requiring migration" value={a.assets_requiring_migration} color={a.assets_requiring_migration ? "#dc2626" : "#16a34a"} />
              <Stat label="Usages requiring migration" value={a.usages_requiring_migration} />
            </div>
          </div>
          {baseline && (
            <p className="muted small">
              Oldest saved assessment{baseline.label ? ` “${baseline.label}”` : ""}: {score(baseline.overall_readiness)} → current {score(a.overall_readiness)}
            </p>
          )}
        </Card>

        <Card title="Migration progress">
          <div className="progress-big">
            <strong>{score(p.percent_complete)}%</strong>
            <span className="muted"> of {p.tracked_usages} tracked usages migrated</span>
          </div>
          <ProgressBar value={p.percent_complete} color="#7c3aed" />
          <div className="status-grid">
            <Stat label="Migrated" value={p.migrated} color="#7c3aed" />
            <Stat label="In progress" value={p.in_progress} color="#2563eb" />
            <Stat label="Planned" value={p.planned} color="#0891b2" />
            <Stat label="Not started" value={p.not_started} color="#64748b" />
          </div>
          <h4>Risk distribution (assets)</h4>
          {(["critical", "high", "medium", "low", "none"] as const).map((lvl) => (
            <div className="bar-row" key={lvl}>
              <span className="bar-label">{humanize(lvl)}</span>
              <div className="bar-track">
                <div className="bar-fill" style={{ width: `${(a.risk_level_counts[lvl] / maxRisk) * 100}%`, background: RISK_COLORS[lvl] }} />
              </div>
              <span className="bar-value">{a.risk_level_counts[lvl]}</span>
            </div>
          ))}
        </Card>
      </div>

      <Card title="Cryptographic inventory by purpose" actions={<button className="btn small" onClick={() => onGoto("inventory")}>Edit inventory</button>}>
        {purposes.length === 0 ? (
          <Empty>No cryptographic usages recorded.</Empty>
        ) : (
          <table className="table matrix">
            <thead>
              <tr>
                <th>Purpose</th>
                {CLASSIFICATION_ORDER.map((c) => (
                  <th key={c}>
                    <ClassBadge value={c} />
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {purposes.map((purpose) => (
                <tr key={purpose}>
                  <td>{humanize(purpose)}</td>
                  {CLASSIFICATION_ORDER.map((c) => {
                    const n = a.inventory_matrix[purpose]?.[c] ?? 0;
                    return (
                      <td key={c} className="num" style={n ? { background: CLASSIFICATION_COLORS[c] + "22", fontWeight: 600 } : undefined}>
                        {n || "·"}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <div className="grid-2">
        <Card title="Assets requiring migration" actions={<button className="btn small primary" onClick={() => onGoto("migration")}>Plan migration</button>}>
          {needing.length === 0 ? (
            <Empty>No assets currently require migration.</Empty>
          ) : (
            <table className="table compact clickable">
              <thead>
                <tr>
                  <th>Asset</th>
                  <th>Risk</th>
                  <th title="risk × (1 + 0.05 × min(dependents, 10))">Priority</th>
                  <th title="Assets that directly or indirectly depend on this one">Dependents</th>
                </tr>
              </thead>
              <tbody>
                {needing.map((x) => (
                  <tr key={x.asset_id} onClick={() => onOpenAsset(x.asset_id)}>
                    <td>{x.asset_name}</td>
                    <td>
                      <RiskBadge level={x.risk_level} /> {score(x.risk_score, 0)}
                    </td>
                    <td>{score(x.migration_priority, 0)}</td>
                    <td>{x.transitive_dependents}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
        <Card title="Infrastructure dependency graph" actions={<button className="btn small" onClick={() => onGoto("graph")}>Open full graph</button>}>
          <DependencyGraph graph={graph} selectedId={null} onSelect={(id) => id !== null && onOpenAsset(id)} compact />
        </Card>
      </div>

      <Card title="Before-and-after assessment comparison">
        {comparison ? (
          <ComparisonPanel comparison={comparison} />
        ) : (
          <Empty>
            No hypothetical migration simulated yet in this session.{" "}
            <button className="btn small" onClick={() => onGoto("migration")}>Simulate a migration</button>
          </Empty>
        )}
      </Card>

      {a.findings.length > 0 && (
        <Card title="Findings">
          <ul className="findings">
            {a.findings.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
