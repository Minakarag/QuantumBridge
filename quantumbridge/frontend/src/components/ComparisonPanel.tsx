import type { Comparison } from "../api/types";
import { readinessColor, score } from "../lib/format";
import { RiskBadge } from "./common";

export function ComparisonPanel({ comparison }: { comparison: Comparison }) {
  const { before, after } = comparison;
  const delta = comparison.readiness_delta;
  const rows: [string, string | number, string | number][] = [
    ["Overall readiness", score(before.overall_readiness), score(after.overall_readiness)],
    ["Assets requiring migration", before.assets_requiring_migration, after.assets_requiring_migration],
    ["Usages requiring migration", before.usages_requiring_migration, after.usages_requiring_migration],
    ["Critical-risk assets", before.risk_level_counts.critical, after.risk_level_counts.critical],
    ["High-risk assets", before.risk_level_counts.high, after.risk_level_counts.high],
    ["Migration progress (%)", score(before.migration_progress.percent_complete), score(after.migration_progress.percent_complete)],
  ];
  return (
    <div className="comparison">
      <div className="comparison-head">
        <div className="cmp-score">
          <span className="muted">Before</span>
          <strong style={{ color: readinessColor(before.overall_readiness) }}>{score(before.overall_readiness)}</strong>
        </div>
        <div className="cmp-arrow">→</div>
        <div className="cmp-score">
          <span className="muted">After (hypothetical)</span>
          <strong style={{ color: readinessColor(after.overall_readiness) }}>{score(after.overall_readiness)}</strong>
        </div>
        <div className={`cmp-delta ${delta && delta > 0 ? "pos" : ""}`}>
          {delta === null ? "n/a" : `${delta > 0 ? "+" : ""}${delta.toFixed(1)}`}
        </div>
      </div>
      <table className="table compact">
        <thead>
          <tr>
            <th>Metric</th>
            <th>Before</th>
            <th>After</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, b, a]) => (
            <tr key={label}>
              <td>{label}</td>
              <td>{b}</td>
              <td>{a}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {comparison.asset_deltas.length > 0 && (
        <>
          <h4>Changed assets</h4>
          <table className="table compact">
            <thead>
              <tr>
                <th>Asset</th>
                <th>Risk before</th>
                <th>Risk after</th>
                <th>Readiness</th>
              </tr>
            </thead>
            <tbody>
              {comparison.asset_deltas.map((d) => (
                <tr key={d.asset_id}>
                  <td>{d.asset_name}</td>
                  <td>
                    <RiskBadge level={d.risk_level_before} /> {score(d.risk_before)}
                  </td>
                  <td>
                    <RiskBadge level={d.risk_level_after} /> {score(d.risk_after)}
                  </td>
                  <td>
                    {score(d.readiness_before)} → {score(d.readiness_after)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}
